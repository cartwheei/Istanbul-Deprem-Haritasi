// Canvas-drawn fill patterns for the map (no-data hatch, liquefaction dots).
import { NO_DATA_PATTERN } from "./hazard.js";

const RATIO = 2;

function draw(size, paint) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size * RATIO;
  const ctx = canvas.getContext("2d");
  ctx.scale(RATIO, RATIO);
  paint(ctx, size);
  return ctx.getImageData(0, 0, size * RATIO, size * RATIO);
}

const hatch = () =>
  draw(8, (ctx, s) => {
    ctx.fillStyle = "rgba(128, 124, 118, 0.18)";
    ctx.fillRect(0, 0, s, s);
    ctx.strokeStyle = "rgba(170, 164, 156, 0.75)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, s);
    ctx.lineTo(s, 0);
    ctx.moveTo(-1, 1);
    ctx.lineTo(1, -1);
    ctx.moveTo(s - 1, s + 1);
    ctx.lineTo(s + 1, s - 1);
    ctx.stroke();
  });

// Patterns vanish with every style change; add them back on demand.
export function addMapPatterns(map) {
  if (!map.hasImage(NO_DATA_PATTERN)) map.addImage(NO_DATA_PATTERN, hatch(), { pixelRatio: RATIO });
}
