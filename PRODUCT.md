# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: Istanbul residents checking the ground-shaking class of their own address, on desktop and on phones, often right after feeling a tremor or reading earthquake news. They arrive anxious and want a straight answer about how strongly the ground at that spot is expected to shake. Professionals (engineers, planners, students, journalists) may use it, but are not the design target.

## Product Purpose

A ground-shaking hazard map of Istanbul. For a given address it shows the expected peak ground acceleration band (yer sarsıntısı) and liquefaction class that İBB's microzonation studies assigned to that spot, and it shows recent earthquakes near Istanbul. The product is about ground shaking only: it gives no building information and makes no building-safety claims. Success: a resident leaves knowing how strongly the ground at their spot is expected to shake, what that means in plain words, which study and year it comes from, and whether their area is covered at all, without leaving more frightened than informed.

## Positioning

A plain-language, address-first reading of İBB's own microzonation ground-shaking data for Istanbul, paired with live USGS earthquakes, as a free public tool. It interprets official datasets for residents; it does not produce new hazard or risk assessments.

## Operating Context

- Opened in moments of anxiety (after a tremor or earthquake news), on desktop and on phones, often on mobile data.
- Residents search a neighbourhood, street or address, or use their location.
- Related public services: AFAD assembly-area lookup on e-Devlet, İBB Deprem ve Zemin İnceleme Müdürlüğü (data source).

## Capabilities and Constraints

- Static site: React + Vite, deployed to GitHub Pages from `master` (`https://cartwheei.github.io/Istanbul-Deprem-Haritasi/`).
- Map: Mapbox GL via react-map-gl; public `pk.` token from the `cartwheel` Mapbox account, URL-restricted. Geocoder restricted to Turkey and a Marmara bbox.
- Data (vector GeoJSON in `public/data/`, loaded at runtime; built by `scripts/zonation/` and `scripts/mahalle/`):
  - Ground shaking: peak ground acceleration (PGA, g, 475-year return period) digitised from İBB microzonation report figures, 250 m x 250 m cells merged into 5 range bands per side (`pga-anadolu.geojson`, `pga-avrupa.geojson`; properties `pga_min`, `pga_max`, `pga_rep`). Sources: Anadolu Yakası Mikrobölgeleme (İBB, 2009, Şekil 13.5.23) and Avrupa Yakası Güneyi Mikrobölgeleme (İBB, 2007, Şekil 8.3.2.1.7). Felt intensity (MMI) is derived from PGA with Wald et al. 1999 and labelled as an estimate.
  - Liquefaction hazard: classes AL (Yüksek), BL (Orta), CL (Düşük) from the same reports (`sivilasma-<yaka>.geojson`); known to under-count cells, so unmarked means "not marked", never "safe".
  - Neighbourhoods: 925 mahalle polygons for all Istanbul (OSM boundaries) with ilçe, mahalle name and UAVT code only (`mahalle-sinirlari.geojson`, ODbL). Scenario figures are no longer shipped.
- Point lookup (`lookupAt` in `src/components/locationData.js`) returns PGA band, liquefaction class and mahalle for a clicked, searched or located point; the result shows in `LocationCard`.
- Areas without a study have no data and must never read as low hazard.
- Terminology: the map shows ground-shaking hazard. It says nothing about buildings and must not imply building safety or risk.
- Decided 2026-12-11: the mahalle scenario figures and the risky-building link are removed from the address answer. Mahalle polygons stay for the place name and boundaries only.

## Brand Commitments

- Turkish-language interface (`lang="tr"`).
- Credit İBB Deprem ve Zemin İnceleme Müdürlüğü and the specific microzonation study (side, year) as the data source, with a link.
- Scope is ground shaking only: no building information, no building-risk calls to action.
- Mahalle casualty, heavy-damage and shelter scenario figures present in the data are not shown (decided, reconfirmed 2026-12-11: too likely to frighten without adding an action).

## Evidence on Hand

- PGA and liquefaction GeoJSON for the Anatolian side (2009) and the southern European side (2007), and the all-Istanbul mahalle scenario GeoJSON, in `public/data/`.
- Live USGS earthquake feed.
- No user research, testimonials or usage numbers exist; do not invent any.

## Product Principles

1. Answer the resident's question in a sentence before showing a map.
2. Inform without frightening: every hazard statement carries its meaning and its source (study, year, coverage).
3. Ground shaking, stated plainly: never drift into building safety or risk language.
4. Never let missing data look like safety.
5. Today matters most: recent earthquakes must include the current day and be one tap away.
6. Usable on desktop and one-handed on a phone under stress.

## Accessibility & Inclusion

Hazard classes must not rely on colour alone (colour-blind safe palette plus text or pattern). Keyboard and screen-reader access to the address answer. Text sized in rem, readable on small phones and large desktop screens.
