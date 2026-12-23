#!/usr/bin/env python3
"""Fenerbahçe erkek A takımı 2026-27 sezonu maç takvimini (.ics) üretir.

Veri: ESPN'in herkese açık takvim JSON'u (geçmiş skorlar + ileri fikstür).
fenerbahce.org/fikstur Cloudflare korumasında olduğu için bir sunucudan
otomatik okunamıyor; saatler resmî siteyle karşılaştırılıp doğrulandı.
ESPN'de olmayan Türkiye Kupası ve Süper Kupa maçları Mackolik'ten okunur: önce
doğrudan, engellenirse iPhone kestirmesinin gönderdiği mackolik_futbol.html'den.
Hiçbirinde olmayan maçlar futbol_maclar.json'a elle eklenebilir.

Kullanım:  python3 futbol_ics.py [çıktı.ics]
Yalnızca Python standart kütüphanesi kullanılır.
"""
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TEAM_ID = "436"  # ESPN: Fenerbahçe
BASE = f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/teams/{TEAM_ID}/schedule"
SEASON_START = datetime(2026, 7, 1, tzinfo=timezone.utc)
SEASON_END = datetime(2027, 6, 30, 23, 59, tzinfo=timezone.utc)
INCLUDE_FRIENDLIES = False  # hazırlık maçları da görünsün istenirse True
MATCH_LENGTH = timedelta(hours=2)
HERE = os.path.dirname(os.path.abspath(__file__))
EXTRA_FILE = os.path.join(HERE, "futbol_maclar.json")
PAGE_FILE = os.path.join(HERE, "mackolik_futbol.html")
MACKOLIK_URL = "https://www.mackolik.com/takim/fenerbah%C3%A7e/ma%C3%A7lar/8lroq0cbhdxj8124qtxwrhvmm"
MACKOLIK_CUPS = ("Ziraat Türkiye Kupası", "Turkcell Süper Kupa")
HOME_VENUE = ("Chobani Stadyumu Fenerbahçe Şükrü Saracoğlu Spor Kompleksi", "İstanbul")
# Mackolik listesinde tur/stat yok; açıklananlar: maç kodu -> (tur, stat, şehir)
CUP_DETAILS = {
    "c2rw7zfh4ul757hbgddztibys": ("5. Tur",) + HOME_VENUE,
    "3px4cadcy5wdkl1yme8l062hg": ("Yarı Final", "ISONEM Park", "İzmir"),
}

TEAMS = {
    "Fenerbahce": "Fenerbahçe", "Besiktas": "Beşiktaş", "Galatasaray": "Galatasaray",
    "Trabzonspor": "Trabzonspor", "Istanbul Basaksehir": "Başakşehir",
    "Kasimpasa": "Kasımpaşa", "Genclerbirligi": "Gençlerbirliği", "Konyaspor": "Konyaspor",
    "Samsunspor": "Samsunspor", "Gaziantep FK": "Gaziantep FK", "Eyupspor": "Eyüpspor",
    "Caykur Rizespor": "Çaykur Rizespor", "Alanyaspor": "Alanyaspor", "Goztepe": "Göztepe",
    "Çorum FK": "Çorum FK", "Kocaelispor": "Kocaelispor", "Erzurum BB": "Erzurumspor FK",
    "Amed SFK": "Amedspor", "AS Roma": "Roma", "Slavia Prague": "Slavia Prag",
    "Atlético Madrid": "Atletico Madrid", "Lyon": "Lyon", "SK Sturm Graz": "Sturm Graz",
    "Gornik Zabrze": "Górnik Zabrze", "PFC Turan Tovuz": "Turan Tovuz",
}
LEAGUES = {
    "Turkish Super Lig": "Trendyol Süper Lig",
    "UEFA Champions League": "UEFA Şampiyonlar Ligi",
    "UEFA Champions League Qualifying": "UEFA Şampiyonlar Ligi Eleme",
    "UEFA Europa League": "UEFA Avrupa Ligi",
    "UEFA Conference League": "UEFA Konferans Ligi",
    "Turkish Cup": "Ziraat Türkiye Kupası",
    "Turkish Super Cup": "Turkcell Süper Kupa",
    "Club Friendly": "Hazırlık Maçı",
}
ROUNDS = {"Playoff Round": "Play-off Turu", "Third Round": "3. Ön Eleme Turu",
          "Second Round": "2. Ön Eleme Turu", "First Round": "1. Ön Eleme Turu"}
