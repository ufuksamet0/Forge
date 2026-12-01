# Ürün durumu

Repo bağlantısı, AI planı, en çok sekiz adımlı gerçek model/araç döngüsü, izole komut/test, diff ve commit kapısı.

## Mimari

FastAPI/SQLAlchemy + SQLite, Next.js. Komutlar ayrı Docker engine içinde; host Docker socket bağlanmaz.

## Kabul senaryosu

Build ekranında küçük bir repo görevi verin; planı onaylayın, diffi inceleyin, testten sonra birleştirin.

## Açık doğrulamalar

Docker içinde gerçek model görevinin tamamı ve yeniden başlatma/merge kanıtı; bağımsız kurulumda repo içeriğinin /work altında hazırlanması.

CI tanımı `.github/workflows/verify.yml` içindedir; tanım eklenmesi başarılı CI çalışması anlamına gelmez.
