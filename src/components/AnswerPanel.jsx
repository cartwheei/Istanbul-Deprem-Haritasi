import { useEffect, useRef } from "react";
import MapboxGeocoder from "@mapbox/mapbox-gl-geocoder";
import "@mapbox/mapbox-gl-geocoder/dist/mapbox-gl-geocoder.css";
import LocationCard from "./LocationCard";
import { InfoIcon, LocateIcon } from "./icons";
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

function AnswerPanel({ token, bbox, card, onSearchResult, onAbout, locating, onLocate }) {
  return (
    <section className="panel" aria-label="Adres sonucu">
      <header className="panel-head">
        <div>
          <h1>İstanbul Deprem Haritası</h1>
          <p className="panel-tagline">
            Bu harita, büyük bir depremde zeminin ne kadar sarsılacağını İBB mikrobölgeleme verisine dayanarak gösterir.
          </p>
        </div>
        <button type="button" className="panel-about" onClick={onAbout} aria-label="Harita hakkında" title="Harita hakkında">
          <InfoIcon />
        </button>
      </header>
      <Search token={token} bbox={bbox} onResult={onSearchResult} />
      <Locate state={locating} secondary={Boolean(card)} onLocate={onLocate} />
      <div aria-live="polite">{card ? <LocationCard {...card} /> : <Intro />}</div>
    </section>
  );
}

export default AnswerPanel;
