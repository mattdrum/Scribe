# Line-art library 17, recipe format v1

One UTF-8 JSON object in `<kind>-<name>.json` describes one catalogue kind of tier `recipe`. Run `python3 tools/build_lineart_library.py` at the repository root to generate the shipped JSON array. Its entries are in numeric kind order, with compact JSON separators and one trailing LF. Preserve member order within entries, including the order of `let`. REQLIB identifies this bundle by id 17, version 1 and the first four bytes of SHA-256 over the file bytes.

```json
{
  "v": 1, "kind": 128, "name": "Christmas lights", "tier": "recipe",
  "controls": {"PS": 6, "PP": 16},
  "ramps": {"wire": "wire_green"}, "cycles": {"cyc": "bulb"},
  "let": {"r": "P/2"},
  "carrier": [{"type": "sag", "ramp": "wire", "depth": "S*.22", "w": ".85*W"}],
  "units": [{"every": "S", "rot": "tangent", "layers": [
    {"shape": "circle", "x": 0, "y": "r", "r": "r", "fill": "cyc[2]"}
  ]}]
}
```

This example draws a simplified light. The three adjacent JSON source files contain the complete proof recipes. Fields after `controls` are optional. Expansion evaluates `ramps` and `let`, then draws `carrier`, `units` and `carrier_top`, in that order. Arrays preserve painter's order. `detours` modifies a rope carrier.

## Values and expressions

Distances are local grid units. Screen axes point right and down. Evaluate numeric operations in binary64 in expression order, without fused multiply-add. Keep the seed and lattice indices as integers for stream selection. Width and explicit PS, PP and GAP reach the engine in grid units after dividing the wire values by two. Recipe control defaults are already in grid units. `W` is stroke width, `P` is PS (default 1), `S` is PP (default 1) and `GAP` is GAP (default 1). `SD` is the integer seed and defaults to zero. `KIND` is the entry kind id. The legacy geometry spacing applies when the row omits PP. Marker size uses the ordinary marker rules independently.

An expression is a JSON number, a literal colour string (`#rrggbb` or `#rrggbbaa`), or a string containing the following grammar. Whitespace is insignificant between tokens.

```text
sum     = product (("+" | "-") product)*
product = unary (("*" | "/") unary)*
unary   = ("+" | "-") unary | power
power   = primary ["**" unary]
primary = number | quoted-colour | name | name "[" sum "]" | "(" sum ")"
        | function "(" sum ("," sum)* ")"
```

A colour literal used inside an expression has single or double quotes around its hex value. Names refer to the environment. Each `let` sees preceding bindings. Within a unit, `k` is its signed absolute lattice index and `j` is its first seeded draw scaled to [-1, 1). The names `r1` through `r4` give the first four draws in [0, 1), including the unscaled first draw. Indexing takes an integral slot from 0 through 4 on a ramp. Arithmetic takes finite numbers. Calls evaluate arguments left to right. Unknown names, other syntax, invalid arity, division by zero and nonfinite results fail the entry.

| Call | Result |
| --- | --- |
| `abs(x)`, `min(x,...)`, `max(x,...)`, `sqrt(x)` | Absolute value, minimum, maximum, nonnegative square root |
| `sin(x)`, `cos(x)` | Radians. Divide by binary64 τ, then use the interpolated Q15 sin1024 table in linegeom. Add ¼ turn for cosine. |
| `round(x)` | Nearest integer, ties to even |
| `floor(x)`, `mod(x,y)` | Floor and Euclidean remainder of integral x with positive integral divisor y |
| `sel(x,a,b)` | Select a for x < 0, otherwise b |
| `mix(a,b,t)` | For each RGB8 channel round `a+(b-a)*t` to nearest, ties to even, and clamp to 0…255. Result is opaque. |
| `alpha(c,a)` | Keep RGB, replace alpha by `floor(clamp(a,0,1)*255+.5)` |
| `rand(seed,kind,index,n)` | Draw n (1…256) in [0,1) from the ordinary unit stream for the three integer arguments |
| `noise(seed,kind,x,wavelength)` | Seeded one-dimensional value noise. Set u=x/wavelength, i=floor(u), f=u−i, then f=f*f*(3−2*f). With a=2*rand(seed,kind,i,1)−1 and b=2*rand(seed,kind,i+1,1)−1, return a*(1−f)+b*f. Wavelength must be positive. |

