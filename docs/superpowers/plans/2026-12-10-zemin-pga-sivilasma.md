# Zemin Katmanları (PGA + Sıvılaşma) ve Konum Kartı — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Haritada, iki yakada aynı g ölçeğinde PGA katmanı ve üstünde sıvılaşma katmanı gösterilecek. Tıklanan ya da aranan her noktada bir kart açılacak: zemin sarsıntısı, sıvılaşma, mahallenin 7,5 Mw senaryo sonuçları ve "ne yapmalıyım".

**Architecture:**
- **Veri hattı:** Python betikleri İBB rapor şekillerini okur ve `public/data/` altına statik GeoJSON üretir.
- **Hücre kümesi sabit:** Mevcut `scripts/zonation/out/<yaka>-cells.csv` dosyalarındaki 250 m hücre kümesi (EPSG:2320) kullanılır. Her yeni şekil sadece piksel→hücre kaydı (ölçek + kayma) ile bu kümeye oturtulur ve her hücrenin rengi okunur.
- **Uygulama:** React uygulaması GeoJSON'ları `fetch` ile yükler. Mapbox katmanları ve saf JS yardımcıları (`src/components/hazard.js`) tek bir yerden beslenir.

**Tech Stack:**
- **Veri:** Python 3.9 (pymupdf, pillow, numpy, pyproj, shapely, pytest).
- **Uygulama:** React 19, react-map-gl 8 / mapbox-gl 3, Vite 8, Vitest 5.

**Spec:** Bu planın "Kararlar" bölümü. Kararlar 2026-12-10 oturumunda kullanıcıyla netleşti.

## Kararlar (spec)

1. **Ana katman PGA.** Kaynak şekiller:
   - Anadolu: Cilt 2 s.151, Şekil 13.5.23.
   - Avrupa: ana rapor s.226, Şekil 8.3.2.1.7. Çapraz kontrol için 2007 raporu s.36, Şek. 8.1.2.3.
2. **Üst katman sıvılaşma.** Sınıflar AL (yüksek), BL (orta), CL (düşük). Açılıp kapatılabilir.
3. **Mahalle senaryosu katman değil, kartta bilgi olarak gösterilir.**
   - Kaynak: İBB Açık Veri "Deprem Senaryosu Analiz Sonuçları" (7,5 Mw gece senaryosu, 959 mahalle).
   - Mahalle sınırları: OpenStreetMap (ODbL, kaynak gösterilir).
4. **Mevcut Ags–Dgs katmanı haritadan ve karttan tamamen kalkar.** Betikleri ve hücre CSV'leri kalır. `public/data/yer-sarsintisi-*.geojson` silinir. Mapbox stilindeki eski `cartwheel-8niv4uha` raster katmanı gizli kalır.
5. **PGA'nın yanında "yaklaşık hissedilme" ifadesi gösterilir.** Kaynak Wald ve ark. (1999); kartta "yaklaşık" diye işaretlenir.
6. **Kapsam dışı bölgeler.** Zemin satırları "Bu bölge için zemin verisi yok" der. Mahalle bilgisi şehrin tamamında gösterilir.

## Global Constraints

- **Veri dosyaları:** Tüm koordinatlar WGS84, 6 ondalık. Kaynak CRS EPSG:2320 (ED50 / TM30).
- **Hücre kümeleri:** Anadolu'da 8.743, Avrupa'da 2.880 hücre (`out/*-cells.csv`). Yeni çıktılar bu kümenin dışına hücre eklemez.
- **PGA özellikleri:**
  - `pga_min` ve `pga_max`: g cinsinden. Açık uçlu aralıkta ilgili uç `null`.
  - `pga_rep`: renk için temsilî değer. Kapalı aralıkta orta nokta. Avrupa "< 0,3" için 0,25, "≥ 0,9" için 1,0.
  - `side`.
- **PGA aralıkları (lejantlardan, aynen):**
  - Anadolu: 0,20–0,35 · 0,35–0,50 · 0,50–0,65 · 0,65–0,85 · 0,85–1,20.
  - Avrupa: < 0,3 · 0,3–0,5 · 0,5–0,7 · 0,7–0,9 · ≥ 0,9.
