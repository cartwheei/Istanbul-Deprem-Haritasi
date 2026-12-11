import { useEffect, useRef } from "react";
import { LINKS } from "./locationData";
import { CloseIcon, ExternalIcon } from "./icons";
import "./AboutDialog.css";

const Ext = ({ href, children }) => (
  <a href={href} target="_blank" rel="noreferrer">
    {children} <ExternalIcon />
  </a>
);

function AboutDialog({ open, onClose }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="about"
      aria-labelledby="about-title"
      onClose={onClose}
      onClick={(e) => e.target === ref.current && onClose()}
    >
      <div className="about-inner">
        <header>
          <h2 id="about-title">Harita hakkında</h2>
          <button type="button" className="about-close" onClick={onClose} aria-label="Kapat">
            <CloseIcon />
          </button>
        </header>

        <h3>Harita neyi gösterir?</h3>
        <p>
          Bu harita, büyük bir depremde zeminin ne kadar sarsılacağını İBB mikrobölgeleme verisine dayanarak
          gösterir. Ölçü, en büyük yer ivmesidir (PGA, g
          cinsinden) ve 475 yıllık dönüş periyoduna, yani 50 yıl içinde aşılma olasılığı %10 olan sarsıntıya
          karşılık gelir. Harita yalnızca zemini gösterir. Binaların dayanıklılığı hakkında bilgi vermez ve parsel
          bazlı zemin etüdünün yerini tutmaz.
        </p>

        <h3>Kaynak</h3>
        <p>
          Veriler, İBB Deprem ve Zemin İnceleme Müdürlüğü'nün Anadolu Yakası (2009) ve Avrupa Yakası Güneyi (2007)
          Mikrobölgeleme raporlarındaki PGA haritalarından sayısallaştırılmıştır. 475 yıllık esas Avrupa raporunda
          açıkça belirtilir. Anadolu raporunda aynı yöntem ve danışman (OYO) kullanıldığı için aynı esas kabul
          edilmiştir. Değerler 250 m × 250 m'lik kareler hâlinde verilir. Sonuç kartındaki hissedilme düzeyi (MMI),
          PGA değerinden Wald ve diğerleri (1999) dönüşümüyle hesaplanan bir tahmindir.
        </p>

        <h3>Veri nasıl hazırlandı?</h3>
        <p>
          İBB raporlarındaki yer ivmesi ve sıvılaşma haritaları yalnızca görüntü olarak yayımlanmıştır. Bu
          haritalar sayısallaştırıldı: her 250 m'lik karenin rengi okunarak sınıfı belirlendi, kareler raporun
          koordinat sistemine göre haritadaki gerçek konumlarına yerleştirildi ve aynı sınıftaki komşu kareler
          birleştirildi. Sonuç, sayısallaştırma kaynaklı küçük hatalar içerebilir. Resmî değerler için özgün
          raporlara başvurulmalıdır. Mahalle sınırları OpenStreetMap'ten alınarak İBB'nin mahalle listesiyle
          eşleştirildi.
        </p>

        <h3>Sıvılaşma</h3>
        <p>
          Aynı raporlardaki sıvılaşma tehlikesi haritalarına dayanır ve üç sınıfla gösterilir: Yüksek (AL), Orta
          (BL) ve Düşük (CL). Renk koyulaştıkça tehlike artar. Rapor şekilleri, rapor tablolarındakinden daha az
          kare içerir. Bu nedenle işaretlenmemiş bir alan güvenli olarak değerlendirilmemelidir.
        </p>

        <h3>Kapsam</h3>
        <p>
          Avrupa Yakası'nın kuzeyi ve çalışma alanları dışında kalan bölgeler için zemin verisi bulunmamaktadır.
          Bu bölgeler haritada renksiz görünür. Renksiz alan, düşük tehlike veya güvenli bölge anlamına gelmez.
          Veriler 2007 ve 2009 yıllarına aittir.
        </p>

        <h3>Son depremler</h3>
        <p>
          İstanbul ve çevresindeki son 30 günün kayıtları USGS deprem kataloğundan alınır. USGS küçük depremlerin
          çoğunu yayımlamaz. Tam liste için AFAD ve Kandilli Rasathanesi kaynaklarına başvurabilirsiniz.
        </p>

        <ul className="about-links">
          <li><Ext href={LINKS.ibb}>İBB Deprem ve Zemin İnceleme Müdürlüğü</Ext></li>
          <li><Ext href={LINKS.assembly}>Toplanma alanı sorgulama (e-Devlet, AFAD)</Ext></li>
          <li><Ext href="https://deprem.afad.gov.tr/last-earthquakes">AFAD son depremler listesi</Ext></li>
          <li><Ext href="http://www.koeri.boun.edu.tr/scripts/lst0.asp">Kandilli Rasathanesi son depremler listesi</Ext></li>
        </ul>

        <p className="about-credit">
          Mahalle sınırları © OpenStreetMap katkıcıları (ODbL) · Altlık harita © Mapbox © OpenStreetMap ·
          Geliştiren: Alper Emek ·{" "}
          <a href="https://github.com/cartwheei/Istanbul-Deprem-Haritasi" target="_blank" rel="noreferrer">GitHub</a>{" "}
          ·{" "}
          <a href="https://www.linkedin.com/in/alper-emek-362520159/" target="_blank" rel="noreferrer">LinkedIn</a>{" "}
          · <a href="https://alperemek.netlify.app/" target="_blank" rel="noreferrer">Web</a>
        </p>
      </div>
    </dialog>
  );
}

export default AboutDialog;
