import { useEffect, useRef, useState } from "react";
import MapboxGeocoder from "@mapbox/mapbox-gl-geocoder";
import "@mapbox/mapbox-gl-geocoder/dist/mapbox-gl-geocoder.css";
import LocationCard from "./LocationCard";
import { pgaToIntensity } from "./hazard";
import { titleCaseTr } from "./locationData";
import { ChevronIcon, InfoIcon, LocateIcon } from "./icons";
import "./AnswerPanel.css";

function Search({ token, bbox, onResult }) {
  const ref = useRef(null);
  const onResultRef = useRef(onResult);
  useEffect(() => {
    onResultRef.current = onResult;
  }, [onResult]);

  useEffect(() => {
    const geocoder = new MapboxGeocoder({
      accessToken: token,
      placeholder: "Adres veya mahalle arayın",
      language: "tr",
      countries: "tr",
      bbox,
      marker: false,
      flyTo: false,
    });
    geocoder.on("result", (e) => onResultRef.current?.(e.result));
    const el = ref.current;
    geocoder.addTo(el);
    el.querySelector("input")?.setAttribute("aria-label", "Adres arama");
    return () => {
      geocoder.onRemove?.();
      el.replaceChildren();
    };
  }, [token, bbox]);

  return <div ref={ref} className="search" />;
}

const Intro = () => (
  <p className="answer-intro">
    Büyük bir depremde beklenen yer sarsıntısını görmek için konumunuzu kullanın, adres arayın veya haritada
    bir noktaya tıklayın.
  </p>
);

const LOCATE_NOTE = {
  denied: "Konum izni verilmedi. Tarayıcı ayarlarından izin verebilir veya adres arayabilirsiniz.",
  unavailable: "Konum alınamadı. Adres arayarak devam edebilirsiniz.",
};

function Locate({ state, secondary, onLocate }) {
  const busy = state === "locating";
  return (
    <>
      <button
        type="button"
        className={`locate${secondary ? " is-secondary" : ""}`}
        onClick={onLocate}
        disabled={busy}
        aria-busy={busy}
      >
        <LocateIcon />
        {busy ? "Konum alınıyor…" : "Konumumu kullan"}
      </button>
      {LOCATE_NOTE[state] && (
        <p className="locate-note" role="status">
          {LOCATE_NOTE[state]}
        </p>
      )}
    </>
  );
}

// One line that stands in for the card while the panel is collapsed.
function summary(card) {
  if (!card) return null;
  const place = card.mahalle ? `${titleCaseTr(card.mahalle.mahalle)} Mahallesi` : card.place || "Seçilen nokta";
  const answer = card.pga ? `${pgaToIntensity(card.pga).label} sarsıntı` : "zemin verisi yok";
  return { place, answer };
}

function AnswerPanel({ token, bbox, card, onSearchResult, onAbout, locating, onLocate }) {
  // Collapsing applies to the answer on screen; a new answer opens the panel again.
  const current = card ?? "intro";
  const [collapsedFor, setCollapsedFor] = useState(null);
  const collapsed = collapsedFor === current;
  const short = summary(card);

  return (
    <section className={`panel${collapsed ? " is-collapsed" : ""}`} aria-label="Adres sonucu">
      <header className="panel-head">
        <h1>İstanbul Deprem Haritası</h1>
        <div className="panel-actions">
          <button type="button" className="panel-icon" onClick={onAbout} aria-label="Harita hakkında" title="Harita hakkında">
            <InfoIcon />
          </button>
          <button
            type="button"
            className="panel-icon panel-toggle"
            onClick={() => setCollapsedFor(collapsed ? null : current)}
            aria-expanded={!collapsed}
            aria-controls="panel-body"
            aria-label={collapsed ? "Paneli büyüt" : "Paneli küçült"}
            title={collapsed ? "Paneli büyüt" : "Paneli küçült"}
          >
            <ChevronIcon />
          </button>
        </div>
      </header>
      {collapsed && short && (
        <button type="button" className="panel-summary" onClick={() => setCollapsedFor(null)}>
          <strong>{short.place}</strong> · {short.answer}
        </button>
      )}
      <div id="panel-body" hidden={collapsed}>
        <Search token={token} bbox={bbox} onResult={onSearchResult} />
        <Locate state={locating} secondary={Boolean(card)} onLocate={onLocate} />
        <div aria-live="polite">{card ? <LocationCard {...card} /> : <Intro />}</div>
      </div>
    </section>
  );
}

export default AnswerPanel;
