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
            Yer sarsıntısı tehlike haritası, İstanbul Büyükşehir Belediyesi
            Deprem ve Zemin İnceleme Müdürlüğü'nün Anadolu Yakası (2009) ve
            Avrupa Yakası Güneyi (2007) Mikrobölgeleme Projeleri'ndeki
            "Yer Sarsıntı Tehlikesine göre Bölgeleme" haritalarından
            sayısallaştırılmıştır.
          </p>
          <p className="ibb-map-description">
            Her 250 m x 250 m'lik kareye, ortalama spektral ivme ve kısa
            periyot spektral ivme bölgelemelerinin birleşimiyle Ags (çok
            yüksek) ile Dgs (düşük) arasında bir tehlike sınıfı atanmıştır.
            Harita zeminin sarsıntıyı büyütme eğilimini gösterir; bina
            dayanıklılığını içermez ve parsel bazlı zemin etüdünün yerini
            tutmaz. Avrupa Yakası'nın kuzeyi bu çalışmaların kapsamı
            dışındadır.
          </p>
        </div>
      </Accordion.Body>
    </Accordion.Item>
  );
}

export default AboutMap;
