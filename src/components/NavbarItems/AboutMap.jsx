import { Accordion } from "react-bootstrap";
import * as BsIcons from "react-icons/bs";
import "./AboutMap.css";

function AboutMap() {
  return (
    <Accordion.Item eventKey="1">
      <Accordion.Header>
        <div className="accordion-header-desc">
          <BsIcons.BsFillMapFill />
          Harita Hakkında
        </div>
      </Accordion.Header>
      <Accordion.Body>
        <div>
          <p className="ibb-map-description">
            <strong>Yer sarsıntısı (PGA):</strong> İBB Deprem ve Zemin İnceleme
            Müdürlüğü'nün Anadolu Yakası (2009) ve Avrupa Yakası Güneyi (2007)
            Mikrobölgeleme raporlarındaki en büyük yer ivmesi (PGA)
            haritalarından sayısallaştırılmıştır. 475 yıllık dönüş periyodu
            (50 yılda %10 aşılma olasılığı) Avrupa raporunda açıkça belirtilir;
            Anadolu için aynı yöntem ve danışman (OYO) nedeniyle aynı esas
            varsayılmıştır.
            Değerler g cinsindendir; kartta gösterilen "yaklaşık hissedilme"
            (MMI) PGA'dan Wald ve ark. (1999) dönüşümüyle hesaplanan tahmini
            bir değerdir.
          </p>
          <p className="ibb-map-description">
            <strong>Sıvılaşma:</strong> Aynı raporlardaki sıvılaşma tehlikesi
            haritaları, Yüksek (AL), Orta (BL) ve Düşük (CL) sınıflarıyla
            gösterilir; lejanttan açıp kapatabilirsiniz. Her iki katman da
            250 m x 250 m'lik karelerden oluşur. Anadolu sıvılaşma
            şekli raporun Tablo 13.4.5'indeki sayıdan daha az kare gösterir
            (şekilde yaklaşık 215 AL / 345 BL / 140 CL, tabloda 358 / 374 /
            183); Avrupa'da da hafif eksik olabilir. Bu yüzden renksiz
            sıvılaşma alanları "haritada işaretli değil" demektir, "güvenli"
            demek değildir.
          </p>
          <p className="ibb-map-description">
            <strong>Kapsam:</strong> Avrupa Yakası'nın kuzeyi ve çalışmaların
            dışında kalan diğer alanlar için zemin verisi yoktur; bu alanlar
            haritada renksiz görünür. Veri 2007 ve 2009 tarihlidir. Harita
            zemini gösterir, binanızı değil; parsel bazlı zemin etüdünün yerini
            tutmaz.
          </p>
          <p className="ibb-map-description">
            <strong>Mahalle senaryosu:</strong> Karttaki ağır/çok ağır hasarlı
            bina, can kaybı ve geçici barınma sayıları İBB'nin 7,5 Mw gece
            senaryosu analiz sonuçlarındandır (bina sayıları 2017 verisidir).
            Bu, olası senaryolardan yalnızca biridir; bir tahmin ya da kehanet
            değildir.
          </p>
          <p className="ibb-map-description">
            <strong>Kaynaklar:</strong> İBB mikrobölgeleme raporları; İBB Açık
            Veri Portalı (İBB Açık Veri Lisansı); mahalle sınırları için
            OpenStreetMap (ODbL); Wald ve ark. 1999 (PGA–MMI dönüşümü).
          </p>
        </div>
      </Accordion.Body>
    </Accordion.Item>
  );
}

export default AboutMap;
