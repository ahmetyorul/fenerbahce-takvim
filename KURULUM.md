# Fenerbahçe takvimleri – GitHub kurulumu (baştan sona)

İki takvim kuracağız; ikisi de 30 dakikada bir kendiliğinden güncellenecek:
- `futbol.ics`: futbol (Süper Lig + Avrupa)
- `basketbol.ics`: basketbol (EuroLeague + BSL + kupalar)

## 1. Repoyu açın
1. github.com'a giriş yapın.
2. Sağ üstteki **+** işaretine, ardından **New repository**'ye tıklayın.
3. **Repository name** kutusuna `fenerbahce-takvim` yazın.
4. **Public** seçeneğini işaretleyin. Private repoda Apple Takvim aboneliği çalışmaz.
5. **Create repository**'ye basın.

## 2. Dosyaları yükleyin
1. Açılan sayfada **uploading an existing file** bağlantısına tıklayın.
2. Şu 6 dosyayı sürükleyip bırakın:
   - `futbol_ics.py`
   - `basketbol_ics.py`
   - `futbol_maclar.json`
   - `basketbol_maclar.json`
   - `futbol.ics`
   - `basketbol.ics`
3. Sayfanın altındaki **Commit changes** düğmesine basın.

## 3. Otomatik güncelleme dosyasını oluşturun
1. **Add file → Create new file**'a tıklayın.
2. Dosya adı kutusuna `.github/workflows/guncelle.yml` yazın. Her `/` işaretinden sonra GitHub önceki kısmı klasöre çevirir.
3. Büyük alana `guncelle.yml` dosyasının içeriğini olduğu gibi yapıştırın.
4. **Commit changes**'e basın ve açılan pencerede tekrar onaylayın.

## 4. Yazma izni verin
1. **Settings → Actions → General** sayfasını açın.
2. En üstteki seçeneklerde **Allow all actions and reusable workflows** seçili olsun.
3. En alttaki **Workflow permissions** bölümünde **Read and write permissions** seçin ve **Save**'e basın.

## 5. İlk çalıştırma
1. **Actions** sekmesini açın.
2. Soldan **Fenerbahçe takvimini güncelle**'yi seçin.
3. **Run workflow → Run workflow**'a basın.
4. Yaklaşık 1 dakika sonra yeşil bir tik görmelisiniz. Kırmızı çarpı çıkarsa üzerine tıklayıp ekran görüntüsünü paylaşın.

## 6. iPhone'a abone olun (her takvim için ayrı)
1. **Ayarlar → Takvim → Hesaplar → Hesap Ekle → Diğer → Abone Olunan Takvim Ekle** yolunu izleyin.
2. Sunucu kutusuna aşağıdaki adreslerden birini yazın. `KULLANICIADI` yerine kendi GitHub kullanıcı adınızı koyun:
   - Futbol: `https://raw.githubusercontent.com/KULLANICIADI/fenerbahce-takvim/main/futbol.ics`
   - Basketbol: `https://raw.githubusercontent.com/KULLANICIADI/fenerbahce-takvim/main/basketbol.ics`
3. **İleri**'ye, ardından **Kaydet**'e basın.

Mac'te **Takvim → Dosya → Yeni Takvim Aboneliği…** yolunu kullanın. "Otomatik yenile" ayarını **Her 15 dakikada bir** yapın. "Konum" olarak **iCloud** seçerseniz takvim iPhone'da da görünür.

## Sonra
- Hiçbir şey yapmanıza gerek yok. Skorlar, saat değişiklikleri ve yeni maçlar kendiliğinden gelir.
- Türkiye Kupası ve Süper Kupa maçları iPhone kestirmesiyle gelir (en alttaki bölüm).

## Basketbol Süper Ligi için iPhone kestirmesi

Mackolik, GitHub'ın sunucularından gelen istekleri engelliyor. Bu yüzden sayfayı iPhone okur ve GitHub'a gönderir. GitHub da `mackolik.html` dosyası geldiğinde takvimi hemen günceller.

