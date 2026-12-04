#!/usr/bin/env python3
"""Fenerbahçe erkek basketbol 2026-27 maç takvimini (.ics) üretir.

- EuroLeague: EuroLeague'in resmî veri akışı (tarih, saat, salon, skor;
  play-off / Final Four eklendiğinde onlar da gelir).
- Basketbol Süper Ligi, Cumhurbaşkanlığı Kupası, Türkiye Kupası vb.:
  Mackolik'in Fenerbahçe Tarfin maçlar sayfası (tarih, saat, skor).
  Saati henüz açıklanmamış maçlar geçici olarak 20:00 (Almanya) görünür.
- basketbol_maclar.json: elle ekleme/düzeltme (isteğe bağlı).

Kullanım:  python3 basketbol_ics.py [çıktı.ics]
"""
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from futbol_ics import esc, fold, ics_time  # aynı klasördeki futbol scripti

HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL_FILE = os.path.join(HERE, "basketbol_maclar.json")
PAGE_FILE = os.path.join(HERE, "mackolik.html")  # iPhone kestirmesinin GitHub'a gönderdiği sayfa
CACHE_FILE = os.path.join(HERE, "basketbol_onbellek.json")  # Mackolik'in son başarılı okuması
EL_URL = ("https://feeds.incrowdsports.com/provider/euroleague-feeds/v2/"
          "competitions/E/seasons/E2026/games?teamCode=ULK")
MACKOLIK_URL = ("https://www.mackolik.com/basketbol/takim/fenerbah%C3%A7e-tarfin/"
                "ma%C3%A7lar/ed2r3ymxmshlhiq6nzjrawsb2")
EXCLUDE = ("Hazırlık", "Euroleague Süper Kupa")  # hazırlık turnuvaları
SEASON_START = datetime(2026, 9, 15, tzinfo=timezone.utc)
SEASON_END = datetime(2027, 6, 30, tzinfo=timezone.utc)
MATCH_LENGTH = timedelta(hours=2)
PLACEHOLDER_HOUR = 20  # saati açıklanmamış maçlar için geçici saat (Almanya)
IST = ZoneInfo("Europe/Istanbul")
BERLIN = ZoneInfo("Europe/Berlin")
FB = "Fenerbahçe Tarfin"
FB_HALL = "Ülker Spor ve Etkinlik Salonu"

LEAGUES = {"Türkiye Sigorta BSL": "Basketbol Süper Ligi"}
# Ev sahibi takım → şehir (salonu bilinenler için salon da)
HOME_PLACES = {
    "fenerbahçe": (FB_HALL, "İstanbul"),
    "bordo": ("Bandırma 17 Eylül Üniversitesi Spor Salonu", "Bandırma"),
    "bahçeşehir": ("", "İstanbul"), "beşiktaş": ("", "İstanbul"),
    "efes": ("", "İstanbul"), "galatasaray": ("", "İstanbul"), "erokspor": ("", "İstanbul"),
    "körfez": ("", "Körfez, Kocaeli"), "çayırova": ("", "Çayırova, Kocaeli"),
    "petkim": ("", "Aliağa, İzmir"), "karşıyaka": ("", "İzmir"), "tofaş": ("", "Bursa"),
    "bursaspor": ("", "Bursa"), "trabzonspor": ("", "Trabzon"),
    "türk telekom": ("", "Ankara"), "denizli": ("", "Denizli"),
}
EL_TEAMS = {
    "Fenerbahce Tarfin Istanbul": FB, "Anadolu Efes Istanbul": "Anadolu Efes",
    "Besiktas Fuzul Istanbul": "Beşiktaş Fuzul", "Panathinaikos AKTOR Athens": "Panathinaikos",
    "Olympiacos Piraeus": "Olympiakos", "Crvena Zvezda Meridianbet Belgrade": "Kızılyıldız",
    "Partizan Mozzart Bet Belgrade": "Partizan", "Kosner Baskonia Vitoria-Gasteiz": "Baskonia",
    "LDLC ASVEL Villeurbanne": "ASVEL", "Armani Olimpia Milan": "Olimpia Milano",
    "FC Bayern Munich": "Bayern Münih", "Zalgiris Kaunas": "Žalgiris",
    "Hapoel IBI Tel Aviv": "Hapoel Tel Aviv", "Maccabi Rapyd Tel Aviv": "Maccabi Tel Aviv",
}
EL_PHASES = {"RS": "Normal Sezon", "PI": "Play-In", "PO": "Play-off", "FF": "Final Four"}
VENUE_NAMES = {"ULKER SPORTS AND EVENT HALL": FB_HALL}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (fenerbahce-ics)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def euroleague():
    out = []
    for g in json.loads(fetch(EL_URL)).get("data", []):
        start = datetime.fromisoformat(g["date"].replace("Z", "+00:00"))
        venue = g.get("venue") or {}
        vname = venue.get("name") or ""
        vname = VENUE_NAMES.get(vname, vname.title().replace("Bmw ", "BMW ").replace("Sap ", "SAP "))
        played = g["status"] == "result"
        live = (not played and g["status"] not in ("confirmed", "pending", "scheduled")
                and (g["home"]["score"] or g["away"]["score"]))
        phase = g.get("phaseType", {}).get("code", "")
        rnd = g.get("round", {}).get("round")
        out.append({
            "uid": f"el-{g['identifier']}@fenerbahce-ics", "start": start,
            "time_known": bool(g.get("confirmedTime", True)),
            "competition": "EuroLeague",
            "round": f"{rnd}. hafta" if phase == "RS" else EL_PHASES.get(phase, phase),
            "home": EL_TEAMS.get(g["home"]["name"], g["home"]["name"]),
            "away": EL_TEAMS.get(g["away"]["name"], g["away"]["name"]),
            "home_score": g["home"]["score"] if (played or live) else None,
            "away_score": g["away"]["score"] if (played or live) else None,
            "state": "post" if played else ("in" if live else "pre"),
            "venue": vname, "place": venue.get("address") or "",
        })
    return out


