import assert from "node:assert/strict";
import test from "node:test";
import { guardRenderer } from "./receive-input.mjs";

test("a renderer trap stops only the affected instance and ordinary errors allow retry", () => {
  let calls = 0;
  const exports = {
    memory: {},
    draw: () => ++calls,
    reject() { throw new Error("bad input"); },
    abort() { throw new WebAssembly.RuntimeError("test trap"); },
    Writer: class { constructor() { ++calls; } },
  };
  const first = guardRenderer(exports);
  const second = guardRenderer(exports);
  const draw = first.draw;
  assert.equal(first.memory, exports.memory);
  assert.throws(first.reject, /bad input/);
  assert.ok(new first.Writer() instanceof exports.Writer);
  assert.equal(draw(), 2);
  assert.throws(first.abort, /Reload Scribe/);
  assert.throws(draw, /Reload Scribe/);
  assert.throws(() => new first.Writer(), /Reload Scribe/);
  assert.equal(second.draw(), 3);
});
