// Exercise the same scribe_view entry point as the browser receiver.
import {readFileSync} from "node:fs";

const vectors = JSON.parse(readFileSync(new URL("animation-tracks.json", import.meta.url)));
const {instance: {exports: wasm}} = await WebAssembly.instantiate(readFileSync(process.argv[2]));
const frames = {};
for (const card of vectors.cards) {
  const bytes = Buffer.from(card.stream_hex, "hex");
  frames[card.name] = vectors.ticks.map(tick => {
    const input = wasm.scribe_in(bytes.length);
    new Uint8Array(wasm.memory.buffer, input, bytes.length).set(bytes);
    const output = wasm.scribe_view(bytes.length, tick / 100, 0);
    const length = new DataView(wasm.memory.buffer).getUint32(output, true);
    const {svg, notices} = JSON.parse(Buffer.from(new Uint8Array(wasm.memory.buffer, output + 4, length)));
    return {svg, notices};
  });
}
process.stdout.write(JSON.stringify(frames));