VENUES = {
    "Şükrü Saracoğlu Stadium": "Chobani Stadyumu Fenerbahçe Şükrü Saracoğlu Spor Kompleksi",
    "Basaksehir Fatih Terim Stadium": "Başakşehir Fatih Terim Stadyumu",
    "Recep Tayyip Erdogan Stadium": "Recep Tayyip Erdoğan Stadyumu",
    "Raiffeisen Arena (Linz)": "Raiffeisen Arena (Oberösterreich Arena)",
    "Riyadh Air Metropolitano": "Estadio Metropolitano",
}
CITIES = {"Istanbul": "İstanbul", "Izmir": "İzmir", "Diyarbakir": "Diyarbakır"}


def tr(mapping, value):
    return mapping.get(value, value) if value else value


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "fenerbahce-ics/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def esc(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    """RFC 5545: satırları 75 bayttan katla (UTF-8 karakterini bölmeden)."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    out, cur, limit = [], b"", 75
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > limit:
            out.append(cur.decode("utf-8"))
            cur, limit = b"", 74
        cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


def ics_time(dt):
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def parse_espn(event):
    comp = event["competitions"][0]
    start = datetime.strptime(event["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    league_en = event.get("league", {}).get("name") or event.get("league", {}).get("abbreviation", "")
    if league_en == "Club Friendly" and not INCLUDE_FRIENDLIES:
        return None
    home = next(c for c in comp["competitors"] if c["homeAway"] == "home")
    away = next(c for c in comp["competitors"] if c["homeAway"] == "away")

    def score(c):
        s = c.get("score")
        return s.get("displayValue") if isinstance(s, dict) else s

    status = comp.get("status", {}).get("type", {})
    notes = [n.get("headline") for n in comp.get("notes", []) if n.get("type") == "event" and n.get("headline")]
    round_name = event.get("seasonType", {}).get("name", "")
    venue = comp.get("venue", {})
    return {
        "uid": f"espn-{event['id']}@fenerbahce-ics",
        "start": start,
        "time_confirmed": bool(event.get("timeValid", True)),
        "competition": tr(LEAGUES, league_en),
        "round": tr(ROUNDS, round_name) if "Qualifying" in league_en else "",
        "home": tr(TEAMS, home["team"]["displayName"]),
        "away": tr(TEAMS, away["team"]["displayName"]),
        "home_score": score(home), "away_score": score(away),
        "home_pens": home.get("shootoutScore"), "away_pens": away.get("shootoutScore"),
        "state": status.get("state"),          # pre / in / post
        "status_text": status.get("description", ""),
        "postponed": status.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED"),
        "note": "; ".join(notes),
        "venue": tr(VENUES, venue.get("fullName")),
        "city": tr(CITIES, venue.get("address", {}).get("city")),
        "country": venue.get("address", {}).get("country"),
        "url": next((l["href"] for l in event.get("links", []) if "summary" in l.get("rel", [])), ""),
    }


def mackolik_cups(page):
    txt = lambda x: html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
    rows = re.split(r'<tr class="p0c-team-matches__row', page)[1:]
    if not rows:
        raise ValueError("sayfada maç listesi yok")
    out, league = [], None
    for row in rows:
        m = re.search(r'p0c-team-matches__league-link"[^>]*>(.*?)</a>', row, re.S)
        if m:
            league = txt(m.group(1))
            continue
        ts = re.search(r'data-start-timestamp="(\d+)"', row)
        names = [txt(x) for x in re.findall(r'team-full-name">(.*?)</span>', row, re.S)]
        if league not in MACKOLIK_CUPS or not ts or len(names) != 2:
            continue
        scores = [txt(x) for x in re.findall(r'p0c-team-matches__score">(.*?)</span>', row, re.S)]
        has_score = len(scores) == 2 and all(x.isdigit() for x in scores)
        button = re.search(r"p0c-team-matches__button--(win|lose|draw)", row)
        link = re.search(r'href="(https://www\.mackolik\.com/mac/[^"]+)"', row)
        match_id = link.group(1).rstrip("/").rsplit("/", 1)[-1] if link else ts.group(1)
        start = datetime.fromtimestamp(int(ts.group(1)), timezone.utc)
        local = start.astimezone(ZoneInfo("Europe/Istanbul"))
        time_known = (local.hour, local.minute) != (3, 0)
        if not time_known:  # saat belli değil: geçici olarak 20:00 Almanya
            start = datetime(local.year, local.month, local.day, 20, tzinfo=ZoneInfo("Europe/Berlin"))
        default = HOME_VENUE if names[0] == "Fenerbahçe" and "Türkiye" in league else (None, None)
        round_name, venue, city = CUP_DETAILS.get(match_id, ("",) + default)
        out.append({
            "uid": f"mk-{match_id}@fenerbahce-ics", "start": start, "time_confirmed": time_known,
            "competition": league, "round": round_name, "home": names[0], "away": names[1],
            "home_score": scores[0] if has_score else None,
            "away_score": scores[1] if has_score else None,
            "home_pens": None, "away_pens": None,
            "result": {"win": "G", "draw": "B", "lose": "M"}[button.group(1)] if button else None,
            "state": "post" if button and has_score else "in" if has_score else "pre",
            "status_text": "Oynanıyor" if has_score and not button else "",
            "postponed": False, "note": "", "venue": venue, "city": city, "country": None,
            "url": link.group(1) if link else "",
        })
    return out


def load_cups():
    try:
        req = urllib.request.Request(MACKOLIK_URL, headers={"User-Agent": "Mozilla/5.0 (fenerbahce-ics)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return mackolik_cups(r.read().decode("utf-8"))
    except Exception as e:
        print(f"Mackolik doğrudan okunamadı ({e}); iPhone'dan gelen sayfa kullanılıyor.")
    try:
        with open(PAGE_FILE, encoding="utf-8") as f:
            return mackolik_cups(f.read())
    except Exception as e:
        print(f"Uyarı: kupa maçları okunamadı: {e}")
        return []


def load_extra():
    """futbol_maclar.json: ESPN'de olmayan maçlar. Örnek alanlar için dosyaya bakın."""
    if not os.path.exists(EXTRA_FILE):
        return []
    out = []
    for m in json.load(open(EXTRA_FILE, encoding="utf-8")):
        start = datetime.fromisoformat(m["baslangic"])  # ör. "2027-01-14T18:30:00+03:00"
        done = m.get("ev_skor") is not None
        out.append({
            "uid": m.get("uid") or f"extra-{start:%Y%m%d}-{m['ev']}-{m['deplasman']}@fenerbahce-ics".replace(" ", ""),
            "start": start, "time_confirmed": m.get("saat_kesin", True),
            "competition": m["turnuva"], "round": m.get("tur", ""),
            "home": m["ev"], "away": m["deplasman"],
            "home_score": m.get("ev_skor"), "away_score": m.get("deplasman_skor"),
            "home_pens": m.get("ev_penalti"), "away_pens": m.get("deplasman_penalti"),
            "state": "post" if done else "pre", "status_text": "Maç Sonu" if done else "",
            "postponed": False, "note": m.get("not", ""),
            "venue": m.get("stadyum"), "city": m.get("sehir"), "country": None, "url": "",
        })
    return out


def build_event(m, stamp):
    played = m["state"] == "post" and m["home_score"] is not None
    live = m["state"] == "in"
    if played or live:
        sc = f"{m['home_score']}-{m['away_score']}"
        if m.get("home_pens") is not None:
            sc += f" (pen. {m['home_pens']}-{m['away_pens']})"
        title = f"{m['home']} {sc} {m['away']}"
        if live:
            title = "🔴 " + title
    else:
        title = f"{m['home']} - {m['away']}"
    if m["postponed"]:
        title = "ERTELENDİ: " + title
    fb_won = None
    if played:
        h, a = int(m["home_score"]), int(m["away_score"])
        if m.get("home_pens") is not None:
            h, a = int(m["home_pens"]), int(m["away_pens"])
        fb_home = m["home"] == "Fenerbahçe"
        fb_won = m.get("result") or (
            "G" if (h > a if fb_home else a > h) else ("B" if h == a else "M"))
    icon = {"G": "✅", "B": "🟰", "M": "❌"}.get(fb_won, "⚽")
    summary = f"{icon} {title}"

    de = m["start"].astimezone(ZoneInfo("Europe/Berlin"))
    trt = m["start"].astimezone(ZoneInfo("Europe/Istanbul"))
    lines = [f"Turnuva: {m['competition']}" + (f" – {m['round']}" if m["round"] else "")]
    lines.append(f"Başlama: {de:%d.%m.%Y %H:%M} Almanya ({trt:%H:%M} TSİ)"
                 + ("" if m["time_confirmed"] else " – saat/tarih henüz kesinleşmedi"))
    if played:
        lines.append(f"Skor: {m['home']} {m['home_score']}-{m['away_score']} {m['away']}")
    elif live:
        lines.append(f"Canlı: {m['status_text']}")
    if m["note"]:
        lines.append(m["note"])
    if m["venue"]:
        lines.append(f"Stat: {m['venue']}" + (f", {m['city']}" if m["city"] else ""))
    if m["url"]:
        lines.append(m["url"])

    location = ", ".join(x for x in (m["venue"], m["city"], m["country"]) if x)
    ev = [
        "BEGIN:VEVENT",
        f"UID:{m['uid']}",
        f"DTSTAMP:{ics_time(stamp)}",
        f"LAST-MODIFIED:{ics_time(stamp)}",
        f"DTSTART:{ics_time(m['start'])}",
        f"DTEND:{ics_time(m['start'] + MATCH_LENGTH)}",
        f"SUMMARY:{esc(summary)}",
        f"DESCRIPTION:{esc(chr(10).join(lines))}",
        f"CATEGORIES:{esc(m['competition'])}",
        "STATUS:" + ("CANCELLED" if m["postponed"] else
                     "CONFIRMED" if (m["time_confirmed"] or played) else "TENTATIVE"),
        "TRANSP:TRANSPARENT",
    ]
    if location:
        ev.append(f"LOCATION:{esc(location)}")
    if m["url"]:
        ev.append(f"URL:{m['url']}")
    ev.append("END:VEVENT")
    return ev


def main(out_path):
    events = {}
    for url in (BASE, BASE + "?fixture=true"):  # geçmiş sonuçlar + ileri fikstür
        for e in fetch(url).get("events", []):
            events[e["id"]] = e
    matches = [m for m in (parse_espn(e) for e in events.values()) if m]
    # Aynı gün aynı maç başka kaynakta varsa iki kez ekleme (takım günde bir maç oynar)
    for extra in (load_cups(), load_extra()):
        days = {m["start"].astimezone(timezone.utc).date() for m in matches}
        matches += [m for m in extra if m["start"].astimezone(timezone.utc).date() not in days]
    matches = [m for m in matches if SEASON_START <= m["start"] <= SEASON_END]
    matches.sort(key=lambda m: m["start"])
    if not matches:
        sys.exit("Hiç maç bulunamadı; mevcut dosya korunuyor.")

    stamp = datetime.now(timezone.utc).replace(microsecond=0)
    cal = [
        "BEGIN:VCALENDAR", "VERSION:2.0",
        "PRODID:-//fenerbahce-ics//Fenerbahce 2026-27//TR",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "X-WR-CALNAME:Fenerbahçe Futbol 2026-27", "X-WR-TIMEZONE:Europe/Berlin",
        "X-WR-CALDESC:Fenerbahçe erkek A takımı – tüm kulvarlar\\, skorlar\\, saatler ve statlar",
        "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H",
    ]
    for m in matches:
        cal += build_event(m, stamp)
    cal.append("END:VCALENDAR")
    data = "\r\n".join(fold(l) for l in cal) + "\r\n"
    # Maç bilgisi değişmediyse dosyaya dokunma (gereksiz commit/yenileme olmasın)
    norm = lambda t: re.sub(r"(DTSTAMP|LAST-MODIFIED):\d{8}T\d{6}Z", r"\1:X", t)
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8", newline="") as f:
            if norm(f.read()) == norm(data):
                print(f"Değişiklik yok ({len(matches)} maç).")
                return
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(data)
    os.replace(tmp, out_path)
    print(f"{len(matches)} maç yazıldı → {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "futbol.ics"))