- **Sıvılaşma özellikleri:** `liq` ∈ {`AL`,`BL`,`CL`} ve `side`. Sınıfsız hücre çıktıya yazılmaz.
- **Hissedilme eşikleri (Wald 1999, PGA g):** VI 0,092–0,18 "Güçlü" · VII 0,18–0,34 "Çok güçlü" · VIII 0,34–0,65 "Şiddetli" · IX 0,65–1,24 "Çok şiddetli" · X+ ≥ 1,24 "Aşırı şiddetli".
- **Renkler:**
  - PGA rampası (g → renk): 0,2 `#ffffb2`, 0,4 `#fecc5c`, 0,6 `#fd8d3c`, 0,8 `#f03b20`, 1,0 `#bd0026`.
  - Sıvılaşma: AL `#08519c`, BL `#3182bd`, CL `#9ecae1`.
- **Metin:**
  - Arayüz Türkçe. "Risk" yerine "tehlike" kullanılır.
  - Kartın kaynak satırı: "İBB Mikrobölgeleme (Anadolu 2009 / Avrupa Güneyi 2007) · 250 m kare · parsel bazlı zemin etüdünün yerini tutmaz".
- **Kurallar:**
  - Sır ya da token commit'lenmez. `kaynaklar/` git dışıdır.
  - Push yapılmaz. Commit yerel dala (`feat/zemin-katmanlari`) yapılır.

## Review Focus

1. **Avrupa açık uçlu PGA aralıkları.** "< 0,3" ve "≥ 0,9" kartta "en fazla 0,3 g" / "en az 0,9 g" yazmalı, hissedilme de buna göre "VII veya altı" / "IX veya üstü" olmalı. → Task 5 testleri.
2. **Mahalle polygonu bulunamayan nokta.** Deniz, mahalle eşleşmesi olmayan alan ya da veri yüklenemedi durumunda kart çökmemeli, "Mahalle senaryo verisi bulunamadı" demeli. → Task 5 (`findFeatureAt` null testleri) ve Task 7 Step 1 (denizde nokta).
3. **Mahalle adlarının eşleşmemesi.** İBB'deki "EYÜP" OSM'de "Eyüpsultan". Türkçe büyük/küçük harf (İ/ı) ve "Mahallesi" eki de fark yaratıyor. Eşleşme oranı < %95 ise iş tamamlanmış sayılmaz. → Task 4 testleri ve Step 4.
4. **Veri dosyası 404 ya da bozuk JSON.** Harita yine açılmalı, ilgili kart satırı "veri yüklenemedi" demeli. → Task 7 Step 1.
5. **Dar ekran (375 px).** Lejant, kart ve kontroller üst üste binmemeli. → Task 7 Step 1.

---

## Dosya yapısı

| Dosya | Sorumluluk |
|---|---|
| `scripts/zonation/register.py` (yeni) | Hücre kümesini yükleme, şekli kümeye kaydetme, hücre renklerini okuma, GeoJSON yazma (ortak) |
| `scripts/zonation/tests/test_register.py` (yeni) | Ortak fonksiyonların sentetik testleri |
| `scripts/zonation/pga_anadolu.py`, `pga_avrupa.py`, `liq_anadolu.py`, `liq_avrupa.py` (yeni) | Şekle özgü lejant ve kaynak yolu; `register.py`'yi çağırır |
| `scripts/mahalle/build_mahalle.py` + `tests/test_names.py` (yeni) | OSM sınırları + İBB CSV birleştirme |
| `public/data/pga-<yaka>.geojson`, `sivilasma-<yaka>.geojson`, `mahalle-senaryo.geojson` | Uygulama verisi |
| `src/components/hazard.js` (yeni, `zonation.js` yerine) | Sabitler ve saf fonksiyonlar |
| `src/components/hazard.test.js` (yeni) | Vitest |
| `src/components/LocationCard.jsx/.css` (yeni, `ZoneInfo.*` yerine) | Konum kartı |
| `src/components/Legend.jsx/.css`, `Map.jsx`, `NavbarItems/AboutMap.jsx` | Güncelleme |
| `scripts/zonation/SOURCES.md` (yeni) | Kaynak şekiller, sayfalar, sınıf tanımları |

---

### Task 0: Kaynak doğrulaması (ana ajan, kod yok)

**Files:** Create `scripts/zonation/SOURCES.md`

