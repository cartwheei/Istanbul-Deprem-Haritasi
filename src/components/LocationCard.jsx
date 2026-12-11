import { LIQ_CLASSES, formatPga, pgaToIntensity } from "./hazard";
import { LINKS, STUDIES, titleCaseTr } from "./locationData";
import { ExternalIcon } from "./icons";
import "./LocationCard.css";

const stateText = (state) =>
  state === "loading" ? "Zemin verisi yükleniyor…" : "Zemin verisi yüklenemedi. Sayfayı yenileyip tekrar deneyin.";

function Scale({ pga }) {
  const lo = pga.pga_min ?? 0.2;
  const hi = pga.pga_max ?? 1.0;
  const left = Math.max(0, ((lo - 0.2) / 0.8) * 100);
  const right = Math.min(100, ((hi - 0.2) / 0.8) * 100);
  return (
    <div className="ramp" aria-hidden="true">
      <span className="ramp-range" style={{ left: `${left}%`, width: `${right - left}%` }} />
    </div>
  );
}

function Liquefaction({ liq, status }) {
  if (liq) {
    const cls = LIQ_CLASSES[liq.liq];
    return (
      <>
        <i className="answer-swatch" style={{ background: cls?.color }} aria-hidden="true" />
        {cls ? `${cls.label} (${liq.liq})` : liq.liq}
      </>
    );
  }
  if (status.liq === "loading") return "yükleniyor…";
  if (status.liq === "error") return "yüklenemedi";
  return "haritada işaretli değil";
}

const Action = () => (
  <a className="answer-action" href={LINKS.assembly} target="_blank" rel="noreferrer">
    Konumuma göre toplanma alanı sorgula <ExternalIcon />
  </a>
);

function GroundAnswer({ pga, liq, status }) {
  const { label, mmi, qualifier } = pgaToIntensity(pga);
  const study = STUDIES[pga.side];
  return (
    <>
      <p className="answer-line">
        <span className="answer-felt">{label} sarsıntı</span>
        <span className="answer-measure">
          {formatPga(pga)} · MMI {mmi}
          {qualifier ? ` ${qualifier}` : ""}
        </span>
      </p>
      <Scale pga={pga} />
      <p className="answer-liq">
        Sıvılaşma: <Liquefaction liq={liq} status={status} />
      </p>
      <Action />
      <p className="answer-source">
        Kaynak: {study ? `${study.title} Raporu (${study.year})` : "İBB mikrobölgeleme raporları"}. Değerler 475
        yıllık dönüş periyoduna ve 250 m çözünürlüğe göredir; binaların dayanıklılığı hakkında bilgi vermez.
      </p>
    </>
  );
}

function NoGroundData() {
  return (
    <>
      <p className="answer-nodata">
        <strong>Bu nokta için zemin sarsıntısı verisi bulunmuyor.</strong> Veri olmaması, sarsıntının düşük olacağı
        anlamına gelmez.
      </p>
      <Action />
    </>
  );
}

const LocationCard = ({ place, pga, liq, mahalle, status }) => {
  const title = mahalle ? `${titleCaseTr(mahalle.mahalle)} Mahallesi` : place || "Seçilen nokta";
  const side = pga ? STUDIES[pga.side]?.side : null;
  const where = mahalle ? [titleCaseTr(mahalle.ilce), side].filter(Boolean).join(" · ") : null;
  return (
    <div className="answer">
      <p className="answer-place">
        <strong>{title}</strong>
        {where && <span> · {where}</span>}
        {!mahalle && status.mahalle === "ok" && <span> · İstanbul mahalle sınırları dışında</span>}
      </p>
      {pga ? (
        <GroundAnswer pga={pga} liq={liq} status={status} />
      ) : status.pga === "ok" ? (
        <NoGroundData />
      ) : (
        <p className="answer-state" role="status">{stateText(status.pga)}</p>
      )}
    </div>
  );
};

export default LocationCard;
