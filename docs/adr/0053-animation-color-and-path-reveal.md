# ADR 0053. Color and progressive path reveal tracks

**Decision.** December 6, 2026. Sparky, under Matthew’s delegation. Reserve two values of the property byte in V1 TRACK (opcode 0x83). Properties 0 through 8 already control 2D transforms, opacity, visibility and 3D rotation. Existing V1 tracks and static cards retain their bytes.

## Wire values

| Property | Absolute value of one key | Meaning |
|---|---|---|
| 9, color | A §2 paint reference. Zero means no paint. A positive value selects palette slot `value − 1`. | Key the object's color using its existing palette, including custom COLOR and COLORA definitions. |
| 10, path reveal | Integer `q` from 0 through 255 inclusive. | Draw the first `q / 255` of each stroked path's length. Zero draws none of the stroke. 255 draws the full stroke. |

Both use the existing TRACK grammar `83, u object_id, b property, b ease, u key_count, key_count × (u delta_ticks, s delta_value)`. Time and value both accumulate from zero for each track. Time advances in 10 ms ticks. The signed value delta uses the ordinary zigzag varint, including for negative changes and the first key. For example, reveal keys 0, 128 and 255 have value deltas 0, +128, +127, encoded as `00`, `80 02`, `fe 01`. The range applies to each accumulated key value. The single scalar needs no type tag or per-key length. Reserve no new opcode, chunk or capability bit.

Both properties use §5's linear, step and smoothstep easing, its first- and last-key holds, and its repeat period when ease bit 7 is set. Apply the eased time fraction to the property values. For color, resolve the two §2 paint references in the ordinary drawing palette. Interpolate their resolved colors, never the palette slot numbers. At a point covered by a non-solid paint, sample both endpoint paints there. Interpolate premultiplied sRGB channels and alpha with the same eased fraction, treating no paint as transparent. The resulting paint overrides enabled fill, stroke and text colors of the targeted object. A disabled channel stays disabled. Ordinary object opacity and clipping still apply.

For reveal, measure geometric arc length in the path's own grid coordinates before the object transform. Walk each independently stroked path in drawing order, including closing segments. A move between subpaths contributes zero length. Clip the stroke to that prefix before applying its stroke style. Fills and other objects keep their normal rendering. The author supplies the full geometry and its static paints in the drawing.

## V1 fallback

After a reader admits the animation chunk under the existing §3.1.1 capability rules, an unsupported property MUST have no visual effect and MUST generate no notice, error indicator or unverified state by itself. Consume its counted pairs using the common TRACK grammar and resume at the next opcode. This applies to properties 9 and 10 and to other bounded unknown properties. Unsupported color leaves the object's authored paints intact. Unsupported reveal draws the entire stroke. Independently supported tracks on the same object still run at the requested time. Following drawing operations and chunks still render. An invalid count or unterminated varint that loses the boundary is subject to the framing rule in [ADR 0052](https://github.com/mattdrum/Scribe/pull/143).

Alpha readers use the static fallback for both reservations. Animated rendering of these properties follows the alpha.

## Conformance

The fixtures are complete CRC-framed streams. Every stream has an object containing a red rectangle and a blue two-segment stroke, followed by a separate green rectangle in the next drawing chunk. Expected frames use uncompressed RGB pixels in top-to-bottom, left-to-right order on a white 48 × 28 canvas. The checker builds the reference coverage directly on that grid and checks notices separately. [Shared vectors](../../conformance/freeze/animation-tracks.json)

| Card | Assertion |
|---|---|
| `color` | Custom COLORA and standard paint keys leave both static colors and the following rectangle intact. |
| `reveal` | A cyclic smoothstep track covers zero, an intermediate fraction and full length. Both segments stay fully visible at every sample. |
| `mixed` | The two reserved tracks sit between supported horizontal and vertical translation tracks on the same object. Both translations play. The following rectangle stays fixed. |
| `unassigned` | Property 255 with multi-byte signed deltas skips silently through the last key. The next chunk renders normally. |

Run the native core, packaged browser WASM and Python reference against the same seven ticks (0, 10, 30, 50, 90, 110, 120), covering every key, intermediate motion and cyclic playback. The checker uses Node, Pillow and the GdkPixbuf SVG loader.

```sh
cargo build --locked --manifest-path app/core/Cargo.toml --example render_cli
python conformance/freeze/check_animation_tracks.py app/core/target/debug/examples/render_cli app/web/scribe_core.wasm
```
