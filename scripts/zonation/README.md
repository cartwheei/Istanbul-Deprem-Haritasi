# Yer sarsıntısı bölgelemesi: rapor şekillerinden vektör veri

İBB mikrobölgeleme raporlarındaki "Yer Sarsıntı Tehlikesine göre Bölgeleme" şekilleri
250 m x 250 m'lik karelerden oluşur. Bu klasördeki betikler her karenin sınıfını
şekilden okur, kareyi gerçek koordinatına yerleştirir ve GeoJSON üretir.

Kaynak PDF'ler ve şekil görüntüleri `kaynaklar/` altındadır (git dışı, bkz. kök README).

## Kaynaklar

| Yaka | Şekil | Dosya |
|---|---|---|
| Anadolu (2009) | Cilt 2, s.157, Şekil 13.5.29 | `kaynaklar/anadolu/Anadolu_Yer_Sarsintisi_Sekil_13.5.29_s157_orijinal.jpeg` |
| Avrupa Güneyi (2007) | Ana rapor s.231, Şekil 8.3.3.3.1 | `kaynaklar/avrupa/Avrupa_Yer_Sarsintisi_Sekil_8.3.3.3.1_s231_orijinal.png` |

## Çıktı formatı (iki yaka için ortak)

`public/data/yer-sarsintisi-<yaka>.geojson`, WGS84 (EPSG:4326), koordinatlar 6 ondalık:

```json
{
  "type": "FeatureCollection",
  "metadata": {
    "side": "anadolu | avrupa",
    "source": "İBB ... rapor adı, şekil no, sayfa",
    "source_crs": "EPSG:xxxx",
    "cell_size_m": 250,
    "cell_counts": { "Ags": 0, "Bgs": 0, "Cgs": 0, "Dgs": 0 },
    "generated_by": "scripts/zonation/<betik>.py"
  },
  "features": [
    { "type": "Feature",
      "properties": { "zone": "Ags", "side": "anadolu" },
      "geometry": { "type": "Polygon | MultiPolygon", "coordinates": [] } }
  ]
}
```

- `zone` sadece `Ags`, `Bgs`, `Cgs`, `Dgs` değerlerinden biri.
- Aynı sınıftaki komşu kareler birleştirilir (sınıf başına bir MultiPolygon yeterli).
- Renk verinin içinde tutulmaz; renkleri uygulama belirler.

Kontrol amaçlı kare bazlı çıktı: `scripts/zonation/out/<yaka>-cells.csv`
(`col,row,x_src,y_src,lon,lat,zone,confidence`). Bu klasör git dışıdır.

## Çalıştırma

```bash
python3 -m venv .venv-zonation && .venv-zonation/bin/pip install pillow numpy pyproj shapely pymupdf pytest
.venv-zonation/bin/python scripts/zonation/anadolu.py
.venv-zonation/bin/python scripts/zonation/avrupa.py
```