def _txt(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def mackolik(page, include_euroleague=False):
    out, league = [], None
    for row in re.split(r'<tr class="p0c-team-matches__row', page)[1:]:
        m = re.search(r'p0c-team-matches__league-link"[^>]*>(.*?)</a>', row, re.S)
        if m:
            league = _txt(m.group(1))
            continue
        ts = re.search(r'data-start-timestamp="(\d+)"', row)
        if not ts or not league:
            continue
        if any(x in league for x in EXCLUDE):
            continue
        if league == "EuroLeague" and not include_euroleague:
            continue
        names = [_txt(x) for x in re.findall(r'team-full-name">(.*?)</span>', row, re.S)]
        scores = [_txt(x) for x in re.findall(r'p0c-team-matches__score">(.*?)</span>', row, re.S)]
        button = re.search(r"button--([\w-]+)", row).group(1)
        link = re.search(r'href="(https://www\.mackolik\.com/basketbol/mac/[^"]+)"', row)
        match_id = link.group(1).rstrip("/").rsplit("/", 1)[-1] if link else ts.group(1)
        start = datetime.fromtimestamp(int(ts.group(1)), timezone.utc)
        local = start.astimezone(IST)
        has_score = len(scores) == 2 and scores[0].isdigit() and scores[1].isdigit()
        home, away = names[0], names[1]
        # Salon/şehir yalnızca ligde (kupa finalleri tarafsız sahada olabilir)
        venue, place = (next((v for k, v in HOME_PLACES.items() if k in home.lower()), ("", ""))
                        if league in LEAGUES else ("", ""))
        out.append({
            "uid": f"mk-{match_id}@fenerbahce-ics", "start": start,
            # Mackolik saati belli olmayan maçları 03:00 (TSİ) gösteriyor
            "time_known": not (local.hour == 3 and local.minute == 0),
            "competition": LEAGUES.get(league, league), "round": "",
            "home": home, "away": away,
            "home_score": int(scores[0]) if has_score else None,
            "away_score": int(scores[1]) if has_score else None,
            "state": ("post" if button in ("win", "lose", "draw") and has_score
                      else "in" if has_score else "pre"),
            "venue": venue, "place": place,
            "url": link.group(1) if link else "",
        })
    return out


def save_cache(matches):
    rows = [{**m, "start": m["start"].isoformat()} for m in matches]
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)


def load_cache():
    if not os.path.exists(CACHE_FILE):
        return []
    rows = json.load(open(CACHE_FILE, encoding="utf-8"))
    return [{**r, "start": datetime.fromisoformat(r["start"])} for r in rows]


def manual():
    if not os.path.exists(MANUAL_FILE):
        return []
    out = []
    for m in json.load(open(MANUAL_FILE, encoding="utf-8")):
        start = datetime.fromisoformat(m["baslangic"])
        hs = m.get("ev_skor")
        out.append({
            "uid": m.get("uid") or f"manual-{start:%Y%m%d%H%M}@fenerbahce-ics", "start": start,
            "time_known": m.get("saat_kesin", True), "competition": m["turnuva"],
            "round": m.get("tur", ""), "home": m["ev"], "away": m["deplasman"],
            "home_score": hs, "away_score": m.get("deplasman_skor"),
            "state": "post" if hs is not None else "pre",
            "venue": m.get("salon", ""), "place": m.get("sehir", ""),
        })
    return out


