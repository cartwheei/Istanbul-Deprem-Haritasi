# İstanbul Deprem Haritası

[Türkçe](#türkçe) · [English](#english) · **Canlı / Live:** https://cartwheei.github.io/Istanbul-Deprem-Haritasi/

## Türkçe

Anadolu Yakası'nda bir adresin İBB mikrobölgeleme çalışmasına (2009) göre hangi
yer sarsıntısı sınıfında olduğunu ve İstanbul çevresindeki son depremleri (USGS)
gösteren ücretsiz harita.

> Harita **zemini** gösterir, binanızı değil. Veri 2009 tarihlidir, yalnızca
> Anadolu Yakası'nı kapsar ve 250 m çözünürlüktedir; parsel bazlı zemin etüdünün
> yerini tutmaz.

### Çalıştırma

```bash
npm install
cp .env.example .env.local   # VITE_MAPBOX_TOKEN değerini girin
npm run dev                  # http://localhost:3000
```

- Node.js 20.19+
- Token: `cartwheel` Mapbox hesabından, URL kısıtlı **public (`pk.`)** token.
  Commit etmeyin; yayında GitHub secret `VITE_MAPBOX_TOKEN` kullanılır.
- `master`'a her push GitHub Actions ile GitHub Pages'e yayınlanır.
- Bölgeleme GeoJSON'u (`public/data/`) rapor şekillerinden `scripts/zonation/`
  betikleriyle üretilir. Kaynak PDF'ler `kaynaklar/` altındadır ve git dışında tutulur.

## English

A free map showing which ground-shaking class an address on Istanbul's Anatolian
side falls into, per İBB's 2009 microzonation study, plus recent earthquakes
around Istanbul from USGS.

> The map shows **soil**, not your building. Data is from 2009, covers the
> Anatolian side only, and has 250 m resolution; it does not replace a
> parcel-level soil survey.

Run: `npm install`, copy `.env.example` to `.env.local` and set a URL-restricted
public Mapbox token, then `npm run dev`. Requires Node.js 20.19+.

## Veri / Data

- Yer sarsıntısı (PGA, 475 yıllık) ve sıvılaşma tehlikesi: İBB Deprem ve Zemin İnceleme
  Müdürlüğü mikrobölgeleme raporları – Anadolu Yakası (2009), Avrupa Yakası Güneyi (2007),
  250 m kare: https://depremzemin.ibb.istanbul/
- Mahalle bazlı 7,5 Mw gece senaryosu ve 2017 bina sayıları: İBB Açık Veri Portalı
  (İBB Açık Veri Lisansı): https://data.ibb.gov.tr/
- Mahalle sınırları: OpenStreetMap katkıcıları (ODbL)
- PGA'dan hissedilme şiddeti (MMI) dönüşümü: Wald ve ark. 1999
- USGS Earthquake API: https://earthquake.usgs.gov/fdsnws/event/1/

## Lisans / License

MIT
