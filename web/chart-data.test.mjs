import test from "node:test";
import assert from "node:assert/strict";
import { chartPieces, parseChartTable, scaledSeries, chartNumber, MAX_POINTS } from "./chart-data.mjs";

test("CSV and spreadsheet paste keep quoted names, signs and the shared decimal scale", () => {
  const table = parseChartTable('\uFEFF"North, east","Site ""B"""\r\n-1.25,0\r\n2.5,4.0001\r\n');
  assert.deepEqual(scaledSeries(table), {
    columns: [["North, east", [-12500, 25000]], ['Site "B"', [0, 40001]]], exponent: -4,
  });
  assert.deepEqual(parseChartTable("1\t.5\n-2\t2e3\n"), [
    { name: "S1", vals: [1, -2] }, { name: "S2", vals: [0.5, 2000] },
  ]);
  assert.deepEqual(parseChartTable("A\n0"), [{ name: "A", vals: [0] }]);
});

test("bad input cannot silently zero, truncate or round chart samples", () => {
  for (const text of ["", "X,Y", "X,Y\n1", "1,2\n3,bad", "1\t2\n3\t", "A\n=1+2", '"A,B\n2', "1,2,3,4,5,6,7", "1\n".repeat(MAX_POINTS + 1)]) {
    assert.throws(() => parseChartTable(text), Error, text.slice(0, 16));
  }
  for (const text of [" ", "0x10", "1e999", "-1e-999", "NaN"]) assert.equal(chartNumber(text), null);
  assert.throws(() => scaledSeries(parseChartTable("1e15,0.12345")), /precision/);
});

test("line, bar and scatter become individual shapes in chart coordinates", () => {
  const table = { series: parseChartTable("East,West\n2,4\n6,8"), title: "Report", x: "Day" };
  for (const style of [0, 1, 2]) {
    const pieces = chartPieces(["CHART", [-100, -60], 200, 120, 1, style | 16], table, () => 7);
    const ops = pieces.map(p => p.at(-1));
    const named = name => ops.filter(op => op[0] === name);
    assert.equal(named("POLYLINE").length, style === 0 ? 5 : 3);
    assert.equal(named("CIRCLE").length, style === 2 ? 4 : 0);
    assert.equal(named("RECT").length, style === 1 ? 7 : 3);
    assert.deepEqual(named("TEXT").slice(2).map(o => o[2]), ["Report", "Day", "East", "West"]);
    if (style === 0) assert.deepEqual(named("POLYLINE")[3][1], [[-100, 60], [100, -20]]);
  }
});
