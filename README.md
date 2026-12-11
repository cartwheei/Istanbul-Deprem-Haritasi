# İstanbul Deprem Haritası

[Türkçe](#türkçe) · [English](#english) · **Canlı / Live:** https://cartwheei.github.io/Istanbul-Deprem-Haritasi/

## Türkçe

Bir adresin İBB mikrobölgeleme çalışmalarına (Anadolu 2009, Avrupa Güneyi 2007)
göre yer sarsıntısı (PGA) ve sıvılaşma sınıfını ve İstanbul çevresindeki son
depremleri (USGS) gösteren ücretsiz harita.

> Harita **zemini** gösterir, binanızı değil. Veri 2007/2009 tarihlidir, Anadolu
> Yakası ve Avrupa Yakası Güneyi'ni kapsar (Avrupa kuzeyi kapsam dışı), 250 m
> çözünürlüktedir; parsel bazlı zemin etüdünün yerini tutmaz.

### Çalıştırma

```bash
npm install
cp .env.example .env.local   # VITE_MAPBOX_TOKEN değerini girin
npm run dev                  # http://localhost:3000
```

- Node.js 22.12+
- Token: `cartwheel` Mapbox hesabından, URL kısıtlı **public (`pk.`)** token.
  Commit etmeyin; yayında GitHub secret `VITE_MAPBOX_TOKEN` kullanılır.
- `master`'a her push GitHub Actions ile GitHub Pages'e yayınlanır.
- Bölgeleme GeoJSON'u (`public/data/`) rapor şekillerinden `scripts/zonation/`
  betikleriyle üretilir. Kaynak PDF'ler `kaynaklar/` altındadır ve git dışında tutulur.

## English

A free map showing the ground-shaking (PGA) and liquefaction class of an address
per İBB's microzonation studies (Anatolian side 2009, southern European side
2007), and recent earthquakes around Istanbul from USGS.

> The map shows **soil**, not your building. Data is from 2007/2009, covers the
> Anatolian side and southern European side only, and has 250 m resolution; it
> does not replace a parcel-level soil survey.

Run: `npm install`, copy `.env.example` to `.env.local` and set a URL-restricted
public Mapbox token, then `npm run dev`. Requires Node.js 22.12+.

## Veri / Data

- Yer sarsıntısı (PGA) ve sıvılaşma tehlikesi: İBB Deprem ve Zemin İnceleme
  Müdürlüğü mikrobölgeleme raporları – Anadolu Yakası (2009), Avrupa Yakası Güneyi (2007),
  250 m kare: https://depremzemin.ibb.istanbul/ (475 yıllık / 50 yılda %10 esası Avrupa
  raporunda açıkça belirtilir; Anadolu için aynı yöntem ve danışman (OYO) nedeniyle varsayılmıştır)
- Mahalle sınırları: © OpenStreetMap katkıcıları (ODbL); mahalle adları ve UAVT kodları:
  İBB Açık Veri Portalı (İBB Açık Veri Lisansı): https://data.ibb.gov.tr/
- Altlık harita: © Mapbox © OpenStreetMap
- PGA'dan hissedilme şiddeti (MMI) dönüşümü: Wald ve ark. 1999
- USGS Earthquake API: https://earthquake.usgs.gov/fdsnws/event/1/

## Lisans / License

- **Kod:** [MIT](LICENSE).
- **Veri dosyaları (`public/data/`):** MIT kapsamında değildir.
  `mahalle-sinirlari.geojson` OpenStreetMap'ten türetildiği için ODbL 1.0
  lisanslıdır. PGA ve sıvılaşma dosyaları İBB raporlarından sayısallaştırılmıştır,
  hakları İBB'ye aittir. Ayrıntılar: [`public/data/LICENSE.md`](public/data/LICENSE.md).

Code is MIT-licensed. Data files are not: the neighbourhood boundaries are ODbL
(derived from OpenStreetMap) and the PGA and liquefaction layers belong to İBB.
See [`public/data/LICENSE.md`](public/data/LICENSE.md).
