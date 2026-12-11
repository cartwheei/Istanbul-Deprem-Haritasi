import { useState, useRef, useCallback, useEffect, useMemo } from "react";
import { createPortal } from "react-dom";
import MapGL, {
  Source,
  Layer,
  Marker,
  Popup,
  NavigationControl,
  ScaleControl,
  GeolocateControl,
  AttributionControl,
  useControl,
} from "react-map-gl/mapbox";
import AnswerPanel from "./AnswerPanel";
import Legend from "./Legend";
import QuakeStrip from "./QuakeStrip";
import AboutDialog from "./AboutDialog";
import { ResetIcon } from "./icons";
import {
  BASEMAPS,
  DATA_FILES,
  DEFAULT_TRANSPARENCY,
  liqFillLayer,
  liqLineLayer,
  mahalleLineLayer,
  opacityFrom,
  pgaFillLayer,
  selectionLayers,
} from "./hazard";
import { lookupAt } from "./locationData";
import { formatMag, formatWhen, placeTr, quakeQueryUrl } from "./quakes";
import "./Map.css";

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;

if (!MAPBOX_TOKEN) {
  console.error(
    "VITE_MAPBOX_TOKEN tanımlı değil. .env.example dosyasını .env.local olarak kopyalayıp token'ı girin."
  );
}

// İstanbul il sınırları (Silivri'den Şile'ye, Karadeniz kıyısından Marmara
// Denizi'nin İstanbul yarısına). Harita bu kutunun dışına kaydırılamaz. [lng, lat]
const MAX_BOUNDS = [
  [27.9, 40.55],
  [30.05, 41.62],
];
const GEOCODER_BBOX = [...MAX_BOUNDS[0], ...MAX_BOUNDS[1]];
const LOCALE = {
  "Map.Title": "Harita",
  "NavigationControl.ZoomIn": "Yakınlaştır",
  "NavigationControl.ZoomOut": "Uzaklaştır",
  "NavigationControl.ResetBearing": "Kuzeye döndür",
  "GeolocateControl.FindMyLocation": "Konumumu bul",
  "GeolocateControl.LocationNotAvailable": "Konum bilgisi alınamıyor",
  "AttributionControl.ToggleAttribution": "Harita kaynaklarını göster",
  "AttributionControl.MapFeedback": "Harita geri bildirimi",
  "ScaleControl.Meters": "m",
  "ScaleControl.Kilometers": "km",
};

const isNarrow = () => window.matchMedia("(max-width: 700px)").matches;
// Extent of the ground-shaking data (both PGA files); the map opens fitted to it.
const DATA_EXTENT = [
  [28.67, 40.8],
  [29.46, 41.1],
];
// Room taken by the floating panel and legend. Used only for one-off camera
// moves: a persistent map padding would let the view escape MAX_BOUNDS.
const overlayInsets = () =>
  isNarrow()
    ? { top: 64, bottom: Math.round(window.innerHeight * 0.3), left: 16, right: 16 }
    : { top: 24, bottom: 24, left: 384, right: 248 };
// Shift a flyTo target so it lands in the free part of the screen.
const freeAreaOffset = () => {
  const p = overlayInsets();
  return [(p.left - p.right) / 2, (p.top - p.bottom) / 2];
};

function ResetControl({ onClick }) {
  const [container] = useState(() => {
    const el = document.createElement("div");
    el.className = "mapboxgl-ctrl mapboxgl-ctrl-group";
    return el;
  });
  useControl(
    () => ({ onAdd: () => container, onRemove: () => container.remove() }),
    { position: "bottom-right" }
  );
  return createPortal(
    <button type="button" className="reset-map-button" title="Başlangıç görünümüne dön" aria-label="Başlangıç görünümüne dön" onClick={onClick}>
      <ResetIcon />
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

const merged = (list) => ({
  type: "FeatureCollection",
  features: list.flatMap((f) => (f.state === "ok" ? f.fc.features ?? [] : [])),
});

function useHazardData() {
  const [entries, setEntries] = useState(() =>
    Object.fromEntries(DATA_KEYS.map(([k, side]) => [`${k}.${side}`, { state: "loading" }]))
  );
  useEffect(() => {
    let cancelled = false;
    for (const [kind, side, file] of DATA_KEYS) {
      const set = (entry) => !cancelled && setEntries((prev) => ({ ...prev, [`${kind}.${side}`]: entry }));
      fetch(`${import.meta.env.BASE_URL}data/${file}`)
        .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
        .then((fc) => (fc?.type === "FeatureCollection" ? set({ state: "ok", fc }) : Promise.reject("geçersiz")))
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
    const group = (kind) => DATA_KEYS.filter(([k]) => k === kind).map(([, side]) => entries[`${kind}.${side}`]);
    return { pga: group("pga"), liq: group("liq"), mahalle: group("mahalle") };
  }, [entries]);

  const pgaCollection = useMemo(() => merged(files.pga), [files.pga]);
  const liqCollection = useMemo(() => merged(files.liq), [files.liq]);
  const mahalleCollection = useMemo(() => merged(files.mahalle), [files.mahalle]);
  return { files, pgaCollection, liqCollection, mahalleCollection };
}

const fetchQuakes = () =>
  fetch(quakeQueryUrl())
    .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`USGS HTTP ${res.status}`))))
    .then((fc) => ({ state: "ok", features: fc.features ?? [] }))
    .catch((err) => {
      console.warn("Deprem verisi alınamadı:", err);
      return { state: "error", features: [] };
    });

