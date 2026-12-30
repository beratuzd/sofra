# Sofra

Tarif, yemek planı ve market listesi uygulaması. Python ve tkinter ile yazıldı, verilerin kendi bilgisayarında durur.

A recipe, meal plan and shopping app in Python and tkinter. Your data is kept on your computer.

## Özellikler

- **Tarifler:** malzemeler, yapılış, notlar, fotoğraf, puan, favori, başa sabitleme, iç içe kategoriler.
  Fotoğrafı olmayan her tarif için, kendi malzemelerinin renklerinden bir tabak çizilir.
- **Arama:** ada, malzemeye ya da her şeye göre; puana göre süzme; ada, puana, tarihe, süreye göre sıralama
- **Porsiyon ve ölçü:** istediğin kişi sayısına göre hesap, metrik ve ABD ölçüleri, fırın sıcaklığı çevirme
- **Pişirme modu:** büyük yazıyla adım adım ya da bütün adımlar bir arada, üstü çizilebilen malzemeler,
  metindeki sürelerden sayaç. Sen basmadan sonraki adıma geçmez, pişirirken ekran kapanmaz (Windows, macOS).
- **Sayaçlar:** aynı anda istediğin kadar
- **Yemek planı:** hafta ve ay görünümü, sürükle bırak, tekrar kullanılabilen menüler, takvime aktarma (.ics)
- **Market listesi:** birden çok liste, reyona ya da tarife göre gruplama, aynı malzemeleri toplama
- **Dolap:** açılıp kapanan buzdolabı ve kiler, raflar, kalan güne göre renkler, tahmini son günler
- **Öneriler:** dolaptakilerle ne pişer, bitmek üzere olanları hangi tarif kurtarır, "bugün ne yesek" çarkı
- **Bütçe:** haftalık ya da aylık, market listesinden kendiliğinden hesaplanır; ödenen fiyat düzeltilebilir
- **Beslenme:** tariflerin tahmini değerleri, günlük, hedefler, son yedi gün. Sağlık önerisi değildir.
- **Alerjiler:** dokuz alerjen ve kendi kelimelerin için uyarı; malzemelerin yerine ne konabileceği.
  Yalnızca malzeme adlarına bakılır, etiketleri kendin kontrol etmelisin.
- **Tarif alma:** TheMealDB'de arama, bütün türleri ve yemekleri tek seferde ekleme, bir tarif sayfasının adresi, yapıştırılan metin ya da başka bir Sofra'nın dosyası
- **Paylaşma:** PDF, düz yazı, e-posta, tarif dosyası; market listesi için telefona QR kod ya da aynı Wi-Fi'da canlı bağlantı
- **Barkod:** numaradan ya da fotoğraftan ürün ekleme
- **Sesli okuma:** pişirme modunda adımları bilgisayarın kendi sesiyle okur
- **Yazılı komutlar (Türkçe ve İngilizce, internetsiz):** "salıya menemen ekle", "10 dakikalık sayaç kur", "ne pişirebilirim?"
- **Yapay zekâ yardımcısı (isteğe bağlı, kendi anahtarınla):** Claude, Gemini, Groq, OpenRouter ya da OpenAI biçimini
  konuşan başka bir hizmet. Tarif arar, plan yapar, listeye ekler, dolabının fotoğrafından fikir verir. Hiçbir şey silemez.
- **Topluluk (isteğe bağlı):** birinizin açtığı küçük bir sunucuda tarif, fotoğraf ve yorum paylaşma; şikâyet etme,
  kişi gizleme, yönetici anahtarı
- **Telefon sürümü:** Android'de Pydroid 3 ile
- **Beş dil:** Türkçe, English, Deutsch, Français, Español
- **Açık ve koyu tema**, ya da bilgisayarla aynı
- **Yedek alma ve geri yükleme**, ayrıca her gün kendiliğinden

## Çalıştırma

Python 3.10 ya da yenisi gerekir. Windows:

```
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m sofra
```

