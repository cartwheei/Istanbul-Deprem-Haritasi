import { formatMag, formatWhen, isSameDay, placeTr, QUAKE_WINDOW_DAYS } from "./quakes";
import { ResetIcon } from "./icons";
import "./QuakeStrip.css";

function QuakeStrip({ quakes, selectedId, onSelect, onRetry }) {
  const { state, features } = quakes;
  return (
    <section className="strip" aria-label="Son depremler (USGS)">
      {state === "loading" && <p className="strip-empty">Son depremler yükleniyor…</p>}
      {state === "error" && (
        <button type="button" className="chip chip-retry" onClick={onRetry}>
          <ResetIcon />
          <span>Son depremler yüklenemedi</span>
          <time>Tekrar deneyin</time>
        </button>
      )}
      {state === "ok" && features.length === 0 && (
        <p className="strip-empty">Son {QUAKE_WINDOW_DAYS} günde Marmara bölgesinde USGS kaydı bulunmuyor.</p>
      )}
      {state === "ok" &&
        features.slice(0, 8).map((f) => (
          <button
            key={f.id}
            type="button"
            className={`chip${isSameDay(f.properties.time) ? " is-today" : ""}`}
            aria-pressed={selectedId === f.id}
            onClick={() => onSelect(f.id)}
          >
            <b>{formatMag(f.properties.mag)}</b>
            <span>{placeTr(f.properties.place)}</span>
            <time dateTime={new Date(f.properties.time).toISOString()}>{formatWhen(f.properties.time)}</time>
          </button>
        ))}
    </section>
  );
}

export default QuakeStrip;