For `x**y`, decompose abs(y) into its integer part and exact binary fraction. Start the accumulator at one. For fractional bits from ½ downward, repeatedly square-root x and multiply the accumulator by that root for each set bit. Then use exponentiation by squaring on the original x for the integer part, multiplying the accumulator for each set bit from least to most significant. Take the reciprocal for negative y. The operation uses multiplies and square roots; a fractional exponent on a negative base fails. A single expression permits up to 4096 characters and 256 Python-expression AST nodes including operator and load nodes.

## Materials and paints

A named material contains five RGB8 slots in order of outline, shade, base, light and specular. A ramp binding names a material, or uses an object with `lib` and optional `accent`. A cycle binding names an ordered list of base colours or named materials. It can also use an object with `lib` and an optional `index` expression (default k). Reduce the integral index modulo the list length (Euclidean remainder), then derive a ramp for a base colour or use the named material’s slots.

| Material | Outline | Shade | Base | Light | Specular |
| --- | --- | --- | --- | --- | --- |
| bamboo | #43541a | #7d9232 | #adc455 | #d3e48a | #f0f7c4 |
| stone | #3c3a36 | #6a665f | #938e85 | #b7b2a8 | #dedad2 |
| dirt | #5a4326 | #8a6a3c | #b99461 | #d6b987 | #efdcb4 |
| cactus | #1f4a32 | #2f6b46 | #46905b | #78b985 | #c4e6c6 |
| sea | #0e3b5c | #1c6a94 | #2f94c0 | #6cc3e3 | #d6f3fb |
| quilt | #3a2a52 | #614589 | #8a63c4 | #b39ad9 | #e8e0f3 |
| wire_green | #173a1c | #235a2b | #2f7a3a | #4a9a55 | #9fd3a6 |
| brick | #4f2119 | #86402e | #b4573f | #cf7656 | #eba98b |
| mortar | #6e6860 | #a39d92 | #c9c3b8 | #e1ddd3 | #f4f1ea |
| rope | #5a3f1c | #8d6a38 | #c19a5b | #e1c488 | #f6e8c3 |
| dark | #101216 | #23262d | #3a3e47 | #5b6070 | #9097a3 |
| ginger | #5c3414 | #8e4f1f | #b8742e | #d99a52 | #f1c58a |
| paper | #9a9690 | #cfcbc2 | #f1eee6 | #fbfaf6 | #ffffff |
| green | #1e4a22 | #2f6e36 | #3f8a45 | #69b06c | #b5dcb3 |
| leaf | #1d5a24 | #2f8334 | #4aa447 | #7cc765 | #c4eea6 |
| ice | #3a78a6 | #78b4dc | #b2dbf2 | #dcf0fb | #ffffff |
| mud | #3a2f26 | #5a4a3c | #7a6552 | #9a8670 | #bca98f |
| wood | #5a3a1c | #8f6234 | #c39560 | #dfba8a | #f3dcb8 |
| gold | #7a5a08 | #b8870d | #e0ad1e | #f4cf5c | #fff3bd |
| silver | #4d565f | #8a949e | #c3cad1 | #e8ecef | #ffffff |
| copper | #5e3212 | #99561f | #c47a35 | #e6a869 | #fde6c4 |
| heart_red | #571212 | #921d1d | #d02a2a | #e07575 | #f6d4d4 |
| star_gold | #614d00 | #a28100 | #e8b800 | #f0d159 | #faf1cc |
| ribbon_pink | #5e243c | #9d3c64 | #e0568f | #eb91b6 | #f9dde9 |
| steel | #2f343b | #5f6670 | #8f97a2 | #c3c9d1 | #ffffff |
| popcorn | #b99a52 | #e3cf93 | #f6ecc6 | #fffaea | #ffffff |
| bark | #3a2514 | #5d3d22 | #7d5632 | #a37a4c | #cba579 |
| grass | #2d6a2c | #468c3f | #6aae56 | #8fcb74 | #c6ecaa |
| bill | #2a4a2c | #4d7a4f | #86ad7e | #bcd5ae | #e9f2dc |
| cloud | #8aa0b8 | #bccbdd | #e6eef7 | #f8fbff | #ffffff |
| candy_red | #5b1012 | #971f1f | #d8262c | #e57376 | #f7d4d5 |