macOS ve Linux:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m sofra
```

Veriler ev klasöründeki `.sofra-defter` içinde durur. Başka bir klasör için `SOFRA_DATA` değişkenini ayarla.

## İnternete ne gider?

Program internetsiz de çalışır. Yalnızca şu durumlarda bir şey gönderilir:

| Ne zaman | Nereye | Ne |
|---|---|---|
| Keşfet sayfasında arama | themealdb.com | Aradığın kelime |
| Tarif sayfasındaki malzeme resimleri (kapatılabilir) | themealdb.com | Malzemelerin İngilizce adları |
| Siteden tarif alma | Yazdığın site | Sayfa isteği |
| Barkod | openfoodfacts.org | Barkod numarası |
| Topluluk (bağlanırsan) | Yazdığın sunucu | Hesabın, paylaştığın tarifler, fotoğraflar ve yorumlar |
| Yapay zekâ yardımcısı (sen açarsan) | Seçtiğin hizmet | Yazdıkların ve yanıt için gereken tarif, plan, dolap bilgileri |

Yapay zekâ anahtarı ve topluluk oturumu `secrets.json` dosyasında durur, yedeklere ve tarif dosyalarına girmez.

TheMealDB için sitenin geliştirme ve öğrenme amaçlı `1` anahtarı kullanılır. Programı bir uygulama mağazasında
yayınlayacaksan kendi anahtarını alman gerekir.

## Topluluk sunucusu

Merkezi bir sunucu yok. Biriniz açar, ötekiler Topluluk sayfasına adresini yazar. Aynı evdeki bilgisayarlar için:

```
python -m sofra.server --host 0.0.0.0
```

Ekrana yazdığı adresi (`192.168.…:8765` gibi) ötekilerle paylaş. `--host` verilmezse yalnızca o bilgisayardan açılır.
İnternete açacaksan önüne HTTPS sağlayan bir ters vekil sunucu koy ve `--behind-proxy` ekle. Uygulama, ev ağı dışındaki
`http://` adreslerine bağlanmaz.

Başlatmadan önce `SOFRA_ADMIN` değişkenine uzun ve rastgele bir metin verirsen, o anahtarla giren kişi her paylaşımı
silebilir ve şikâyetleri okuyabilir. Parolalar scrypt ile saklanır, fotoğraflar yeniden çizilir (konum bilgisi silinir),
giriş denemeleri ve paylaşımlar sınırlıdır. Sunucuda paylaşılanlardan, sunucuyu açan kişi sorumludur.

## Telefonda (Android)

1. Google Play'den [Pydroid 3](https://play.google.com/store/apps/details?id=ru.iiec.pydroid3) uygulamasını kur.
2. `main.py` dosyasını ve `sofra` klasörünü telefonda aynı klasöre kopyala.
3. Pydroid'de `main.py` dosyasını açıp sarı çalıştır düğmesine bas. Ayrıca bir şey kurmak gerekmez; tarif fotoğrafları
   için Pydroid'in pip menüsünden `pillow` kurabilirsin.

Bilgisayardaki tariflerini götürmek için Ayarlar'dan yedek al, dosyayı `main.py`'nin yanına kopyala ve telefonda
Diğer > Yedekten yükle'yi seç. Telefon ve bilgisayar ayrı kayıt tutar. Telefonda olmayanlar: Keşfet, menüler, bütçe ve
beslenme sayfaları, PDF, sesli okuma, topluluk.

Telefon ekranlarını bilgisayarda görmek için: `python main.py --phone`

## Testler

```
python -m unittest discover -s tests -t .
```

Testler geçici klasörlerde ve internetsiz çalışır, kendi tariflerine dokunmaz.

## Dosyalar

| Yer | İçinde ne var |
|---|---|
| `sofra/core/` | Pencere açmadan çalışan her şey: ölçüler, süreler, reyonlar, plan, veri saklama |
| `sofra/ui/` | Ekranlar; `look.py` renkler ve stiller, `art.py` simgeler ve tabaklar, `kit.py` ortak parçalar |
| `sofra/mobile.py` | Telefon ekranları |
| `sofra/server.py` | Topluluk sunucusu |
| `sofra/i18n.py` | Beş dilin metinleri |

## Teşekkür

Fikri ve özellik listesi, [sefas24](https://github.com/sefas24)'ün Sofra projesinden esinlenmiştir. Kod sıfırdan yazılmıştır.
