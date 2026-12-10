import { LIQ_CLASSES, PGA_RAMP } from "./hazard";
import "./Legend.css";

const gradient = `linear-gradient(to right, ${PGA_RAMP.map(([, c]) => c).join(", ")})`;
const PGA_LABELS = ["0,2", "0,4", "0,6", "0,8", "≥1,0"];

const Legend = ({ showLiquefaction, onToggleLiquefaction, hidden }) => (
  <div className={`legend${hidden ? " legend-hidden" : ""}`}>
    <h4>Yer sarsıntısı (PGA, 475 yıllık)</h4>
    <div className="legend-bar" style={{ background: gradient }} />
    <div className="legend-bar-labels">
      {PGA_LABELS.map((l) => (
        <span key={l}>{l}</span>
      ))}
      <span>g</span>
    </div>
    <label className="legend-toggle">
      <input
        type="checkbox"
        checked={showLiquefaction}
        onChange={(e) => onToggleLiquefaction(e.target.checked)}
      />{" "}
      Sıvılaşma
    </label>
    {Object.entries(LIQ_CLASSES).map(([key, { color, label }]) => (
      <div key={key} className="legend-item">
        <span className="legend-swatch" style={{ backgroundColor: color }} />
        {label} ({key})
      </div>
    ))}
    <div className="legend-note">Renksiz: işaretli değil, güvenli anlamına gelmez</div>
    <div className="legend-note">Renksiz alanlarda zemin verisi yok</div>
  </div>
);

export default Legend;