| Cycle | Entries in order |
| --- | --- |
| flag | #d02a2a, #f2c200, #2a6fd6, #2e9e44, #e0568f |
| paper | #e0302a, #2e9e44, #f2c200, #2a6fd6 |
| candy | #e0302a, #2a8fd6, #f2c200, #2e9e44, #e0568f |
| coin | gold, silver, copper |
| bulb | #e0302a, #f2c200, #2e9e44, #2a6fd6, #e0701c |
| petal | #e0568f, #f2c200, #b06ad8, #f28c28, #e0302a |
| party | #e0302a, #2a6fd6, #f2c200, #2e9e44, #e0568f, #7b2fa0 |
| fish | #3d7fbf, #f29e4c, #4fae8a, #d9625c |
| gem | #d0203c, #2a5fd6, #1f9a5a, #8a3fc0, #f0b020, #cfe6f5 |
| shell | #f2b8b0, #f0e2c6, #f29a52, #d9b7e0 |
| autumn | #c8321e, #e8821c, #e0b422, #9a5a22, #b83a1e |
| note | #1b1f2a, #6a2c91, #1b1f2a, #b0306a |
| fletch | #d02a2a, #2a6fd6, #f2c200, #2e9e44 |
| feather | #f4efe6, #a8744a, #3d87c4, #c43a3a, #4a4a52 |
| pebble | #8d8a84, #a89c8a, #6f7580, #b4a58e, #7c6f64, #9ba3a5 |

For a derived ramp, mix the base toward black by .58 and .30, use the base itself, then mix toward white by .35 and .80. An accent derives its ramp from the authored stroke RGB in colour mode, otherwise from the material base. Natural slots accept theme overrides named `material.role` or `cycle.index.role`, with zero-based cycle indices. CM toggles the catalogue default. In mono, resolve each resulting RGB (including each gradient stop) with the v02-12 §6.2 item 8 luminance rule against the line colour. Preserve its alpha, multiplying by layer opacity and the resolved stroke alpha.

Layers can have a colour expression for fill or stroke. Fill also accepts exactly one of these gradient objects. All coordinates use the current frame. Stops are ordered `[offset, colour-expression]` pairs in the range 0…1.

- `{"linear":{"p0":[x,y],"p1":[x,y],"stops":[...]}}` uses a linear gradient from p0 to p1.
- `{"radial":{"c":[x,y],"r":radius,"f":[x,y],"stops":[...]}}` interpolates from the zero-radius focal circle to the circle (c,r). The focus defaults to c.
- `{"across":{"stops":[...]}}` uses a linear gradient from the first to the second edge of the warped cell, sampled at the cell's longitudinal midpoint.

## Units, groups and shapes

Each unit declaration repeats at `every` (expression, default S). Rigid placement defaults to `space: rigid` and `rot: tangent`. Use the derivative at the anchor for local +x and its right normal for +y. Optional `shift` moves the anchor along the spine and `offset` moves the origin along its right normal. Evaluate both in the unit environment after checking the original lattice position against the insets. Clamp the shifted distance on an open spine and wrap it on a ring. With `rot: fixed` the unit axes align with the document grid. Rigid units also expose the original lattice distance `s`, the full spine length `L` and the placement `period` after ring fitting. `next_visible` is 1 if lattice index k+1 is in the visible interval, or on a fitted ring with no insets, and 0 otherwise.

A unit may declare a `let` object, evaluated after its cycle bindings and before evaluating its placement adjustments or layers. A group may declare a `let` object alongside `group` and `layers`. Its values scope over the children. A group with `sort: true` evaluates each child's numeric `order` (default 0) in this environment and draws children in ascending order, preserving declaration order for ties.
Apply the unit frame, nested group transforms and then the document transform to geometry and paints. A group is `{"group":{"translate":[x,y],"rotate":degrees,"scale":[sx,sy]},"layers":[...]}`. All transforms are optional. Scale first, then rotate, then translate. Use the Q15 table with degrees/360 for rotation. A group with `rot: fixed` retains its translated origin and resets the inherited axes to the document grid before applying its own scale and angle. Use the engine's ordinary affine stroke-width scale for transformed strokes. In rigid units, a group transform with `shift` or `offset` starts a new tangent frame on the spine at the original unit anchor plus shift, displaced by offset along the right normal. Both fields default to zero. Apply the group's own translate, rotate, scale and fixed-axis rule to that frame.

