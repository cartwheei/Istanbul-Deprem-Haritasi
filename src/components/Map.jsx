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
import LocationCard from "./LocationCard";
import {
  anadolu_geojson_line,
  anadolu_geojson_name,
  anadolu_geojson_polygon,
} from "./LayerData";
import { geojson } from "./anadolu_data";
import { DATA_FILES, pgaFillLayer, liqFillLayer, liqLineLayer } from "./hazard";
import { lookupAt } from "./locationData";
import "./Map.css";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;
const MAP_STYLE = "mapbox://styles/cartwheel/ckulfthjs0eop17o744fi3sym";
// Raster tileset of the Anadolu shaking map baked into the Mapbox style.
// Hidden on load: the PGA / liquefaction vector layers replace it.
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

const isNarrow = () => window.innerWidth <= 600;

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

// One entry per data file: { state: "loading" | "ok" | "error", fc }.
const DATA_KEYS = [
  ["pga", "anadolu", DATA_FILES.pga.anadolu],
  ["pga", "avrupa", DATA_FILES.pga.avrupa],
  ["liq", "anadolu", DATA_FILES.liq.anadolu],
  ["liq", "avrupa", DATA_FILES.liq.avrupa],
  ["mahalle", "all", DATA_FILES.mahalle],
];

function useHazardData() {
  const [entries, setEntries] = useState(() =>
    Object.fromEntries(DATA_KEYS.map(([k, side]) => [`${k}.${side}`, { state: "loading" }]))
  );
  useEffect(() => {
    let cancelled = false;
    for (const [kind, side, file] of DATA_KEYS) {
      const set = (entry) =>
        !cancelled && setEntries((prev) => ({ ...prev, [`${kind}.${side}`]: entry }));
      fetch(`${import.meta.env.BASE_URL}data/${file}`)
        .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
        .then((fc) =>
          fc?.type === "FeatureCollection" ? set({ state: "ok", fc }) : Promise.reject("geçersiz")
        )
        .catch((err) => {
          console.warn(`Veri yüklenemedi (${file}):`, err);
          set({ state: "error" });
        });
    }
    return () => {
      cancelled = true;
    };
  }, []);

  const files = useMemo(() => {
    const group = (kind) =>
      DATA_KEYS.filter(([k]) => k === kind).map(([, side]) => entries[`${kind}.${side}`]);
    return { pga: group("pga"), liq: group("liq"), mahalle: group("mahalle") };
  }, [entries]);

  const merged = (list) => ({
    type: "FeatureCollection",
    features: list.flatMap((f) => (f.state === "ok" ? f.fc.features ?? [] : [])),
  });
  const pgaCollection = useMemo(() => merged(files.pga), [files.pga]);
  const liqCollection = useMemo(() => merged(files.liq), [files.liq]);
  return { files, pgaCollection, liqCollection };
}

function Map() {
  const mapRef = useRef(null);
  const [sidebar, setSidebarState] = useState(false);
  const [earthQuake, setEarthQuake] = useState({});
  const [card, setCard] = useState(null);
  const [showLiq, setShowLiq] = useState(true);
  const { files, pgaCollection, liqCollection } = useHazardData();

  // The hazard layers are inserted before the district "line" layer, so they
  // are only mounted once that layer exists (it is added by a Source whose
  // mounting races with the style load and the data fetches).
  const [lineReady, setLineReady] = useState(false);
  const checkLineLayer = useCallback(() => {
    if (mapRef.current?.getMap().getLayer(anadolu_geojson_line.id)) setLineReady(true);
  }, []);

  const onMapLoad = useCallback(() => {
    checkLineLayer();
    const map = mapRef.current?.getMap();
    if (map?.getLayer(LEGACY_RASTER_LAYER)) {
      map.setLayoutProperty(LEGACY_RASTER_LAYER, "visibility", "none");
    }
  }, [checkLineLayer]);

  const resetMap = useCallback(() => {
    setCard(null);
    mapRef.current?.flyTo({
      center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude],
      zoom: INITIAL_VIEW.zoom,
      speed: 1.2,
    });
  }, []);

  const onSelectEarthquake = useCallback((longitude, latitude) => {
    mapRef.current?.flyTo({ center: [longitude, latitude], zoom: 13, speed: 1.2 });
  }, []);

  const openCardAt = useCallback((point, place, { minZoom } = {}) => {
    setCard({ point, place });
    // On narrow screens the card is almost as wide as the viewport, so bring
    // the point to the horizontal center, a bit below the middle, and open
    // the card upwards (see anchor on the Popup).
    if (isNarrow()) {
      mapRef.current?.easeTo({
        center: point,
        // Explicit zoom so this ease does not cancel the geocoder/geolocate
        // camera move (which would otherwise leave the map zoomed out).
        zoom: minZoom ? Math.max(mapRef.current.getZoom(), minZoom) : mapRef.current.getZoom(),
        offset: [0, window.innerHeight * 0.1],
        duration: 400,
      });
    }
  }, []);

  const cardData = useMemo(() => (card ? lookupAt(card.point, files) : null), [card, files]);

  const onMapClick = useCallback(
    (e) => openCardAt([e.lngLat.lng, e.lngLat.lat]),
    [openCardAt]
  );

  const onGeocoderResult = useCallback(
    (result) => openCardAt(result.center, result.place_name, { minZoom: 14 }),
    [openCardAt]
  );

  const onGeolocate = useCallback(
    (e) => openCardAt([e.coords.longitude, e.coords.latitude], "Konumunuz", { minZoom: 14 }),
    [openCardAt]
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
        onClick={onMapClick}
        onLoad={onMapLoad}
        onStyleData={checkLineLayer}
        onSourceData={checkLineLayer}
      >
        {earthQuake.id && (
          <Pins earthQuake={earthQuake} setEarthQuake={setEarthQuake} />
        )}

        <Source type="geojson" data={geojson}>
          <Layer {...anadolu_geojson_line} />
          <Layer {...anadolu_geojson_name} />
          <Layer {...anadolu_geojson_polygon} />
        </Source>

        {lineReady && pgaCollection.features.length > 0 && (
          <Source id="pga" type="geojson" data={pgaCollection}>
            <Layer {...pgaFillLayer} beforeId={anadolu_geojson_line.id} />
          </Source>
        )}

        {lineReady && liqCollection.features.length > 0 && (
          <Source id="liq" type="geojson" data={liqCollection}>
            <Layer
              {...liqFillLayer}
              layout={{ visibility: showLiq ? "visible" : "none" }}
              beforeId={anadolu_geojson_line.id}
            />
            <Layer
              {...liqLineLayer}
              layout={{ visibility: showLiq ? "visible" : "none" }}
              beforeId={anadolu_geojson_line.id}
            />
          </Source>
        )}

        {card && (
          <Popup
            longitude={card.point[0]}
            latitude={card.point[1]}
            anchor={isNarrow() ? "bottom" : undefined}
            closeOnClick={false}
            maxWidth="none"
            onClose={() => setCard(null)}
          >
            <LocationCard place={card.place} {...cardData} />
          </Popup>
        )}

        <GeocoderControl onResult={onGeocoderResult} />
        <FullscreenControl position="top-right" />
        <NavigationControl position="top-right" />
        <GeolocateControl position="top-right" onGeolocate={onGeolocate} />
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
      <Legend
        showLiquefaction={showLiq}
        onToggleLiquefaction={setShowLiq}
        hidden={Boolean(card)}
      />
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