function useQuakes() {
  const [quakes, setQuakes] = useState({ state: "loading", features: [] });
  useEffect(() => {
    let cancelled = false;
    fetchQuakes().then((q) => !cancelled && setQuakes(q));
    return () => {
      cancelled = true;
    };
  }, []);
  const retry = useCallback(() => {
    setQuakes({ state: "loading", features: [] });
    fetchQuakes().then(setQuakes);
  }, []);
  return [quakes, retry];
}

const quakeLayer = {
  id: "quakes",
  type: "circle",
  paint: {
    "circle-radius": ["interpolate", ["linear"], ["coalesce", ["get", "mag"], 1], 1, 4, 3, 10, 5, 22],
    "circle-color": "#FFFFFF",
    "circle-opacity": 0.6,
    "circle-stroke-color": "#1C1C1E",
    "circle-stroke-width": 1.5,
  },
};
const quakeDotLayer = { id: "quakes-dot", type: "circle", paint: { "circle-radius": 2, "circle-color": "#1C1C1E" } };

function Map() {
  const mapRef = useRef(null);
  const [ready, setReady] = useState(false);
  const [card, setCard] = useState(null);
  const [quakeId, setQuakeId] = useState(null);
  const [showLiq, setShowLiq] = useState(true);
  const [transparency, setTransparency] = useState(DEFAULT_TRANSPARENCY);
  const [basemap, setBasemap] = useState("sade");
  const [aboutOpen, setAboutOpen] = useState(false);
  // "idle" | "locating" | "denied" | "unavailable"
  const [locating, setLocating] = useState("idle");
  const geolocateRef = useRef(null);
  const { files, pgaCollection, liqCollection, mahalleCollection } = useHazardData();
  const [quakes, reloadQuakes] = useQuakes();

  const onMapLoad = useCallback(() => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    // Turkish names on the basemap where Mapbox has them; again after every
    // basemap switch.
    const localize = () => {
      for (const layer of map.getStyle().layers) {
        if (layer.type === "symbol" && map.getLayoutProperty(layer.id, "text-field")) {
          map.setLayoutProperty(layer.id, "text-field", ["coalesce", ["get", "name_tr"], ["get", "name"]]);
        }
      }
    };
    localize();
    map.on("style.load", localize);
    setReady(true);
  }, []);

  const selectPoint = useCallback((point, place, { fly } = {}) => {
    setCard({ point, place });
    setQuakeId(null);
    if (fly)
      mapRef.current?.flyTo({
        center: point,
        zoom: Math.max(mapRef.current.getZoom(), 13.5),
        offset: freeAreaOffset(),
        speed: 1.4,
      });
  }, []);

  const selectQuake = useCallback(
    (id) => {
      const f = quakes.features.find((q) => q.id === id);
      if (!f) return;
      setQuakeId(id);
      const [lng, lat] = f.geometry.coordinates;
      mapRef.current?.flyTo({
        center: [lng, lat],
        zoom: Math.max(mapRef.current.getZoom(), 9.5),
        offset: freeAreaOffset(),
        speed: 1.2,
      });
    },
    [quakes.features]
  );

  const resetMap = useCallback(() => {
    setCard(null);
    setQuakeId(null);
    mapRef.current?.fitBounds(DATA_EXTENT, { padding: overlayInsets(), duration: 1200 });
  }, []);

  const onMapClick = useCallback(
    (e) => {
      const quake = e.features?.find((f) => f.layer.id === "quakes");
      if (quake) return selectQuake(quake.properties.id);
      selectPoint([e.lngLat.lng, e.lngLat.lat]);
    },
    [selectPoint, selectQuake]
  );

  const cardData = useMemo(() => (card ? { place: card.place, ...lookupAt(card.point, files) } : null), [card, files]);
  const selection = selectionLayers(cardData?.mahalle?.uavt);
  const opacity = opacityFrom(transparency);

  const quakeCollection = useMemo(
    () => ({
      type: "FeatureCollection",
      features: quakes.features.map((f) => ({ type: "Feature", geometry: f.geometry, properties: { id: f.id, mag: f.properties.mag } })),
    }),
    [quakes.features]
  );
  const selectedQuake = quakes.features.find((q) => q.id === quakeId);

  return (
    <div className="map-wrapper">
      <MapGL
        ref={mapRef}
        initialViewState={{ bounds: DATA_EXTENT, fitBoundsOptions: { padding: overlayInsets() } }}
        mapboxAccessToken={MAPBOX_TOKEN}
        mapStyle={BASEMAPS[basemap].style}
        style={{ position: "absolute", inset: 0 }}
        minZoom={8}
        maxBounds={MAX_BOUNDS}
        // Flat map: Mapbox v3 defaults to globe, which ignores maxBounds.
        projection="mercator"
        attributionControl={false}
        locale={LOCALE}
        interactiveLayerIds={ready ? ["quakes"] : []}
        cursor="crosshair"
        onClick={onMapClick}
        onLoad={onMapLoad}
      >
        {ready && (
          <>
            <Source id="pga" type="geojson" data={pgaCollection}>
              <Layer {...pgaFillLayer} paint={{ ...pgaFillLayer.paint, "fill-opacity": opacity }} />
            </Source>
            <Source id="liq" type="geojson" data={liqCollection}>
              <Layer
                {...liqFillLayer}
                paint={{ ...liqFillLayer.paint, "fill-opacity": opacity }}
                layout={{ visibility: showLiq ? "visible" : "none" }}
              />
              <Layer {...liqLineLayer} layout={{ visibility: showLiq ? "visible" : "none" }} />
            </Source>
            <Source id="mahalle-outline" type="geojson" data={mahalleCollection}>
              <Layer {...mahalleLineLayer} />
              {selection.map((l) => (
                <Layer key={l.id} {...l} />
              ))}
            </Source>
            <Source id="quakes" type="geojson" data={quakeCollection}>
              <Layer {...quakeLayer} />
              <Layer {...quakeDotLayer} />
            </Source>
          </>
        )}

        {card && (
          <Marker longitude={card.point[0]} latitude={card.point[1]}>
            <svg className="pin" width="30" height="30" viewBox="0 0 30 30" aria-hidden="true">
              <circle cx="15" cy="15" r="13" fill="#141414" fillOpacity=".18" />
              <circle cx="15" cy="15" r="6.5" fill="#141414" stroke="#fff" strokeWidth="2.6" />
            </svg>
          </Marker>
        )}

        {selectedQuake && (
          <Popup
            longitude={selectedQuake.geometry.coordinates[0]}
            latitude={selectedQuake.geometry.coordinates[1]}
            offset={14}
            closeOnClick={false}
            onClose={() => setQuakeId(null)}
          >
            <div className="quake-pop">
              <b>M {formatMag(selectedQuake.properties.mag)}</b>
              <span>{placeTr(selectedQuake.properties.place)}</span>
              <span>
                {formatWhen(selectedQuake.properties.time)} · {Math.round(selectedQuake.geometry.coordinates[2])} km
                derinlik
              </span>
              <small>Kaynak: USGS</small>
            </div>
          </Popup>
        )}

        <AttributionControl position="bottom-right" compact />
        <ScaleControl position="bottom-right" />
        <NavigationControl position="bottom-right" showCompass={false} />
        <GeolocateControl
          ref={geolocateRef}
          position="bottom-right"
          onGeolocate={(e) => {
            setLocating("idle");
            selectPoint([e.coords.longitude, e.coords.latitude], "Konumunuz", { fly: true });
          }}
          onError={(e) => setLocating(e.code === 1 ? "denied" : "unavailable")}
        />
        <ResetControl onClick={resetMap} />
      </MapGL>

      <AnswerPanel
        token={MAPBOX_TOKEN}
        bbox={GEOCODER_BBOX}
        card={cardData}
        onSearchResult={(r) => selectPoint(r.center, r.text, { fly: true })}
        onAbout={() => setAboutOpen(true)}
        locating={locating}
        onLocate={() => {
          setLocating("locating");
          // The map control does the work, so the blue position dot appears too.
          if (geolocateRef.current?.trigger() === false) setLocating("unavailable");
        }}
      />
      <Legend
        showLiquefaction={showLiq}
        onToggleLiquefaction={setShowLiq}
        transparency={transparency}
        onTransparency={setTransparency}
        basemap={basemap}
        onBasemap={setBasemap}
      />
      <QuakeStrip quakes={quakes} selectedId={quakeId} onSelect={selectQuake} onRetry={reloadQuakes} />
      <AboutDialog open={aboutOpen} onClose={() => setAboutOpen(false)} />
    </div>
  );
}

export default Map;
