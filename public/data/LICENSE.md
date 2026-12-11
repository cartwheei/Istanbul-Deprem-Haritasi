# Veri dosyalarının lisansı / Data licensing

Bu klasördeki veri dosyaları projenin MIT lisansı kapsamında **değildir**. Her
dosyanın kaynağı ve kullanım koşulları aşağıdadır.

The data files in this folder are **not** covered by the project's MIT licence.
Each file's source and terms are listed below.

## `mahalle-sinirlari.geojson`

İstanbul mahalle sınırları. Her mahalle için ilçe adı, mahalle adı ve UAVT kodu içerir.

- **Lisans: [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/)**
- Sınırlar © [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright),
  Overpass API ile alınmış, İBB mahalle listesine eşlenmiş ve sadeleştirilmiştir.
  OpenStreetMap'ten türetildiği için bu dosya da ODbL ile paylaşılır: kaynağı
  belirterek kullanabilir, değiştirebilir ve dağıtabilirsiniz. Türettiğiniz veri
  tabanını herkese açık kullanırsanız onu da ODbL ile paylaşmanız gerekir.
- Mahalle adları ve UAVT kodları: [İBB Açık Veri Portalı](https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c),
  İstanbul Büyükşehir Belediyesi Açık Veri Lisansı.
- Üretim: `scripts/mahalle/build_mahalle.py`

Attribution: © OpenStreetMap contributors (ODbL 1.0). Neighbourhood names and
UAVT codes come from the İBB Open Data Portal (İBB Open Data Licence).

## `pga-anadolu.geojson`, `pga-avrupa.geojson`, `sivilasma-anadolu.geojson`, `sivilasma-avrupa.geojson`

En büyük yer ivmesi (PGA) ve sıvılaşma tehlikesi sınıfları, 250 m × 250 m kareler.

- **Kaynak:** İBB Deprem ve Zemin İnceleme Müdürlüğü,
  [İstanbul İli Mikrobölgeleme Projeleri](https://depremzemin.ibb.istanbul/tr/istanbul-ili-mikrobolgeleme-projeleri):
  Anadolu Yakası Mikrobölgeleme Raporu (2009) ve Avrupa Yakası Güneyi
  Mikrobölgeleme Raporu (2007). Şekil ve sayfa numaraları her dosyanın
  `metadata.source` alanında ve `scripts/zonation/SOURCES.md` içindedir.
- Bu dosyalar rapor şekillerinden `scripts/zonation/` betikleriyle
  sayısallaştırılmıştır. Özgün verinin hakları **İBB'ye aittir**. Bu proje
  bu veriler için bir lisans vermez. Kaynak gösterilerek, kamuyu bilgilendirme
  amacıyla sunulmaktadır. Yeniden kullanmadan önce İBB'nin koşullarını
  kontrol edin.
- Sayısallaştırma kaynaklı hatalar olabilir. Resmî değerler için özgün raporlara
  başvurun.

Rights to the underlying data belong to the Istanbul Metropolitan Municipality
(İBB). This project grants no licence for these files. They are provided with
attribution for public information. Check İBB's terms before reuse.
