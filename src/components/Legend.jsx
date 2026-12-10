import { ZONES } from "./zonation";
import "./Legend.css";

const Legend = () => {
  return (
    <div className="legend">
      <h4>Yer Sarsıntısı Tehlikesi</h4>
      {Object.entries(ZONES).map(([zone, { color, label }]) => (
        <div key={zone}>
          <span style={{ backgroundColor: color }} />
          {zone}: {label}
        </div>
      ))}
      <div className="legend-note">İBB mikrobölgeleme, 250 m kare</div>
    </div>
  );
};

export default Legend;
