import { corpus } from "./corpus.mjs";
import { fitStroke, wrap, polyPath, clean } from "./fit.mjs";
import { recognize, templates } from "./recognize.mjs";

const median = (xs) => xs.toSorted((a, b) => a - b)[Math.floor(xs.length / 2)];
export function strokeDoc(ops) {
  return {
    form: "stream",
    version: 1,
    caps: 1,
    libset: 1,
    libs: [],
    chunks: [{ type: "D", pass: 0, ops, cmode: 0 }],
  };
}
export async function benchmark(encode, human, progress = () => {}) {
  const size = (ops) => encode(strokeDoc(ops)).length;
  const result = {
    agent: globalThis.navigator?.userAgent || "Node / host",
    cores: globalThis.navigator?.hardwareConcurrency ?? null,
    displayScale: globalThis.devicePixelRatio ?? null,
    tolerance: 2,
    strokes: [],
    gestures: [],
  };
  for (const item of corpus) {
    for (const method of ["RDP", "VW"]) {
      const t = performance.now();
      const suggestion = recognize([item.points], item.closed);
      const f = fitStroke(item.points, {
          closed: item.closed,
          tolerance: 2,
          method,
          size,
        }),
        ms = performance.now() - t;
      const b = f.best;
      if (!b) throw Error("No admissible fit for " + item.name);
      const doc = strokeDoc(wrap([b.ops], item.closed));
      const times = [];
      for (let i = 0; i < 12; i++) {
        const start = performance.now();
        for (let k = 0; k < 32; k++) encode(doc);
        if (i >= 2) times.push((performance.now() - start) / 32);
      }
      result.strokes.push({
        name: item.name,
        method,
        rawPoints: item.points.length,
        simplePoints: f.simple.length,
        rawBytes: f.rawBytes,
        simpleBytes: f.simpleBytes,
        family: b.family,
        fittedBytes: b.bytes,
        snapped: suggestion?.offered ? suggestion.label : null,
        snapBytes: suggestion?.offered ? size(suggestion.ops) : null,
        max: b.max,
        rms: b.rms,
        bound: b.bound,
        fitAndRecognizeMs: ms,
        encodeMs: median(times),
      });
      progress(item.name + " · " + method);
      await new Promise((r) => setTimeout(r, 0));
    }
  }
  const comparison = [
    ...human.map((row) => ({
      name: row.sample,
      expected: row.expected,
      parts: row.parts || [row.xy],
      human: true,
    })),
    ...templates
      .filter(
        (t) => t[2] || ["Double arrow", "Line", "Rounded box"].includes(t[0]),
      )
      .map(([name, parts]) => ({
        name: "geometry/" + name,
        expected: name,
        parts: parts.map((s) =>
          s.map(([x, y]) => [
            100 +
              x *
                ([
                  "First aid",
                  "Flag",
                  "Radio beacon",
                  "Tent",
                  "Radio",
                ].includes(name)
                  ? 3
                  : 40),
            100 +
              y *
                ([
                  "First aid",
                  "Flag",
                  "Radio beacon",
                  "Tent",
                  "Radio",
                ].includes(name)
                  ? 3
                  : 40),
          ]),
        ),
        human: false,
      })),
  ];
  for (const row of comparison) {
    const start = performance.now(),
      snap = recognize(row.parts),
      recognizeMs = performance.now() - start;
    const fits = row.parts.map((points) =>
      clean(points).length < 2
        ? { best: null }
        : fitStroke(points, {
            method: "RDP",
            closed: false,
            tolerance: 2,
            size,
          }),
    );
    const b = snap?.offered ? strokeDoc(snap.ops) : null,
      times = [];
    if (b)
      for (let i = 0; i < 7; i++) {
        const t = performance.now();
        for (let j = 0; j < 16; j++) encode(b);
        if (i) times.push((performance.now() - t) / 16);
      }
    result.gestures.push({
      name: row.name,
      human: row.human,
      expected: row.expected,
      offered: snap?.offered ? snap.label : null,
      rawBytes: size(
        wrap(
          row.parts.map((p) => polyPath(p, false)),
          false,
        ),
      ),
      fittedBytes: fits.every((x) => x.best)
        ? size(
            wrap(
              fits.map((f) => f.best.ops),
              false,
            ),
          )
        : null,
      snapBytes: b ? encode(b).length : null,
      recognizeMs,
      encodeMs: times.length ? median(times) : null,
    });
    progress(row.name);
    await new Promise((r) => setTimeout(r, 0));
  }
  return result;
}
