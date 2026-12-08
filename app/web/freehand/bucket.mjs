// Four-connected flood fill and oriented pixel-boundary walks. Separate rings
// belong to one even-odd path so that holes survive vectorization.
export function traceRegion(image, x, y) {
  const { width: w, height: h, data } = image;
  if (w * h > 512 * 512)
    throw Error("Bucket study surface exceeds 512 × 512 pixels.");
  x = Math.floor(x);
  y = Math.floor(y);
  if (x < 0 || y < 0 || x >= w || y >= h)
    throw Error("Choose a point inside the board.");
  const start = y * w + x,
    seen = new Uint8Array(w * h),
    queue = [start];
  seen[start] = 1;
  const same = (i) =>
    [0, 1, 2, 3].every(
      (k) => Math.abs(data[i * 4 + k] - data[start * 4 + k]) <= 24,
    );
  for (let n = 0; n < queue.length; n++) {
    const a = queue[n],
      px = a % w,
      py = Math.floor(a / w);
    const neighbors = [];
    if (px > 0) neighbors.push(a - 1);
    if (px + 1 < w) neighbors.push(a + 1);
    if (py > 0) neighbors.push(a - w);
    if (py + 1 < h) neighbors.push(a + w);
    for (const b of neighbors)
      if (!seen[b] && same(b)) {
        seen[b] = 1;
        queue.push(b);
      }
  }
  const stride = w + 1,
    edges = new Map(),
    steps = [1, stride, -1, -stride];
  const edge = (a, k) => edges.set(a, (edges.get(a) || 0) | (1 << k));
  for (const a of queue) {
    const u = (a % w) + Math.floor(a / w) * stride;
    if (a < w || !seen[a - w]) edge(u, 0);
    if (a % w === w - 1 || !seen[a + 1]) edge(u + 1, 1);
    if (a >= w * (h - 1) || !seen[a + w]) edge(u + stride + 1, 2);
    if (a % w === 0 || !seen[a - 1]) edge(u + stride, 3);
  }
  const rings = [];
  while (edges.size) {
    const start = edges.keys().next().value;
    let p = start,
      dir = 0;
    const ring = [];
    do {
      const candidates = edges.get(p) || 0;
      const chosen = [(dir + 1) % 4, dir, (dir + 3) % 4, (dir + 2) % 4].find(
        (k) => candidates & (1 << k),
      );
      if (chosen === undefined) throw Error("Open region boundary.");
      ring.push([p % stride, Math.floor(p / stride)]);
      const remaining = candidates & ~(1 << chosen);
      if (remaining) edges.set(p, remaining);
      else edges.delete(p);
      dir = chosen;
      p += steps[dir];
    } while (p !== start);
    ring.push(ring[0]);
    rings.push(ring);
  }
  return rings;
}
