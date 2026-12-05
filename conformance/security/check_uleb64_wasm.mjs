// Run the same scalar vectors against a wasm32 build of the production reader.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

const {instance: {exports: wasm}} = await WebAssembly.instantiate(await readFile(process.argv[2]));
const rows = (await readFile(new URL("./uleb64.tsv", import.meta.url), "utf8"))
    .trimEnd().split("\n").filter(row => !row.startsWith("#"));
for (const row of rows) {
    const [name, hex, want] = row.split("\t");
    const bytes = Buffer.from(hex, "hex");
    new Uint8Array(wasm.memory.buffer, wasm.uleb_fixture_input(), bytes.length).set(bytes);
    const status = wasm.uleb_fixture_decode(bytes.length);
    if (want === "overflow" || want === "eof") {
        assert.equal(status, want === "overflow" ? 1 : 2, name);
    } else {
        assert.equal(status, 0, name);
        assert.equal(BigInt.asUintN(64, wasm.uleb_fixture_value()), BigInt(want), name);
    }
}
assert.equal(wasm.uleb_fixture_size32(), 1, "checked usize conversion rejects a size outside wasm32");
console.log(`WASM ULEB64 shared scalar vectors: ${rows.length} passed; checked usize conversion passed.`);

assert.equal(wasm.fuel_fixture_small_read(), 1, "debug fixture ledger exhausted without overcharging");
