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

        <h3>Ne gösteriyor?</h3>
        <p>
          Büyük bir depremde zeminin ne kadar sert sallanacağını: en büyük yer ivmesi (PGA, g cinsinden), 475
          yıllık dönüş periyodu (50 yılda %10 aşılma olasılığı). Harita zemini gösterir, binanızı değil; parsel
          bazlı zemin etüdünün yerini tutmaz.
        </p>

        <h3>Kaynak</h3>
        <p>
          İBB Deprem ve Zemin İnceleme Müdürlüğü'nün Anadolu Yakası (2009) ve Avrupa Yakası Güneyi (2007)
          Mikrobölgeleme raporlarındaki PGA haritalarından sayısallaştırılmıştır. Avrupa raporu 475 yıllık esası
          açıkça belirtir; Anadolu için aynı yöntem ve danışman (OYO) nedeniyle aynı esas varsayılmıştır. Değerler
          250 m × 250 m'lik karelerle verilir. Karttaki "hissedilme" (MMI), PGA'dan Wald ve ark. (1999)
          dönüşümüyle hesaplanan tahmini bir değerdir.
        </p>

        <h3>Sıvılaşma</h3>
        <p>
          Aynı raporlardaki sıvılaşma tehlikesi haritaları; Yüksek (AL), Orta (BL), Düşük (CL). Haritada nokta
          dokusuyla gösterilir, nokta sıklaştıkça tehlike artar. Rapor şekilleri tablodakinden daha az kare
          gösterir, bu yüzden işaretsiz alan "güvenli" demek değildir.
        </p>

        <h3>Kapsam</h3>
        <p>
          Avrupa Yakası'nın kuzeyi ve çalışma dışında kalan alanlar için zemin verisi yoktur; bu alanlar haritada
          renksiz kalır. Renksiz alan düşük tehlike ya da güvenli demek değildir. Veri 2007 ve 2009 tarihlidir.
        </p>

        <h3>Son depremler</h3>
        <p>
          USGS deprem kataloğundan, Marmara bölgesindeki son 30 günün kayıtları. USGS küçük depremlerin çoğunu
          yayımlamaz; tam liste için AFAD ve Kandilli'ye bakın.
        </p>

        <ul className="about-links">
          <li><Ext href={LINKS.ibb}>İBB Deprem ve Zemin İnceleme Müdürlüğü</Ext></li>
          <li><Ext href={LINKS.assembly}>Toplanma alanı sorgulama (e-Devlet, AFAD)</Ext></li>
          <li><Ext href="https://deprem.afad.gov.tr/last-earthquakes">AFAD son depremler</Ext></li>
          <li><Ext href="http://www.koeri.boun.edu.tr/scripts/lst0.asp">Kandilli son depremler</Ext></li>
        </ul>

        <p className="about-credit">
          Mahalle sınırları © OpenStreetMap katkıcıları (ODbL) · Harita © Mapbox © OpenStreetMap · Geliştiren Alper
          Emek ·{" "}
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