- [ ] **Sıvılaşma sınıf eşikleri.** İki raporda AL/BL/CL eşiklerini bul (Iwasaki PL ya da oturma ölçütü) ve sayfa numarasıyla yaz. Anadolu: Cilt 2 bölüm 13.4. Avrupa: 2007 raporu bölüm 8.2 ve ana rapor. **Eşikler farklıysa dur ve kullanıcıya sor.**
- [ ] **PGA dönüş periyodu.** Anadolu Şekil 13.5.23'ün 50 yılda %10 (475 yıl) girdisine dayandığını Cilt 2 metninden doğrula. Avrupa için s.29 akış şemasında "PGA at Engineering Bedrock 10%PE in 50 years" yazıyor.
- [ ] **En iyi sıvılaşma şekli.** Her yaka için en temiz sıvılaşma şeklini bul (tam ciltler mi özet mi) ve görüntüsünü `kaynaklar/<yaka>/` altına çıkar.
- [ ] **İBB bina sayısı verisi.** "Mahalle Bazlı Bina Analiz Verisi" setinin alanlarını CKAN API ile kontrol et. Mahalle başına toplam bina sayısı var mı, yaz.

### Task 1: Ortak kayıt kütüphanesi

**Files:** Create `scripts/zonation/register.py`, `scripts/zonation/tests/test_register.py`

**Interfaces:**
- **Produces:**
  - `load_cells(side: str) -> list[Cell]`. `Cell` bir namedtuple: `x_src, y_src` (hücre merkezi, EPSG:2320).
  - `fit_registration(mask: np.ndarray[bool], cells, init: Affine) -> (Affine, score: float)`. `Affine` = `(sx, ox, sy, oy)`; `px = sx*x_src+ox`, `py = sy*y_src+oy`. Skor, hücre merkezlerinin renkli piksele düşme oranı.
  - `sample_cells(rgb, cells, affine, legend: dict[str, tuple[int,int,int]], tol: int=60, r: int=2) -> dict[(x,y), (cls|None, conf)]`. `conf` ∈ high/low/none.
  - `write_geojson(path, side, cells_cls: dict, props_for: Callable[[str], dict], metadata: dict)`. Aynı sınıftaki hücreleri unary_union ile birleştirir, EPSG:2320→4326 dönüştürür, 6 ondalık yazar.
  - `write_qa(path, rgb, cells_cls, affine, legend)`.

- [ ] **Step 1: Testleri yaz** (`pytest`, sentetik görüntü):
  - `test_fit_registration_recovers_known_affine`: 20×20 hücrelik sentetik maske, bilinen `(sx=0.032, ox=-12000, sy=-0.032, oy=145000)` ile çizilir. Sonuç her parametrede %0,5 içinde, `score > 0.95`.
  - `test_sample_cells_majority_vote`: 2 sınıflı sentetik ızgara + 1 piksellik siyah çizgi. Tüm hücreler doğru sınıf.
  - `test_write_geojson_merges_and_rounds`: 4 komşu aynı sınıflı hücre → 1 Polygon; koordinatlarda en fazla 6 ondalık.
- [ ] **Step 2:** `.venv-zonation` ortamını kur (`pillow numpy pyproj shapely pymupdf pytest`) ve `scripts/zonation/README.md` dosyasındaki kurulum satırına `pymupdf pytest` ekle. Ardından `.venv-zonation/bin/pytest scripts/zonation/tests -q` → FAIL (modül yok).
- [ ] **Step 3: `register.py`'yi yaz.**
  - `fit_registration`, `init` etrafında kaba ızgara arar (ölçek ±%5, kayma ±20 px), ardından `scipy` olmadan nelder-mead benzeri yerel iyileştirme yapar.
  - `load_cells` `out/<side>-cells.csv` dosyasını okur. Dosya yoksa ilgili `anadolu.py`/`avrupa.py` betiğini çalıştırmayı söyleyen bir hata verir.
- [ ] **Step 4:** Testler PASS.
- [ ] **Step 5:** Commit `feat(zonation): ortak şekil kayıt kütüphanesi`.

### Task 2: PGA çıkarımı (Anadolu ve Avrupa, iki alt ajan paralel)

**Files:**
- Create `scripts/zonation/pga_anadolu.py`, `scripts/zonation/pga_avrupa.py`
- Create `public/data/pga-anadolu.geojson`, `public/data/pga-avrupa.geojson`
- QA çıktısı: `scripts/zonation/out/pga-<yaka>-qa.png`

**Interfaces:** Task 1'in tamamını kullanır. GeoJSON şeması Global Constraints'teki PGA özellikleri.