def build_event(m, stamp):
    if m["home_score"] is not None:
        title = f"{m['home']} {m['home_score']}-{m['away_score']} {m['away']}"
        fb_home = m["home"].startswith("Fenerbahçe")
        won = (m["home_score"] > m["away_score"]) == fb_home
        icon = "🔴" if m["state"] == "in" else ("✅" if won else "❌")
    else:
        title, icon = f"{m['home']} - {m['away']}", "🏀"
        if not m["time_known"]:
            title += " (saat belli değil)"
    de, tr = m["start"].astimezone(BERLIN), m["start"].astimezone(IST)
    desc = [f"Turnuva: {m['competition']}" + (f" – {m['round']}" if m["round"] else "")]
    if m["time_known"]:
        desc.append(f"Başlama: {de:%d.%m.%Y %H:%M} Almanya ({tr:%H:%M} TSİ)")
    else:
        desc.append(f"Tarih: {tr:%d.%m.%Y} – saat henüz açıklanmadı; takvimde geçici olarak "
                    f"{PLACEHOLDER_HOUR}:00 (Almanya) gösteriliyor, açıklanınca otomatik düzelir")
    if m["home_score"] is not None:
        desc.append(f"Skor: {title}")
    if m["venue"]:
        desc.append(f"Salon: {m['venue']}")
    if m.get("url"):
        desc.append(m["url"])
    if m["time_known"]:
        start = m["start"]
    else:  # saat belli değil → geçici olarak Almanya saatiyle PLACEHOLDER_HOUR:00
        start = datetime.combine(tr.date(), datetime.min.time().replace(hour=PLACEHOLDER_HOUR),
                                 tzinfo=BERLIN).astimezone(timezone.utc)
    when = [f"DTSTART:{ics_time(start)}", f"DTEND:{ics_time(start + MATCH_LENGTH)}"]
    location = ", ".join(x for x in (m["venue"], m["place"]) if x)
    ev = ["BEGIN:VEVENT", f"UID:{m['uid']}", f"DTSTAMP:{ics_time(stamp)}", *when,
          f"SUMMARY:{esc(icon + ' ' + title)}", f"DESCRIPTION:{esc(chr(10).join(desc))}",
          f"CATEGORIES:{esc(m['competition'])}",
          "STATUS:" + ("CONFIRMED" if m["time_known"] else "TENTATIVE"),
          "TRANSP:TRANSPARENT"]
    if location:
        ev.append(f"LOCATION:{esc(location)}")
    if m.get("url"):
        ev.append(f"URL:{m['url']}")
    ev.append("END:VEVENT")
    return ev


def main(out_path):
    matches = []
    try:
        matches += euroleague()
        el_ok = True
    except Exception as e:
        print("Uyarı: EuroLeague okunamadı:", e)
        el_ok = False
    # BSL ve kupalar için Mackolik: 1) doğrudan oku  2) iPhone'un gönderdiği
    # mackolik.html  3) son başarılı okumanın önbelleği.
    # (Mackolik GitHub sunucularından gelen istekleri engelliyor.)
    mk = []
    try:
        mk = mackolik(fetch(MACKOLIK_URL), include_euroleague=not el_ok)
        print(f"Mackolik doğrudan okundu ({len(mk)} maç).")
    except Exception as e:
        print(f"Uyarı: Mackolik doğrudan okunamadı ({e}).")
    if not mk and os.path.exists(PAGE_FILE):
        try:
            with open(PAGE_FILE, encoding="utf-8", errors="replace") as f:
                mk = mackolik(f.read(), include_euroleague=not el_ok)
            print(f"iPhone'un gönderdiği mackolik.html okundu ({len(mk)} maç).")
        except Exception as e:
            print(f"Uyarı: mackolik.html okunamadı ({e}).")
    if mk:
        if el_ok:
            save_cache(mk)
        matches += mk
    else:
        cached = load_cache()
        print(f"Uyarı: önbellekteki {len(cached)} maç kullanılıyor.")
        matches += cached
    if not el_ok and not matches:
        print("Hiçbir kaynak okunamadı; mevcut dosya korunuyor.")
        return
    matches += manual()
    matches = [m for m in matches if SEASON_START <= m["start"] <= SEASON_END]
    matches.sort(key=lambda m: m["start"])
    if not matches:
        sys.exit("Hiç maç bulunamadı; mevcut dosya korunuyor.")

    stamp = datetime.now(timezone.utc).replace(microsecond=0)
    cal = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//fenerbahce-ics//Basketbol 2026-27//TR",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Fenerbahçe Basketbol 2026-27",
           "X-WR-TIMEZONE:Europe/Berlin",
           "X-WR-CALDESC:Fenerbahçe erkek basketbol – EuroLeague\\, Süper Lig\\, kupalar",
           "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]
    for m in matches:
        cal += build_event(m, stamp)
    cal.append("END:VCALENDAR")
    data = "\r\n".join(fold(l) for l in cal) + "\r\n"
    norm = lambda t: re.sub(r"DTSTAMP:\d{8}T\d{6}Z", "DTSTAMP:X", t)
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8", newline="") as f:
            if norm(f.read()) == norm(data):
                print(f"Değişiklik yok ({len(matches)} maç).")
                return
    with open(out_path + ".tmp", "w", encoding="utf-8", newline="") as f:
        f.write(data)
    os.replace(out_path + ".tmp", out_path)
    print(f"{len(matches)} maç yazıldı → {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "basketbol.ics"))