Use linegeom arc-length placement with centering enabled. For open length L and period p, let n = max(1, floor(L/p)). The origin is (L − (n−1)p)/2. Rings fit p to an integral count unless NOFIT is set, and start half a fitted period from the seam. Apply closed reverse and start before placement. Add PH/256 periods and the wire motion displacement (frame time floored to 1/30 s, signed speed in eighths, catalogue motion unit, AC and TRACK 9 as in linegeom). Enumerate all visible lattice indices including negative ones. Reduce motion by the period for locating positions and retain the quotient when assigning k. Each open subpath starts its own lattice. Insets restrict the drawn interval in the original path's distance domain.

Entry lets, carriers and unit declarations also see `L` (spine length), `mv` (motion displacement), `phase` (PH/256), `period` (the fitted S period), and `origin` (the centred k=0 position for that period, including phase and motion). In rigid unit bindings and layers, `period` is the fitted period for that unit's `every`.

Rigid units can use a `rows` expression (default 1, integral, 1…1000). Paint rows in ascending order. In each row, `row` is its zero-based index. The unit's optional `phase` expression adds a fraction of its fitted period to ordinary placement. Each row starts its own lattice and uses the same (SD, kind, k) stream. Use explicit `rand` indices for independent row variation.

Two additional rigid placement forms use explicit distances. Both set `next_visible` to zero and use the ordinary unit frame, bindings and per-path unit budget.

- `at` places one unit at the specified distance with k=0 when its anchor is inside the visible interval.
- `advance` lays down a sequence starting at `from` (default 0) with k=0. While s < `until` (default L), evaluate the unit bindings and its strictly positive `advance`. Paint units whose interval [s, s+advance] intersects the visible interval. Add advance to s and increment k. Rows restart at their own `from`. All visited units count toward the budget. For both forms, expressions can explicitly include phase and motion displacement.

A warp declaration uses `space: warp`, positive integer `rows`, distances `d0,d1`, odd-row phase fraction `stagger`, and expression `gap`. Row i has height h=(d1−d0)/rows and offsets top=d0+i*h+gap/2, bottom=top+h−gap. For lattice origin s=(k+PH/256+odd_stagger)*p+mv, clip [s+gap/2,s+p−gap/2] to the visible spine interval. Skip cells shorter than .6 or rows with h ≤ gap. Rows run from d0 to d1. Within each row cells run in travel order. Clip rails using linegeom's offset joins and trims. A rigid unit uses stream (SD,kind,k), a cell uses (SD,kind,k*rows+i). Use §6.2 item 7 xorshift32, three warm-up advances, then a new advance for each draw divided by 2³². Always reserve the first draw for j. Speckle draws still start at the second draw, independently of reads of r1 through r4.

A group or layer can have a numeric `when` expression. Skip it entirely if the expression is zero.

A layer has `shape`, its geometry, optional `fill` and `stroke`, stroke width `w` (default 1), opacity `alpha` (default 1, clamped to 0…1) and packed `cap` (CAPJOIN, default 1 on line/polyline, otherwise 5). Missing fill and stroke are transparent. A layer paints fill, then stroke. Shapes take these fields.

