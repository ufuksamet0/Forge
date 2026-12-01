# Forge — onaylı kodlama ajanı

Repo bağlantısı, AI planı, en çok sekiz adımlı gerçek model/araç döngüsü, izole komut/test, diff ve commit kapısı.

Ürünleştirme uygulanıyor. Derleme, birim testi ve canlı kanıtlar ayrı izlenir; bu sürüm tüm kabul testleri tamamlanmış bir final release olarak etiketlenmedi.

## Bağımsız kurulum

macOS, Linux veya Windows üzerinde Python 3.12+ ve Linux container çalıştırabilen Docker Desktop/Engine + Compose gerekir. Bu klasör diğer dokuz proje olmadan kullanılabilir.

```sh
python3 scripts/product.py up --build -d
```

Windows PowerShell'de aynı komutu `python` ile çalıştırın. Arayüz: http://localhost:3002. İlk açılışta **Create owner access**, ardından anahtarı **Copy access key for recovery** ile güvenli biçimde saklayın. Anahtar tarayıcı sekmesi oturumunda tutulur.

Sağlayıcı için `AI_PROVIDER_FILE` ortam değişkenini özel dosyanıza ayarlayın. CV paketi içinde üst klasördeki AIprovider.md otomatik okunur. Dosya biçimi `baseurl=...`, `api=...`, `model id=...`; alternatif olarak AI_BASE_URL, AI_API_KEY, AI_MODEL ortam değişkenlerini kullanın. Kimlik bilgilerini repoya eklemeyin. Web'de sağlayıcı yapılandırması yetkili ve gerekli bağlamın dışarı gönderilmesini belirler. Normal testler sağlayıcıya çağrı yapmaz.

Demo için açıkça `AI_MODE=demo` kullanın. OmniStudio medya demosu ayrıca `MEDIA_BACKEND=demo` ister. Ürün profili model hatasında sentetik başarıya dönmez. `.env.example` port ve yerel model ayarlarını açıklar. Python sağlayıcı istemcilerinde `AI_DAILY_REQUEST_LIMIT` varsayılanı 1000 dış istek/UTC gündür; 0 dış çağrıyı kapatır.

## İşletim ve yedek

```sh
python3 scripts/product.py ps
python3 scripts/product.py logs --tail 100
python3 scripts/product.py backup ../02-Forge-backup.tar.gz
python3 scripts/product.py restore ../02-Forge-backup.tar.gz --target ../02-Forge-restored
python3 scripts/product.py stop
python3 scripts/product.py start
```

Yedek komutu tutarlılık için bu ürünün servislerini durdurur, /data ve /work volume içeriğini alır ve önceden çalışan servisleri yeniden başlatır. Model cache'i hariçtir. Kurulum şifreleme/imza anahtarları yedeğe dahildir; arşivi özel saklayın. Restore yalnız boş ayrı dizine çıkarır ve SHA-256 kontrol eder; çalışan volume'u otomatik değiştirmez. `down -v` veriyi siler; rutin durdurmada kullanmayın.

## Mimari

FastAPI/SQLAlchemy + SQLite, Next.js. Komutlar ayrı Docker engine içinde; host Docker socket bağlanmaz. Her kurulum tek API replika kullanır. Veritabanı, anahtarlar, model ayarları ve volume'lar diğer projelerden bağımsızdır. API ve web host portları varsayılan olarak loopback'e bağlanır.

## Portföy senaryosu

Build ekranında küçük bir repo görevi verin; planı onaylayın, diffi inceleyin, testten sonra birleştirin.

## Doğrulama ve açık sınırlar

Docker içinde gerçek model görevinin tamamı ve yeniden başlatma/merge kanıtı; bağımsız kurulumda repo içeriğinin /work altında hazırlanması. macOS üzerinde yerel kontroller yürütülüyor. Linux/macOS/Windows için eklenen CI iş akışları henüz uzakta çalıştırılmadı; tüm host platformları doğrulanmış sayılmaz. Güncel kanıtlar `docs/evidence/` altında, açık madde envanteri `docs/PRODUCTIZATION_AUDIT.md` dosyasındadır.

Eski faz belgeleri [LEGACY_README](docs/LEGACY_README.md) altında tarihsel kayıt olarak korunur; eski demo/üçüncü taraf entegrasyon iddiaları yeni profilin kanıtı değildir.
