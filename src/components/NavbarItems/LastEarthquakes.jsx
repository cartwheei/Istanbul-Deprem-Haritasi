import { Accordion, Button } from "react-bootstrap";
import { RiEarthquakeFill } from "react-icons/ri";


function LastEarthquakes(props) {
  async function requestEarthQuake() {
    try {
      const earthQuakeData = await fetchEarthQuakeData(getDate());
      const feature = earthQuakeData.features?.[0];
      if (!feature) return;
      const coords = getEarthQuakeCoords(feature);
      const info = getEarthQuakeInfo(feature);

      props.onSelectEarthquake(coords.longitude, coords.latitude);
      props.setEarthQuake({
        ...coords,
        ...info,
      });
    } catch (err) {
      console.error("Deprem verisi alınamadı:", err);
    }
  }

  const fetchEarthQuakeData = async (date) => {
    const params = new URLSearchParams({
      format: "geojson",
      starttime: "2021-01-02",
      endtime: date,
      minlatitude: "40.165460682065535",
      maxlatitude: "42.14093947168063",
      minlongitude: "26.153955078125",
      maxlongitude: "30.147499999999996",
      limit: "1",
    });
    const res = await fetch(
      `https://earthquake.usgs.gov/fdsnws/event/1/query?${params}`
    );
    if (!res.ok) throw new Error(`USGS HTTP ${res.status}`);
    return res.json();
  };

  const getEarthQuakeInfo = (feature) => {
    const id = feature.id;
    const { detail, time, mag, title } = feature.properties;
    return {
      id,
      detail,
      time,
      mag,
      title,
    };
  };

  const getEarthQuakeCoords = (feature) => {
    return {
      longitude: feature.geometry.coordinates[0],
      latitude: feature.geometry.coordinates[1],
    };
  };

  const getDate = () => {
    const today = new Date();
    return today.toISOString().substring(0, 10);
  };

  return (
    <Accordion.Item eventKey="2">
      <Accordion.Header>
        <div className="accordion-header-desc">
          <RiEarthquakeFill />
          Son Depremler
        </div>
      </Accordion.Header>
      <Accordion.Body>
        <div className="helpful-links">
          <Button
            className="helpful-link-button"
            variant="secondary"
            onClick={requestEarthQuake}
          >
            <span className="helpful-link-button">Son Büyük Depremler</span>
          </Button>
        </div>
      </Accordion.Body>
    </Accordion.Item>
  );
}

export default LastEarthquakes;
