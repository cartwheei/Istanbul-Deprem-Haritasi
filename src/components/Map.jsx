import { useState, useRef, useCallback } from "react";
import { createPortal } from "react-dom";
import MapGL, {
  Source,
  Layer,
  NavigationControl,
  FullscreenControl,
  ScaleControl,
  GeolocateControl,
  useControl,
} from "react-map-gl/mapbox";
import mapboxgl from "mapbox-gl";
import MapboxGeocoder from "@mapbox/mapbox-gl-geocoder";
import "@mapbox/mapbox-gl-geocoder/dist/mapbox-gl-geocoder.css";
import { Button } from "react-bootstrap";
import { GiHamburgerMenu } from "react-icons/gi";
import { FaGlobe } from "react-icons/fa";
import Legend from "./Legend";
import Navbar from "./Navbar";
import Pins from "./Pins";
import {
  anadolu_geojson_line,
  anadolu_geojson_name,
  anadolu_geojson_polygon,
} from "./LayerData";
import { geojson } from "./anadolu_data";
import "./Map.css";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;
const MAP_STYLE = "mapbox://styles/cartwheel/ckulfthjs0eop17o744fi3sym";

if (!MAPBOX_TOKEN) {
  console.error(
    "VITE_MAPBOX_TOKEN tanımlı değil. .env.example dosyasını .env.local olarak kopyalayıp token'ı girin."
  );
}

// İstanbul, Bursa ve Tekirdağ için sınırlar [lng, lat]
const MAX_BOUNDS = [
  [26.5, 39.8], // Güneybatı: Tekirdağ'ın batısı ve Bursa'nın güneyi
  [30.8, 41.8], // Kuzeydoğu: İstanbul'un doğusu ve kuzey kıyısı
];

const INITIAL_VIEW = {
  latitude: 40.954492756949186,
  longitude: 29.266891479492188,
  zoom: 10,
};

function GeocoderControl() {
  useControl(
    () =>
      new MapboxGeocoder({
        accessToken: MAPBOX_TOKEN,
        mapboxgl,
        placeholder: "Arama",
        language: "tr",
        countries: "tr",
        bbox: [...MAX_BOUNDS[0], ...MAX_BOUNDS[1]],
      }),
    { position: "top-right" }
  );
  return null;
}

function ResetControl({ onClick }) {
  const [container] = useState(() => {
    const el = document.createElement("div");
    el.className = "mapboxgl-ctrl mapboxgl-ctrl-group";
    return el;
  });

  useControl(
    () => ({
      onAdd: () => container,
      onRemove: () => container.remove(),
    }),
    { position: "top-right" }
  );

  return createPortal(
    <button
      type="button"
      className="reset-map-button"
      title="Haritayı sıfırla"
      aria-label="Haritayı sıfırla"
      onClick={onClick}
    >
      <FaGlobe />
    </button>,
    container
  );
}

function Map() {
  const mapRef = useRef(null);
  const [sidebar, setSidebarState] = useState(false);
  const [earthQuake, setEarthQuake] = useState({});

  const resetMap = useCallback(() => {
    mapRef.current?.flyTo({
      center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude],
      zoom: INITIAL_VIEW.zoom,
      speed: 1.2,
    });
  }, []);

  const onSelectEarthquake = useCallback((longitude, latitude) => {
    mapRef.current?.flyTo({ center: [longitude, latitude], zoom: 13, speed: 1.2 });
  }, []);

  return (
    <div className="map-wrapper">
      <MapGL
        ref={mapRef}
        initialViewState={INITIAL_VIEW}
        mapboxAccessToken={MAPBOX_TOKEN}
        mapStyle={MAP_STYLE}
        style={{ width: "100vw", height: "100dvh" }}
        minZoom={8}
        maxBounds={MAX_BOUNDS}
      >
        {earthQuake.id && (
          <Pins earthQuake={earthQuake} setEarthQuake={setEarthQuake} />
        )}

        <Source type="geojson" data={geojson}>
          <Layer {...anadolu_geojson_line} />
          <Layer {...anadolu_geojson_name} />
          <Layer {...anadolu_geojson_polygon} />
        </Source>

        <GeocoderControl />
        <FullscreenControl position="top-right" />
        <NavigationControl position="top-right" />
        <GeolocateControl position="top-right" />
        <ResetControl onClick={resetMap} />
        <ScaleControl position="bottom-left" />
      </MapGL>

      <Button
        onClick={() => setSidebarState(true)}
        className="collapse-menu-button"
        style={{ visibility: sidebar ? "hidden" : "visible" }}
        aria-label="Menüyü aç"
      >
        <GiHamburgerMenu className="collapse-menu-button-span-svg" />
      </Button>
      <Legend />
      {sidebar && (
        <Navbar
          setSidebarState={setSidebarState}
          sidebar={sidebar}
          onSelectEarthquake={onSelectEarthquake}
          setEarthQuake={setEarthQuake}
        />
      )}
    </div>
  );
}

export default Map;
