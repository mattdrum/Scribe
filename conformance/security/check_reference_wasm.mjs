// Use the same ABI and artifact the packaged browser uses.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const {vectors} = JSON.parse(await readFile(new URL('./reference-parity.json', import.meta.url), 'utf8'));
const {instance: {exports: w}} = await WebAssembly.instantiate(await readFile(process.argv[2]));
assert.equal(typeof w.scribe_refs, 'function', 'Packaged browser reference ABI');
for (const row of vectors) {
    const bytes = Buffer.from(row.hex, 'hex');
    const inPtr = w.scribe_in(bytes.length);
    new Uint8Array(w.memory.buffer, inPtr, bytes.length).set(bytes);
    const outPtr = w.scribe_refs(bytes.length, row.transfer_complete ? 1 : 0);
    const size = new DataView(w.memory.buffer).getUint32(outPtr, true);
    const got = JSON.parse(new TextDecoder().decode(new Uint8Array(w.memory.buffer, outPtr+4, size)));
    assert.equal(got.digest, row.digest, row.name);
    assert.equal(got.id4, row.id4, row.name);
    assert.equal(got.error !== null, row.digest === null, row.name);
    assert.equal(got.reply4, row.id4 === null ? null : '00' + row.id4, row.name);
    assert.equal(got.annotate4, row.id4 === null ? null : '40' + row.id4, row.name);
    const simple = got.entries.map(({relation, target, kind, label}) => {
        if (kind === 'proposal') {
            assert.equal(label, 'proposed correction', row.name);
            return {relation, target, proposal: true};
        }
        return {relation, target};
    });
    assert.deepEqual(simple, row.entries, row.name);
}
console.log(`Browser WASM reference and proposal parity: ${vectors.length} cases passed.`);
