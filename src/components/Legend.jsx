import { useState } from "react";
import { BASEMAPS, LIQ_CLASSES } from "./hazard";
import { ChevronIcon } from "./icons";
import "./Legend.css";

const narrow = () => typeof window !== "undefined" && window.matchMedia("(max-width: 700px)").matches;

const Legend = ({ showLiquefaction, onToggleLiquefaction, transparency, onTransparency, basemap, onBasemap }) => {
  const [open, setOpen] = useState(() => !narrow());
  return (
    <section className={`legend${open ? " is-open" : ""}`} aria-label="Katmanlar ve lejant">
      <button type="button" className="legend-head" aria-expanded={open} onClick={() => setOpen((o) => !o)}>
        Katmanlar
        <ChevronIcon />
      </button>
      {open && (
        <div className="legend-body">
          <div className="legend-group">
            <div className="legend-label">
              Yer ivmesi, g <small>475 yıllık</small>
            </div>
            <div className="legend-ramp" aria-hidden="true" />
            <div className="legend-ticks" aria-hidden="true">
              <span>0,2</span><span>0,4</span><span>0,6</span><span>0,8</span><span>1,0</span>
            </div>
            <p className="visually-hidden">Açık renkten koyuya doğru yer ivmesi 0,2 g'den 1,0 g ve üstüne artar.</p>
          </div>

          <div className="legend-group">
            <label className="legend-label legend-toggle">
              <input
                type="checkbox"
                checked={showLiquefaction}
                onChange={(e) => onToggleLiquefaction(e.target.checked)}
              />
              Sıvılaşma
            </label>
            <ul className="legend-liq">
              {Object.entries(LIQ_CLASSES).map(([key, { label, color }]) => (
                <li key={key}>
                  <i className="legend-swatch" style={{ background: color }} aria-hidden="true" />
                  {label}
                </li>
              ))}
            </ul>
            <div className="legend-nodata">
              <i className="legend-swatch legend-swatch-nodata" aria-hidden="true" />
              Zemin verisi yok
            </div>
          </div>

          <div className="legend-group">
            <label className="legend-label legend-range" htmlFor="transparency">
              Saydamlık <output htmlFor="transparency">%{transparency}</output>
            </label>
            <input
              id="transparency"
              type="range"
              min="0"
              max="90"
              step="10"
              value={transparency}
              onChange={(e) => onTransparency(Number(e.target.value))}
            />
          </div>

          <div className="legend-group">
            <div className="legend-label" id="basemap-label">Altlık</div>
            <div className="segmented" role="radiogroup" aria-labelledby="basemap-label">
              {Object.entries(BASEMAPS).map(([key, { label }]) => (
                <button
                  key={key}
                  type="button"
                  role="radio"
                  aria-checked={basemap === key}
                  onClick={() => onBasemap(key)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
};

export default Legend;
