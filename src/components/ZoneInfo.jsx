import { ZONES, ZONATION_SOURCES } from "./zonation";
import "./ZoneInfo.css";

const ZoneInfo = ({ zone, side, place }) => {
  const info = ZONES[zone];
  return (
    <div className="zone-info">
      {place && <div className="zone-info-place">{place}</div>}
      {info ? (
        <>
          <div className="zone-info-zone">
            <span className="zone-info-swatch" style={{ backgroundColor: info.color }} />
            <span>
              <strong>{zone}</strong>: {info.label}
            </span>
          </div>
          <div className="zone-info-source">{ZONATION_SOURCES[side]?.title}</div>
        </>
      ) : (
        <div className="zone-info-zone">Bu nokta için bölgeleme verisi yok.</div>
      )}
      <div className="zone-info-note">
        250 m&apos;lik kare çözünürlüğündedir; parsel bazlı zemin etüdünün yerini tutmaz.
      </div>
    </div>
  );
};

export default ZoneInfo;