- [ ] **Step 1: Lejant renklerini oku.** Şekildeki lejant kutularından örnekle, aralıklar Global Constraints'teki gibi.
- [ ] **Step 2: Kaydı yap.** `fit_registration` ile kaydet.
  - Anadolu başlangıç değeri: eksen etiketlerinden (`kaynaklar/anadolu/Anadolu_PGA_Sekil_13.5.23_s151_orijinal.jpeg`, 1122×794).
  - Avrupa başlangıç değeri: 2007 Ags şeklindeki çapraz kontrol hizalamasına göre ölçeklenmiş değer (`kaynaklar/avrupa/Avrupa_PGA_Sekil_8.3.2.1.7_s226_orijinal.jpeg`, 1087×609).
  - Kabul: `score ≥ 0.97`.
- [ ] **Step 3: Örnekle ve yaz.**
  - Kabul: kümedeki hücrelerin en az %98'i sınıflı.
  - Okunamayanlar, en az 5 sınıflı komşu varsa komşu çoğunluğuyla doldurulur ve `low` işaretlenir.
- [ ] **Step 4 (sadece Avrupa): Çapraz kontrol.** `kaynaklar/avrupa/Avrupa_2007_s36_orijinal.jpeg` (2007 PGA şekli) ile hücre hücre karşılaştır. Kabul: uyuşma ≥ %97, uyuşmazlıklar `out/pga-avrupa-crosscheck.csv` dosyasında.
- [ ] **Step 5: Kontrol.** `python -I scripts/zonation/pga_<yaka>.py` temiz durumdan iki kez çalışır, aynı çıktıyı verir. Sınıf dağılımını ve QA görüntüsünü rapor et.
- [ ] **Step 6:** Commit `feat(data): <yaka> PGA katmanı`.

### Task 3: Sıvılaşma çıkarımı (Anadolu ve Avrupa, aynı iki alt ajan, Task 2'den sonra)

**Files:**
- Create `scripts/zonation/liq_anadolu.py`, `liq_avrupa.py`
- Create `public/data/sivilasma-<yaka>.geojson`

**Interfaces:** Task 1 ve Task 0'da seçilen şekil. Özellikler: `liq`, `side`.

- [ ] **Step 1: Lejantı oku.** AL kırmızı, BL sarı, CL yeşil (Anadolu) ya da mavi (Avrupa). Renkleri şekilden örnekle. Tepe gölgelendirmesinin grileri, dereler (camgöbeği) ve yollar "sınıf yok" sayılır.
- [ ] **Step 2: Kaydet ve örnekle.** Kabul: `score ≥ 0.95` (renkli kareler seyrek olduğundan maske olarak çalışma alanı sınırı ya da PGA çıktısıyla hizalanmış çerçeve kullanılabilir; seçimi rapora yaz).
- [ ] **Step 3: Rapordaki sayıyla karşılaştır.** Raporda hücre sayısı ya da alan yüzdesi verilmişse karşılaştır, yoksa "raporda sayı yok" yaz.
- [ ] **Step 4:** İki kez çalıştırma kontrolü ve QA görüntüsü.
- [ ] **Step 5:** Commit `feat(data): <yaka> sıvılaşma katmanı`.

### Task 4: Mahalle senaryo verisi (bir alt ajan, Task 1–3 ile paralel)

**Files:** Create `scripts/mahalle/build_mahalle.py`, `scripts/mahalle/tests/test_names.py`, `public/data/mahalle-senaryo.geojson`

**Interfaces:**
- **Produces:** `mahalle-senaryo.geojson` özellikleri:
  - Kimlik: `ilce`, `mahalle`, `uavt`.
  - Senaryo alanları: `cok_agir`, `agir`, `orta`, `hafif`, `can_kaybi`, `agir_yarali`, `hastanede_tedavi`, `hafif_yarali`, `gecici_barinma`.
  - Opsiyonel `bina_sayisi`, sadece Task 0 bu alanı doğrularsa.
- **Fonksiyon:** `normalize_name(s: str) -> str`. Türkçe büyük/küçük harf dönüşümü, "MAHALLESİ"/"MAH." eki atılır, boşluklar sadeleşir.

- [ ] **Step 1: Testleri yaz.**
  - `normalize_name("HEYBELİADA MAHALLESİ") == normalize_name("Heybeliada")`
  - `normalize_name("EYÜP") == normalize_name("Eyüpsultan")` (ilçe eş anlamlı tablosu ile)
  - `normalize_name("İÇERENKÖY") == "icerenkoy"`
