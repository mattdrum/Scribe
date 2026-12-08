// Pick the snap point nearest the cursor among the enabled snap types.
import {
  dist, lineLineIntersection, lineCircleIntersections, circleCircleIntersections, tangentPoints,
  perpendicularFoot, midpoint, quadrants, angleSnap, nearestOnSegment,
} from "./snap-geometry.mjs";

export const SNAP_TYPES = [
  ["grid", "Grid"],
  ["endpoint", "Endpoint"],
  ["midpoint", "Midpoint"],
  ["centre", "Centre"],
  ["intersection", "Intersection"],
  ["quadrant", "Quadrant"],
  ["tangent", "Tangent"],
  ["perpendicular", "Perpendicular"],
  ["parallel", "Parallel"],
  ["extension", "Extension"],
  ["nearest", "Nearest"],
  ["angle", "Angle"],
  ["object", "Object edges and pins"],
  ["pins", "Pins"],
];
// On by default: grid, endpoint/coincident, midpoint, centre, intersection.
export const SNAP_DEFAULTS = {
  master: true, grid: 8, showGrid: false, angleStep: 15,
  on: { grid: true, endpoint: true, midpoint: true, centre: true, intersection: true,
    quadrant: false, tangent: false, perpendicular: false, parallel: false, extension: false,
    nearest: false, angle: false, object: false, pins: true },
};
// Lower number wins when several candidates fall inside the pick radius.
const PRIORITY = { pins: 0, endpoint: 0, intersection: 1, midpoint: 2, centre: 3, quadrant: 4, tangent: 5,
  perpendicular: 6, parallel: 7, extension: 8, nearest: 9, object: 10, angle: 11, grid: 12 };

function segmentsOf(geo) {
  const segs = [];
  for (const g of geo) {
    if (g.kind === "line") segs.push({ id: g.id, a: g.pts[0], b: g.pts[1], line: true });
    if (g.kind === "polyline") for (let i = 1; i < g.pts.length; i++) segs.push({ id: g.id, a: g.pts[i - 1], b: g.pts[i], line: false });
    if (g.kind === "box") for (let i = 0; i < 4; i++) segs.push({ id: g.id, a: g.pts[i], b: g.pts[(i + 1) % 4], line: false });
  }
  return segs;
}

// ctx: { cursor, radius (page units), cfg, geo, anchor (start of the line being drawn), page: {w,h}, pins: [[x,y]] }
export function pickSnap(ctx) {
  const { cursor, radius, cfg } = ctx;
  if (!cfg.master) return null;
  const on = t => !!cfg.on[t];
  const cands = [];
  const add = (type, p, extra = {}) => { if (p && on(type)) cands.push({ type, p, d: dist(cursor, p), ...extra }); };
  const segs = segmentsOf(ctx.geo);
  const circles = ctx.geo.filter(g => g.kind === "circle").map(g => g.circle);

  for (const g of ctx.geo) {
    if (g.kind === "line" || g.kind === "polyline") {
      for (const p of [g.pts[0], g.pts.at(-1)]) add("endpoint", p);
      for (let i = 1; i < g.pts.length; i++) add("midpoint", midpoint(g.pts[i - 1], g.pts[i]));
    }
    if (g.kind === "box") {
      for (const p of g.pts) add("endpoint", p);
      for (let i = 0; i < 4; i++) add("midpoint", midpoint(g.pts[i], g.pts[(i + 1) % 4]));
    }
    if (g.kind === "pin") add("pins", g.pts[0]);
  }
  for (const g of ctx.geo) {
    if (g.kind === "box" || g.kind === "circle") add("centre", g.kind === "box" ? g.centre : g.circle.c);
  }
  for (const c of circles) for (const p of quadrants(c)) add("quadrant", p);

  // Intersections of segments with segments and circles.
  for (let i = 0; i < segs.length; i++) {
    for (let j = i + 1; j < segs.length; j++) {
      if (segs[i].id === segs[j].id) continue;
      const p = lineLineIntersection(segs[i].a, segs[i].b, segs[j].a, segs[j].b);
      if (p && dist(cursor, p) <= radius) add("intersection", p);
    }
    for (const c of circles) for (const p of lineCircleIntersections(segs[i].a, segs[i].b, c)) add("intersection", p);
  }
  for (let i = 0; i < circles.length; i++) for (let j = i + 1; j < circles.length; j++) for (const p of circleCircleIntersections(circles[i], circles[j])) add("intersection", p);

  if (ctx.anchor) {
    for (const c of circles) for (const p of tangentPoints(ctx.anchor, c)) add("tangent", p);
    for (const s of segs) {
      const foot = perpendicularFoot(ctx.anchor, s.a, s.b, { extend: false });
      if (foot) add("perpendicular", foot);
      // Parallel: keep the drawn direction parallel to the segment.
      const vx = s.b[0] - s.a[0], vy = s.b[1] - s.a[1], len = Math.hypot(vx, vy);
      if (len > 1e-9) {
        const ux = vx / len, uy = vy / len;
        const t = (cursor[0] - ctx.anchor[0]) * ux + (cursor[1] - ctx.anchor[1]) * uy;
        add("parallel", [ctx.anchor[0] + ux * t, ctx.anchor[1] + uy * t], { guide: [s.a, s.b] });
      }
    }
    add("angle", angleSnap(ctx.anchor, cursor, cfg.angleStep || 15));
  }
  // Extension: continue a segment past its ends.
  for (const s of segs) {
    const p = perpendicularFoot(cursor, s.a, s.b, { extend: true });
    if (!p) continue;
    const onSeg = nearestOnSegment(cursor, s.a, s.b);
    if (dist(p, onSeg) > 1e-6) add("extension", p, { guide: [dist(p, s.a) < dist(p, s.b) ? s.a : s.b, p] });
  }
  for (const s of segs) add("nearest", nearestOnSegment(cursor, s.a, s.b));
  for (const c of circles) {
    const d = dist(cursor, c.c);
    if (d > 1e-9) add("nearest", [c.c[0] + (cursor[0] - c.c[0]) / d * c.r, c.c[1] + (cursor[1] - c.c[1]) / d * c.r]);
  }
  if (ctx.page) {
    const { w, h } = ctx.page, m = 16;
    for (const p of [[w / 2, h / 2], [m, m], [w - m, m], [m, h - m], [w - m, h - m]]) add("object", p);
  }
  for (const p of ctx.pins || []) add("object", p);
  if (on("grid") && cfg.grid > 0) {
    const g = cfg.grid;
    add("grid", [Math.round(cursor[0] / g) * g, Math.round(cursor[1] / g) * g]);
  }
  // Grid is always within half a cell, so it only applies when nothing closer-ranked is near.
  const near = cands.filter(c => c.type === "grid" || c.d <= radius);
  if (!near.length) return null;
  near.sort((a, b) => (PRIORITY[a.type] - PRIORITY[b.type]) || (a.d - b.d));
  return near[0];
}