### A. GitHub'da erişim anahtarı (token) oluşturun
1. GitHub'da sağ üstteki profil resminize tıklayın ve **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token** yolunu izleyin.
2. Ayarları şöyle yapın:
   - **Token name:** `iphone-mackolik`
   - **Expiration:** 1 yıl
3. **Repository access** bölümünde **Only select repositories** seçin ve `fenerbahce-takvim` reposunu seçin.
4. **Permissions → Repository permissions → Contents** ayarını **Read and write** yapın.
5. **Generate token**'a basın ve çıkan `github_pat_...` ile başlayan anahtarı kopyalayın. Bu anahtar bir daha gösterilmez.

### B. Kestirmeyi oluşturun (Kestirmeler uygulaması → +)
Kestirmeye sırayla şu 5 eylemi ekleyin:
1. **URL'nin İçeriğini Al:** Adres olarak `https://www.mackolik.com/basketbol/takim/fenerbah%C3%A7e-tarfin/ma%C3%A7lar/ed2r3ymxmshlhiq6nzjrawsb2` girin.
2. **Base64 Kodla:** Seçeneklerde **Satır Sonları: Yok** seçin.
3. **URL'nin İçeriğini Al:**
   - Adres: `https://api.github.com/repos/KULLANICIADI/fenerbahce-takvim/contents/mackolik.html`
   - Yöntem: **GET**
   - Başlıklar: `Authorization` = `Bearer github_pat_...`, `Accept` = `application/vnd.github+json`
4. **Sözlük Değerini Al:** Anahtar olarak `sha` yazın.
5. **URL'nin İçeriğini Al:**
   - Adres: 3. adımdakiyle aynı
   - Yöntem: **PUT**
   - Başlıklar: 3. adımdakiyle aynı
   - İstek Gövdesi: **JSON**
   - Alanlar:
     - `message` (Metin): `Mackolik güncellendi`
     - `content` (Metin): 2. adımın sonucu (**Base64 Kodlanmış**)
     - `sha` (Metin): 4. adımın sonucu (**Sözlük Değeri**)

Kestirmeye `Mackolik → GitHub` adını verin ve bir kez ▶︎ ile çalıştırın. Ardından GitHub'da **Actions** sekmesinde yeni bir çalışma başlamış olmalı.

### C. Otomatik çalıştırın
1. Kestirmeler uygulamasında **Otomasyon → + → Günün Saati** yolunu izleyin.
2. Saati seçin ve tekrarı **Her Gün** yapın.
3. **Hemen Çalıştır** seçeneğini seçin ve **Çalıştırıldığında Bildir** seçeneğini kapatın.
4. Kestirme olarak `Mackolik → GitHub`'ı seçin.
5. Bu otomasyonu günde birkaç saat için tekrarlayın, örneğin 12:00, 18:00, 21:00 ve 23:30. Maç akşamları ek saatler de koyabilirsiniz.

## Futbol kupa maçları için ikinci kestirme (Türkiye Kupası, Süper Kupa)
1. `mackolik_futbol.html` dosyasını repoya yükleyin.
2. `Mackolik GitHub` kestirmesini çoğaltın (**Duplizieren**) ve kopyaya `Mackolik Futbol` adını verin.
3. Kopyada üç adresi değiştirin:
   - 1. eylem: `https://www.mackolik.com/takim/fenerbah%C3%A7e/ma%C3%A7lar/8lroq0cbhdxj8124qtxwrhvmm`
   - 3. ve 5. eylem: `https://api.github.com/repos/KULLANICIADI/fenerbahce-takvim/contents/mackolik_futbol.html`
4. İlk kestirmenin (`Mackolik GitHub`) en sonuna **Kurzbefehl ausführen** eylemini ekleyip `Mackolik Futbol`'u seçin. Böylece mevcut otomasyonlar ikisini de çalıştırır.
