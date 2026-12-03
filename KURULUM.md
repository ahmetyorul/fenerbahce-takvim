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
- Futbolda Türkiye Kupası maçları otomatik gelmez. Bu maçları `futbol_maclar.json` dosyasına elle eklemeniz gerekir.
