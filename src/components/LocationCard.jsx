import { LIQ_CLASSES, formatPga, pgaToIntensity } from "./hazard";
import { LINKS, SOURCE_LINE, scenarioSummary } from "./locationData";
import "./LocationCard.css";

const NO_GROUND_DATA = "Bu bölge için zemin verisi yok";

function Row({ label, children }) {
  return (
    <div className="location-card-row">
      <div className="location-card-label">{label}</div>
      <div>{children}</div>
    </div>
  );
}

function stateText(state) {
  return state === "loading" ? "Yükleniyor…" : "Veri yüklenemedi";
}

function GroundShaking({ pga, status }) {
  if (pga) {
    const { label, mmi, qualifier } = pgaToIntensity(pga);
    return (
      <>
        <strong>{formatPga(pga)}</strong>
        <div className="location-card-sub">
          yaklaşık hissedilme: {label} (MMI {mmi}
          {qualifier ? ` ${qualifier}` : ""}) · Wald ve ark. 1999 dönüşümüyle tahmini
        </div>
      </>
    );
  }
  return status.pga === "ok" ? NO_GROUND_DATA : stateText(status.pga);
}

function Liquefaction({ pga, liq, status }) {
  if (liq) {
    const cls = LIQ_CLASSES[liq.liq];
    return (
      <>
        <span className="location-card-swatch" style={{ backgroundColor: cls?.color }} />
        <strong>{cls ? `${cls.label} (${liq.liq})` : liq.liq}</strong>
      </>
    );
  }
  if (status.liq !== "ok") return stateText(status.liq);
  return pga ? "Belirlenmiş sıvılaşma tehlikesi yok" : NO_GROUND_DATA;
}

function Scenario({ mahalle, status }) {
  if (!mahalle) {
    return status.mahalle === "ok" ? "Bu nokta için mahalle verisi yok" : stateText(status.mahalle);
  }
  const s = scenarioSummary(mahalle);
  return (
    <>
      <div className="location-card-sub">{s.title}</div>
      <div>Ağır/çok ağır hasarlı bina: <strong>{s.buildings}</strong></div>
      <div>Can kaybı: <strong>{s.casualties}</strong></div>
      <div>Geçici barınma: <strong>{s.shelter}</strong></div>
    </>
  );
}

const LocationCard = ({ place, pga, liq, mahalle, status }) => (
  <div className="location-card">
    {place && <div className="location-card-place">{place}</div>}
    <Row label="Zemin sarsıntısı">
      <GroundShaking pga={pga} status={status} />
    </Row>
    <Row label="Sıvılaşma">
      <Liquefaction pga={pga} liq={liq} status={status} />
    </Row>
    <Row label="Mahalle (7,5 Mw gece senaryosu)">
      <Scenario mahalle={mahalle} status={status} />
    </Row>
    <Row label="Ne yapmalıyım?">
      <ul className="location-card-links">
        <li>
          <a href={LINKS.assembly} target="_blank" rel="noreferrer">
            Toplanma alanımı sorgula
          </a>
        </li>
        <li>
          <a href={LINKS.riskyBuilding} target="_blank" rel="noreferrer">
            Riskli yapı tespiti başvurusu
          </a>
        </li>
      </ul>
    </Row>
    <div className="location-card-source">{SOURCE_LINE}</div>
  </div>
);

export default LocationCard;