- [ ] **Step 2:** FAIL.
- [ ] **Step 3: Betiği yaz.**
  - İBB CSV: cp1254, `;` ayraçlı, `data.ibb.gov.tr` CKAN kaynağından indirilir.
  - OSM: Overpass, İstanbul (`admin_level=4` alan) içindeki `admin_level=8` sınırları. Genel bir User-Agent kullanılır, kişisel bilgi gönderilmez.
  - Birleştirme: önce (ilçe, mahalle), sonra yedek olarak sadece mahalle + ilçe içi geometrik kontrol.
  - Geometri `simplify(0.00005)` ile sadeleştirilir.
- [ ] **Step 4: Kontrol.**
  - Testler PASS.
  - Eşleşme ≥ %95 (959'dan en az 912). Eşleşmeyenler `scripts/mahalle/out/unmatched.csv` dosyasında.
  - Dosya boyutu ≤ 3 MB.
- [ ] **Step 5:** Commit `feat(data): mahalle bazlı deprem senaryosu`.

### Task 5: `hazard.js` saf fonksiyonları ve Vitest (ana ajan, paralel)

**Files:**
- Create `src/components/hazard.js`, `src/components/hazard.test.js`
- Delete `src/components/zonation.js`
- Modify `package.json` (devDependency `vitest`, script `"test": "vitest run"`)

**Interfaces:**
- **Produces:**
  - `PGA_RAMP`: `[g, renk][]`.
  - `pgaFillLayer`, `liqFillLayer`, `liqLineLayer`: Mapbox katman tanımları. Kimlikler `pga-fill`, `liq-fill`, `liq-line`.
  - `LIQ_CLASSES`: `{AL:{label:"Yüksek",color}, BL:{label:"Orta",color}, CL:{label:"Düşük",color}}`.
  - `formatPga({pga_min, pga_max}) -> string`. Örnekler: `"0,50–0,65 g"`, `"en fazla 0,3 g"`, `"en az 0,9 g"`.
  - `pgaToIntensity({pga_min, pga_max}) -> {mmi: string, label: string, qualifier: "" | "veya altı" | "veya üstü"}`.
  - `findFeatureAt(collections: FeatureCollection[], [lng, lat]) -> properties | null`. Delikli poligonlar desteklenir. Mevcut `findZone`'dan taşınır.
  - `DATA_FILES`: `{pga:{anadolu,avrupa}, liq:{anadolu,avrupa}, mahalle}`. Dosya adları.

- [ ] **Step 1: Testleri yaz.**
  - `formatPga({pga_min:0.5,pga_max:0.65})` → `"0,50–0,65 g"`; `{null,0.3}` → `"en fazla 0,3 g"`; `{0.9,null}` → `"en az 0,9 g"`.
  - `pgaToIntensity({0.5,0.65})` → `{mmi:"VIII",label:"Şiddetli",qualifier:""}` (orta nokta 0,575).
  - `pgaToIntensity({0.20,0.35})` → `"VII"` (orta nokta 0,275).
  - `pgaToIntensity({null,0.3})` → `{mmi:"VII", qualifier:"veya altı"}`.
  - `pgaToIntensity({0.9,null})` → `{mmi:"IX", qualifier:"veya üstü"}`.
  - `findFeatureAt`: içte, deliğin içinde (null) ve dışarıda (null) durumları. MultiPolygon. Boş ve `undefined` koleksiyon çökmemeli.
- [ ] **Step 2:** `npm test` → FAIL.
- [ ] **Step 3: Uygula.** PGA rengi `["interpolate",["linear"],["get","pga_rep"], ...PGA_RAMP]` ifadesiyle verilir.
- [ ] **Step 4:** `npm test` PASS ve `npm audit` 0 açık.
- [ ] **Step 5:** Commit `feat(app): tehlike sabitleri ve yardımcılar + vitest`.

### Task 6: Harita ve konum kartı (ana ajan, Task 2–5 bitince)

**Files:**
- Create `src/components/LocationCard.jsx`, `LocationCard.css`
- Delete `ZoneInfo.jsx`, `ZoneInfo.css`, `public/data/yer-sarsintisi-*.geojson`
- Modify `Map.jsx`, `Legend.jsx`, `Legend.css`, `NavbarItems/AboutMap.jsx`, `README.md` (sadece veri ve kaynak bölümü; README'deki harici düzenlemeler korunur)

**Interfaces:**
- **Consumes:** Task 5'in tamamı. Task 2–4 GeoJSON şemaları.
- **Produces:** `LocationCard({ place, pga, liq, mahalle, status })`. `status`: her veri kümesi için `"ok" | "loading" | "error"`.

- [ ] **Step 1: Veri ve katmanlar.**
  - `Map.jsx` `DATA_FILES` içindeki dosyaları yükler.
  - PGA kaynağı → `pga-fill`.
  - Sıvılaşma kaynağı → `liq-fill` + `liq-line`. Görünürlüğü lejanttaki bir onay kutusuyla açılıp kapanır, varsayılan açık.
  - Mahalle verisi haritaya çizilmez, sadece `findFeatureAt` için yüklenir.
  - Tıklama, arama sonucu ve konum kontrolü aynı `openCardAt([lng,lat], place?)` fonksiyonunu çağırır.
- [ ] **Step 2: Kart.** Sırasıyla:
  1. Yer adı.
  2. "Zemin sarsıntısı": `formatPga` + "yaklaşık hissedilme: {label} (MMI {mmi} {qualifier})". Veri yoksa "Bu bölge için zemin verisi yok".
  3. "Sıvılaşma": sınıf etiketi ya da "Belirlenmiş sıvılaşma tehlikesi yok". Kapsam dışında "veri yok".
  4. "Mahalle (7,5 Mw gece senaryosu)": ağır+çok ağır hasarlı bina, can kaybı, geçici barınma. `bina_sayisi` varsa oran da gösterilir.
  5. "Ne yapmalıyım?": toplanma alanı (mevcut e-Devlet bağlantısı) ve riskli yapı tespiti (bağlantı Task 0'da doğrulanırsa; doğrulanmazsa düz metin).
  6. Kaynak satırı (Global Constraints'teki metin).
- [ ] **Step 3: Lejant.**
  - PGA renk gradyanı (0,2 / 0,4 / 0,6 / 0,8 / ≥1,0 g etiketli).
  - Sıvılaşma sınıfları ve aç/kapa kutusu.
  - Not: "Renksiz alanlarda zemin verisi yok".
- [ ] **Step 4: Metinler.** "Harita Hakkında" metni ve README veri bölümü yeni katmanlara göre güncellenir. Kaynaklar: İBB raporları, İBB Açık Veri, OSM (ODbL), Wald ve ark. 1999.
- [ ] **Step 5: Kontrol.** `npm run lint && npm test && npm run build` hatasız geçmeli.
- [ ] **Step 6:** Commit `feat(app): PGA + sıvılaşma katmanları ve konum kartı`.

### Task 7: Uçtan uca doğrulama (ana ajan + bağımsız gözden geçiren alt ajan)

- [ ] **Step 1: Tarayıcı senaryoları** (`npm run dev`):
  - Kadıköy kıyısı: PGA + sıvılaşma + mahalle dolu.
  - Fatih: Avrupa verisi.
  - Şişli: zemin "veri yok", mahalle dolu.
  - Denizde bir nokta: kart çökmez.
  - Sıvılaşma aç/kapa çalışır.
  - Arama sonucu kartı açar.
  - `public/data/pga-avrupa.geojson` geçici olarak yeniden adlandırılınca harita açılır, kartta "veri yüklenemedi" görünür.
  - 375 px genişlikte lejant, kart ve kontroller çakışmaz.
- [ ] **Step 2: Bağımsız gözden geçirme.** Bir alt ajan dalın tamamını gözden geçirir: veri şemaları, Review Focus maddeleri, metinler.
- [ ] **Step 3: Kullanıcıya sun.** Push ve yayın, kullanıcının açık onayıyla yapılır.

## Yürütme ve paralellik

| Aşama | Paralel işler |
|---|---|
| A | Task 0 (ana ajan) · Task 1 (alt ajan) · Task 4 (alt ajan) · Task 5 (ana ajan) |
| B | Task 2+3 Anadolu (alt ajan) · Task 2+3 Avrupa (alt ajan) |
| C | Task 6 (ana ajan) → Task 7 |

Alt ajanlar: Sonnet, orta efor (kullanıcı talebi). Ana ajan her alt ajan çıktısını QA görüntüsü ve sayılarla doğrular.
