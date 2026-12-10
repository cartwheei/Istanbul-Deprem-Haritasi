# İstanbul Deprem Haritası

İstanbul Büyükşehir Belediyesi'nin Anadolu Yakası mikrobölgeleme (2009) zemin etüdü verisini ve USGS'ten son depremleri gösteren harita uygulaması.

Canlı: https://cartwheei.github.io/Istanbul-Deprem-Haritasi/

## Geliştirme

Gereksinim: Node.js 20.19+

```bash
npm install
cp .env.example .env.local   # VITE_MAPBOX_TOKEN değerini girin
npm run dev                  # http://localhost:3000
```

Diğer komutlar: `npm run build`, `npm run preview`, `npm run lint`.

## Mapbox token

- Harita stili `cartwheel` Mapbox hesabına ait, token da aynı hesaptan alınmalı.
- Sadece **public (`pk.`)** token kullanın ve Mapbox panelinden URL kısıtı ekleyin: `https://cartwheei.github.io`, `http://localhost:3000`.
- Token'ı asla commit etmeyin: yerelde `.env.local`, yayında GitHub secret `VITE_MAPBOX_TOKEN`.

## Yayınlama

`master` dalına her push'ta GitHub Actions (`.github/workflows/deploy.yml`) projeyi derleyip GitHub Pages'e yayınlar.

## Kaynaklar

- USGS Earthquake API: https://earthquake.usgs.gov/fdsnws/event/1/
- İBB Deprem ve Zemin İnceleme Müdürlüğü: https://depremzemin.ibb.istanbul/