| Shape | Geometry |
| --- | --- |
| circle, ellipse | Centre x,y and radius r, or radii rx,ry |
| rect | Top left x,y, width w2, height h, optional corner radius r (default 0) |
| line, polyline | x1,y1,x2,y2 or ordered pts of [x,y]. Stroke only. |
| path | Ordered path commands `["M",x,y]`, `["L",x,y]`, `["C",x1,y1,x2,y2,x,y]`, `["Z"]`. Begin with M. |
| spine_line | Ordered triples `[a,x,y]`. For each, take the tangent frame at original anchor plus a and convert its local point (x,y) to a spine point. Clamp on open spines and wrap on rings. Stroke the resulting polyline at the document transform. Rigid units only. |
| rail | Spine-relative stroke with the fields of the stroke carrier below. Starts and ends are distances relative to the original lattice anchor. Unit frame and group transforms do not affect its geometry. Rigid units only. |
| cell | Closed contour along top offset from clipped a to b, then the bottom offset in reverse |
| cell_edge | Butt-ended stroke at top+d from a+in to b−in |
| speckle | n circles of radius r. For each, consume two more draws from the cell stream, lerping first between a,b and then between top,bottom. |

## Carriers and the overhand detour

`carrier` and `carrier_top` use the same primitives. Each carrier evaluates controls and lets in the base environment.

