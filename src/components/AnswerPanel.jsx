import { useEffect, useRef } from "react";
import MapboxGeocoder from "@mapbox/mapbox-gl-geocoder";
import "@mapbox/mapbox-gl-geocoder/dist/mapbox-gl-geocoder.css";
import LocationCard from "./LocationCard";
import { InfoIcon } from "./icons";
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
      placeholder: "Adres, sokak ya da mahalle ara",
      language: "tr",
      countries: "tr",
      bbox,
      marker: false,
      flyTo: false,
    });
    geocoder.on("result", (e) => onResultRef.current?.(e.result));
    const el = ref.current;
    geocoder.addTo(el);
    el.querySelector("input")?.setAttribute("aria-label", "Adres ara");
    return () => {
      geocoder.onRemove?.();
      el.replaceChildren();
    };
  }, [token, bbox]);

  return <div ref={ref} className="search" />;
}

const Intro = () => (
  <p className="answer-intro">Adres ara ya da haritaya tıkla: zeminin büyük bir depremde ne kadar sallanacağını gösterelim.</p>
);

function AnswerPanel({ token, bbox, card, onSearchResult, onAbout }) {
  return (
    <section className="panel" aria-label="Adres cevabı">
      <header className="panel-head">
        <h1>İstanbul Deprem Haritası</h1>
        <button type="button" className="panel-about" onClick={onAbout} aria-label="Harita hakkında" title="Harita hakkında">
          <InfoIcon />
        </button>
      </header>
      <Search token={token} bbox={bbox} onResult={onSearchResult} />
      <div aria-live="polite">{card ? <LocationCard {...card} /> : <Intro />}</div>
    </section>
  );
}

export default AnswerPanel;
