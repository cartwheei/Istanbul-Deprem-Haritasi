import { useState, useRef, useCallback, useEffect, useMemo } from "react";
import { createPortal } from "react-dom";
import MapGL, {
  Source,
  Layer,
  Popup,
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
import ZoneInfo from "./ZoneInfo";
import {
  anadolu_geojson_line,
  anadolu_geojson_name,
  anadolu_geojson_polygon,
} from "./LayerData";
import { geojson } from "./anadolu_data";
import {
  ZONATION_SOURCES,
  ZONATION_LAYER_ID,
  zonationFillLayer,
  findZone,
} from "./zonation";
import "./Map.css";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;
const MAP_STYLE = "mapbox://styles/cartwheel/ckulfthjs0eop17o744fi3sym";
// Raster tileset of the Anadolu shaking map baked into the Mapbox style.
// Hidden once the vector zonation data is loaded.
const LEGACY_RASTER_LAYER = "cartwheel-8niv4uha";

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

// İki yakanın çalışma alanlarını birlikte gösterir
const INITIAL_VIEW = {
  latitude: 40.975,
  longitude: 29.06,
  zoom: 10,
};

function GeocoderControl({ onResult }) {
  const onResultRef = useRef(onResult);
  useEffect(() => {
    onResultRef.current = onResult;
  }, [onResult]);

  useControl(
    () => {
      const geocoder = new MapboxGeocoder({
        accessToken: MAPBOX_TOKEN,
        mapboxgl,
        placeholder: "Adres ara",
        language: "tr",
        countries: "tr",
        bbox: [...MAX_BOUNDS[0], ...MAX_BOUNDS[1]],
      });
      geocoder.on("result", (e) => onResultRef.current?.(e.result));
      return geocoder;
    },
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

function useZonationData() {
  const [data, setData] = useState({});
  useEffect(() => {
    let cancelled = false;
    for (const [side, { file }] of Object.entries(ZONATION_SOURCES)) {
      fetch(`${import.meta.env.BASE_URL}data/${file}`)
        .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
        .then((fc) => !cancelled && setData((prev) => ({ ...prev, [side]: fc })))
        .catch((err) => console.warn(`Bölgeleme verisi yüklenemedi (${side}):`, err));
    }
    return () => {
      cancelled = true;
    };
  }, []);
  return data;
}

function Map() {
  const mapRef = useRef(null);
  const [mapLoaded, setMapLoaded] = useState(false);
  const [sidebar, setSidebarState] = useState(false);
  const [earthQuake, setEarthQuake] = useState({});
  const [zonePopup, setZonePopup] = useState(null);
  const [cursor, setCursor] = useState("");
  const zonation = useZonationData();

  const zonationCollection = useMemo(
    () => ({
      type: "FeatureCollection",
      features: Object.values(zonation).flatMap((fc) => fc.features ?? []),
    }),
    [zonation]
  );

  // Hide the old raster once the vector version of the Anadolu side is in.
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (mapLoaded && zonation.anadolu && map?.getLayer(LEGACY_RASTER_LAYER)) {
      map.setLayoutProperty(LEGACY_RASTER_LAYER, "visibility", "none");
    }
  }, [mapLoaded, zonation.anadolu]);

  const resetMap = useCallback(() => {
    setZonePopup(null);
    mapRef.current?.flyTo({
      center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude],
      zoom: INITIAL_VIEW.zoom,
      speed: 1.2,
    });
  }, []);

  const onSelectEarthquake = useCallback((longitude, latitude) => {
    mapRef.current?.flyTo({ center: [longitude, latitude], zoom: 13, speed: 1.2 });
  }, []);

  const onMapClick = useCallback((e) => {
    const feature = e.features?.[0];
    if (!feature) return;
    setZonePopup({
      longitude: e.lngLat.lng,
      latitude: e.lngLat.lat,
      ...feature.properties,
    });
  }, []);

  const onGeocoderResult = useCallback(
    (result) => {
      const [longitude, latitude] = result.center;
      const hit = findZone(Object.values(zonation), [longitude, latitude]);
      setZonePopup({ longitude, latitude, place: result.place_name, ...hit });
    },
    [zonation]
  );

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
        interactiveLayerIds={[ZONATION_LAYER_ID]}
        onClick={onMapClick}
        onMouseEnter={() => setCursor("pointer")}
        onMouseLeave={() => setCursor("")}
        cursor={cursor}
        onLoad={() => setMapLoaded(true)}
      >
        {earthQuake.id && (
          <Pins earthQuake={earthQuake} setEarthQuake={setEarthQuake} />
        )}

        <Source type="geojson" data={geojson}>
          <Layer {...anadolu_geojson_line} />
          <Layer {...anadolu_geojson_name} />
          <Layer {...anadolu_geojson_polygon} />
        </Source>

        {zonationCollection.features.length > 0 && (
          <Source id="zonation" type="geojson" data={zonationCollection}>
            <Layer {...zonationFillLayer} beforeId={anadolu_geojson_line.id} />
          </Source>
        )}

        {zonePopup && (
          <Popup
            longitude={zonePopup.longitude}
            latitude={zonePopup.latitude}
            anchor="bottom"
            closeOnClick={false}
            onClose={() => setZonePopup(null)}
          >
            <ZoneInfo
              zone={zonePopup.zone}
              side={zonePopup.side}
              place={zonePopup.place}
            />
          </Popup>
        )}

        <GeocoderControl onResult={onGeocoderResult} />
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
