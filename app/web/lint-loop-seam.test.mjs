import assert from "node:assert/strict";
import {
  dividesWithinTick,
  formatSeconds,
  lintLoopSeams,
  suggestPeriods,
} from "./lint-loop-seam.mjs";

function anim(...ops) {
  return { chunks: [{ type: "H" }, { type: "A", ops }] };
}
function track(oid, keys, { ease = 0, cycle = false } = {}) {
  return ["TRACK", oid, 0, ease | (cycle ? 0x80 : 0), keys];
}

assert.equal(formatSeconds(1400), "14 s");
assert.equal(formatSeconds(900), "9 s");
assert.equal(formatSeconds(700), "7 s");
assert.equal(formatSeconds(750), "7.5 s");
assert.equal(formatSeconds(701), "7.01 s");

assert.equal(dividesWithinTick(1400, 700), true);
assert.equal(dividesWithinTick(1400, 1400), true);
assert.equal(dividesWithinTick(1400, 1401), true);
assert.equal(dividesWithinTick(1400, 699), false);
assert.equal(dividesWithinTick(1400, 900), false);
assert.equal(dividesWithinTick(1400, 0), true);

assert.deepEqual(suggestPeriods(1400, 900), [700, 1400]);

const christmas = anim(
  ["TIMELINE", 1400, 10, 1],
  track(1, [[0, 0], [1400, 100]], { cycle: true }),
  track(2, [[0, 0], [900, 100]], { cycle: true }),
);
assert.deepEqual(lintLoopSeams(christmas), [
  "track 2 period 9 s does not divide 14 s loop; use 7 s or 14 s",
]);

assert.deepEqual(
  lintLoopSeams(anim(
    ["TIMELINE", 1400, 10, 1],
    track(1, [[0, 0], [1400, 100]], { cycle: true }),
    track(2, [[0, 0], [700, 100]], { cycle: true }),
  )),
  [],
);

assert.deepEqual(
  lintLoopSeams(anim(
    ["TIMELINE", 1400, 10, 1],
    track(1, [[0, 0], [1401, 100]], { cycle: true }),
  )),
  [],
);

assert.deepEqual(
  lintLoopSeams(anim(
    ["TIMELINE", 1400, 10, 0],
    track(2, [[0, 0], [900, 100]], { cycle: true }),
    track(3, [[0, 0], [1400, 50]], { cycle: false }),
  )),
  [],
);

assert.deepEqual(
  lintLoopSeams(anim(
    ["TIMELINE", 1400, 10, 1],
    track(1, [[0, 0], [1400, 100]], { cycle: false }),
  )),
  ["note: track 1 start and end values differ; the 14 s loop will jump"],
);

assert.deepEqual(
  lintLoopSeams(anim(
    ["TIMELINE", 1400, 10, 1],
    track(1, [[0, 0], [700, 50], [1400, 0]], { cycle: false }),
  )),
  [],
);

assert.deepEqual(lintLoopSeams({ chunks: [] }), []);
assert.deepEqual(lintLoopSeams(null), []);

console.log("lint-loop-seam: ok");