- **stroke** follows an offset curve with required `d` and `stroke`, optional `w` (default 1), `cap` (default 4), `alpha` (default 1) and positive `step` (default 8). The optional `start` and `end` default to 0 and the full spine length. A rigid rail adds its original lattice distance to both boundaries. Clip the interval to the visible spine, splitting it at wrapped seams on rings. Skip inverted or empty intervals and nonpositive widths. For each offset evaluation, `t` is unwrapped spine distance and `u` is the fraction of the original unclipped interval. An optional ordered `sample` object binds expressions in this environment before evaluating `d`. Its names are local to that sample. On smooth spines fit the resulting offset curve with Hermite fitting using secants at ±.001 clamped to the clipped span and a maximum initial step of `step`. On corners use the ordinary offset curve with joins for the clipped section. Paint at the document transform.
- **band** fills between offsets `d0,d1` with `fill` and optional `alpha` (default 1). **edges** strokes each offset in array `d` with `stroke` and width `w`, butt caps.
- **ribbon** fills between two variable offsets `d0` and `d1`. For each edge evaluate the offset at arc distance `t` and map through the spine with the same corner correction as the overhand detour. Fit each edge over the visible interval with the stroke primitive’s secants and positive maximum initial `step`. Connect the end of the first edge to the end of the second, follow the second edge in reverse and close the contour. For the fill, `gradient: [a,b]` gives the two right offsets of a linear gradient at the visible interval’s longitudinal midpoint. Use the ordered `stops` array and paint at the document transform.
- **stripe** repeats a diagonal strip from offset `d0` to `d1` with longitudinal run `dx`, perpendicular width `w`, `fill` and optional `alpha` (default 1). Period comes from `every` with ordinary ring fitting. Starts lie at (k+PH/256)*period+mv+shift, where `shift` defaults to 0. Construct each strip as a quadrilateral in distance/offset space with vertices (a−h,d0), (a+h,d0), (a+dx+h,d1), (a+dx−h,d1), where h=w*sqrt(1+(dx/(d1−d0))²)/2. Skip coincident offsets and nonpositive widths or periods. Enumerate starts through the visible interval expanded by abs(dx)+h on both sides. Clip the quadrilateral to the visible distance interval. Map the edges through the spine's tangent normals with the same corner correction as the overhand detour. Fit each edge in linear parameter 0…1 with the stroke primitive's secants and maximum initial parameter step min(1,8/max(8,abs(edge's longitudinal run))). Fill the closed contour at the document transform.
- **sag** uses the rigid S lattice as supports. Within a support span [a,b], u=(s−a)/(b−a) and the right offset is depth*4*u*(1−u). Open end stubs have offset zero. Wrap the support span at a closed seam. Draw `ramp[1]` at width `w`, then `ramp[3]` at another −.25*w offset, width .3*w, opacity .7. Use round ends.
- **rope3** takes material `ramp`, overall width `w` and strand `pitch`. Strand width sw=w/1.85, amplitude A=(w−sw)/2. An optional `amplitude` expression sets A independently of w. An optional `phase` fraction (default 0) adds phase*pitch to the strand motion displacement. For j=0,1,2 use phase q=(s−mv)/pitch+j/3 turns and offset A*sin_turn(q). Split at q=¼+k/2. Paint the back half cycles first, then the front (positive midpoint cosine), in strand order. Fit the stack to the local curve and keep the strand phase across redraws.
- Stroke the strand outline at sw, then six round-ended layers at t=i/5 (i=0…5). Inner width iw=sw−2*max(.25,.1*sw). Each layer has width max(.05,iw*(1−.84*t)) and offset −.31*(iw−width) from the strand. Interpolate through shade, base, light, specular at 3*t. On front spans [a,b], add grooves starting a+.6*g, step g=sw/2, while s<b−.3*g. For slope v=A*τ/pitch*cos_turn(q) and delta=.9*g/sqrt(1+v*v), join the two spine-offset points (s±v*delta, A*sin_turn(q)±delta) using outline at width .26, butt ends and .5 opacity.

For reproducible strand vertices, share an arc-distance sample list across all seven layers of each half cycle. First bisect the clipped span. On each half compare the actual midpoint to the midpoint of the endpoint chord, both on the strand centre and at the last highlight's offset. Bisect left-first while either Euclidean error exceeds half of min(.05, .2/zoom), up to 18 further splits. Emit the left endpoint once, then each accepted right endpoint. Draw each layer as a polyline through its own offset at these arc distances. Reduce mv modulo pitch before evaluating strand phases.

A rope accepts one optional `{"curve":"overhand","size":H,"every":p,"alternate":true}` in the entry's `detours`. At each centred p anchor splice a three-piece local curve into the carrier. An open knot requires its whole chord to fit strictly inside the endpoints. Mirror local y at odd k when alternate is true. Overlapping knot chords are joined by returning along the spine. On a ring begin at the first knot's entry tail and join the final exit to it.

Use radians for the following definition of the local body. Let B(t)=(−(H/2.6)*(sin(t)+2*sin(2*t)), (H/2.6)*.62*(cos(t)−2*cos(2*t))). Subtract B(1.445).y from its y component to obtain C(t). Let a=1.445+.30, b=1.445+τ−.30, A=2.05*H and h=.55*A. Use D(t)=unit(C(t+.0001)−C(t−.0001)).

| Local u | Curve |
| --- | --- |
| 0…1 | Cubic through controls (−A,0), (−A+h,0), C(a)−h*D(a), C(a) |
| 1…2 | C(a+(u−1)*(τ−.60)) |
| 2…3 | Cubic through controls C(b), C(b)+h*D(b), (A−h,0), (A,0), parameter u−2 |

Map local (x,y) to (anchor+x,flip*y) in spine-distance/right-offset coordinates. At cornered spines interpolate the two endpoint miter-normal corrections over each incident cubic's arc length. Fit each u interval with linegeom Hermite fitting, initial parameter step ≤.5, zoom at least 5. Connecting tails start with arc-distance step ≤12. Slopes use a ±.001 secant clamped to the interval. The composite has its own true arc-length table.

For knot crossing redraws, measure the local curve's cumulative chord length at u=i/100 for i=0…300. Add the composite arc distance at the knot entry to these distances. Knot end uses sample 300. Over-crossings use samples 80,111,148,185 in order. First paint radial black contact shadows (alpha 64→0), radius 1.1*H, centred at the knot's arc midpoint offset −flip*.55*H and translated by (.4,.6). Paint the complete rope. At each over-crossing e stroke a black .30-alpha shadow of width w+1 for e±1.15*w clipped to the knot. Redraw the rope stack on e±w clipped to the knot extended by one grid unit at either end and to the composite spine.

## Receiver behaviour and conformance

Stage the whole selected shape, including its subpaths, before painting. A missing entry, unsupported v, unreadable entry or failed evaluation draws the ordinary stroke at its authored width and colour, with the usual markers, and reports a library-17 mismatch. A differing REQLIB hash reports the ordinary library notice. Usable local entries still draw. Unknown kind ids follow the catalogue's ordinary fallback. Geometry and animation retain the linegeom picture and path budgets.

Use `python3 tools/check_recipes.py 128 130 131` for both proof spines. It compares decoded raster artwork against the independent hand-coded reference on a 300 × 110 white canvas. A pixel differs when the sum of absolute RGB8 differences exceeds 24. Each spine must have less than 2% differing pixels unless the checker names a documented exception. Expression known answers and fallback cases are in `scribe/tests/test_recipes.py`.
