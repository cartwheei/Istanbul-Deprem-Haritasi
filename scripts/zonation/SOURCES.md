# Kaynak şekiller ve sınıf tanımları

Tüm PDF'ler İBB Deprem ve Zemin İnceleme Müdürlüğü sayfasından:
https://depremzemin.ibb.istanbul/tr/istanbul-ili-mikrobolgeleme-projeleri
Yerel kopyalar ve çıkarılmış görüntüler `kaynaklar/<yaka>/` altında (git dışı).
Sayfa numaraları PDF sayfasıdır (raporun basılı sayfa numarası değil).

## PGA (yer yüzeyi, vadi/havza düzeltmeli)

| Yaka | Şekil | Dosya | Lejant (g) |
|---|---|---|---|
| Anadolu | Cilt 2 s.151, Şekil 13.5.23 | `Anadolu_PGA_Sekil_13.5.23_s151_orijinal.jpeg` (1122×794) | 0,20–0,35 · 0,35–0,50 · 0,50–0,65 · 0,65–0,85 · 0,85–1,20 |
| Avrupa | Ana rapor s.226, Şekil 8.3.2.1.7 | `Avrupa_PGA_Sekil_8.3.2.1.7_s226_orijinal.jpeg` (1087×609) | < 0,3 · 0,3–0,5 · 0,5–0,7 · 0,7–0,9 · ≥ 0,9 |
| Avrupa (çapraz kontrol) | 2007 raporu s.36, Şek. 8.1.2.3 | `Avrupa_2007_s36_orijinal.jpeg` | aynı |

Not: Avrupa PGA'nın 2007 şekliyle çapraz kontrolü (%100 uyum) bağımsız değildir; aynı veriye dayanır. Ayrıca Boğaz'ın iki yakası farklı çalışmalardan (Anadolu 2009, Avrupa 2007) geldiğinden iki yaka arasındaki değerler kesin olarak karşılaştırılabilir değildir.

Girdi hareketi:
- **Avrupa:** 2007 raporu s.29 akış şeması "PGA at Engineering Bedrock 10%PE in 50 years". Ana rapor s.261 de PGA'yı "her 50 yıl için %10" olarak anar.
- **Anadolu:** Cilt 2 s.145–146'ya göre şebeke başına mühendislik anakayasındaki PGA ile ölçeklenmiş 1999 İzmit/Düzce kayıtları kullanılmış. Olasılıksal tehlike analizi (s.85–89) %50, %10 ve %2 / 50 yıl haritaları üretmiş. Hangisinin girdi olarak alındığı bu sayfalarda açıkça yazmıyor; yöntem ve danışman (OYO) Avrupa ile aynı olduğundan %10 / 50 yıl (475 yıl) varsayılır. **Doğrulanmadı.**

## Sıvılaşma (grid bazlı, 250 m)

Sınıf eşikleri iki raporda da aynı (Iwasaki PL, ilk 20 m):

| Sınıf | Ölçüt | Kaynak |
|---|---|---|
| AL | PL > 15 (yüksek) | Avrupa 2007 s.43 Tablo 8.2.1.1; Avrupa ana rapor s.241 Tablo 8.4.2.5.1; Anadolu özet s.76 |
| BL | 5 ≤ PL ≤ 15 (orta) | aynı |
| CL | PL < 5 (düşük) | aynı |

| Yaka | Şekil | Dosya | Not |
|---|---|---|---|
| Anadolu | Cilt 2 s.123, Şekil 13.4.10 "Grid bazlı sıvılaşma tehlike haritası" | `Anadolu_Sivilasma_Sekil_13.4.10_s123_sayfa_250dpi.png` (2067×2924) | Sayfaya 90° döndürülmüş (kuzey solda). Lejant: AL kırmızı, BL sarı, CL yeşil. Tepe gölgelendirmesi ve camgöbeği dereler üstte. |
| Avrupa | Ana rapor s.248, Şekil 8.4.2.6 "Sıvılaşma Tehlike Haritası" | `Avrupa_Sivilasma_Sek_8.4.2.6_s248_sayfa_250dpi.png` (2067×2924) | Sayfaya 90° döndürülmüş. Lejant: AL kırmızı, BL sarı, CL mavi. |

Doğrulama sayıları:
- **Anadolu:** Cilt 2 s.111 Tablo 13.4.5 (250 m grid): AL 358 (%4,1), BL 374 (%4,3), CL 183 (%2,1), CL (PL=0) 7.873 (%89,6), toplam 8.788. Haritada PL=0 hücreleri renksizdir.
- **Avrupa:** Raporda grid bazlı sayı bulunamadı.
- **Eksik sayım uyarısı:** Anadolu şekli (Cilt 2 Şekil 13.4.10) Tablo 13.4.5'ten daha az kare gösterir: sayısallaştırılan AL 213 / BL 296 / CL 120, tablo 358 / 374 / 183 (şeklin kendisinde görsel olarak yaklaşık 215 / 345 / 140). Avrupa da hafif eksik sayılmış olabilir. Bu nedenle renksiz sıvılaşma alanları "haritada işaretli değil" anlamına gelir, "güvenli" anlamına gelmez.

## Mahalle verisi

- **Senaryo:** İBB Açık Veri "Deprem Senaryosu Analiz Sonuçları" (7,5 Mw gece senaryosu, 959 mahalle).
- **Bina sayıları:** İBB Açık Veri "Mahalle Bazlı Bina Analiz Verisi" (2017). Aynı UAVT kodlarıyla 959 satır. Toplam bina sayısı yaş gruplarının toplamıdır (1980 öncesi + 1980–2000 + 2000 sonrası).

## Bağlantılar (2026-12-10'da HTTP 200 doğrulandı)

- Riskli yapı tespiti (e-Devlet): https://www.turkiye.gov.tr/csb-riskli-yapi-tespiti-4609
- Toplanma alanı sorgulama (e-Devlet): https://www.turkiye.gov.tr/afet-ve-acil-durum-yonetimi-acil-toplanma-alani-sorgulama
