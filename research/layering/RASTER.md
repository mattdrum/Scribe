# Phase 1c raster feasibility spot check

**Recommendation:** make faithful raster rendering **Standard**, not mandatory Core, pending representative corpus and reference-device gates. Core must still present a bounded inert image placeholder with dimensions and encoded length if readily obtainable, plus ALT when present. Without ALT it cannot describe the picture. This does not change any existing IMAGE bytes or codec IDs. If mandatory Core raster is chosen later, start with a narrowly bounded still PNG subset (8-bit or lower grayscale/indexed, RGB/RGBA, no animation; resolve color/alpha/interlace policy and feature probes), not four decoder stacks.

Primary format references: [W3C PNG](https://www.w3.org/TR/png-3/), [WebP bitstream](https://developers.google.com/speed/webp/docs/webp_lossless_bitstream_specification), [ITU-T T.81 JPEG](https://www.itu.int/rec/T-REC-T.81), [AOM AVIF](https://aomediacodec.github.io/av1-avif/v1.2.0.html). Codec availability in our Pillow build is not licensing or patent clearance; review every deployed decoder/license/profile before approval.

## Measured smoke comparison

Single Linux x86-64 cloud executor (AMD EPYC 9V74), Python 3.12.16, Pillow 13.0.0, linked WebP 1.6.0, AVIF 1.4.2, libjpeg-turbo 3.2.0 and zlib 1.3.1 API. No desktop viewer, e-ink, Pi, Android or WASM measurement; **reference-device gate remains OPEN**. 4 warm-up and 100 timed decodes per case, including in-memory open/load and RGBA byte extraction, no render/scale or network. Synthetic 320×200 scenes generated below; PNG is RGB(A), not tuned palette PNG. Reported RMSE is visible RGBA byte RMSE excluding RGB only where both alpha bytes are zero. Lossy settings are not calibrated to matched visual quality. JPEG was not used for transparent art. Sizes are the codec payload alone.

| Synthetic scene | Codec | B | Decode median ms | p95 ms | RMSE | Exact visible bytes |
|---|---|---:|---:|---:|---:|---|
| flat-card | PNG | 2095 | 0.573 | 0.712 | 0.000 | True |
| flat-card | WEBP | 754 | 0.251 | 0.317 | 0.000 | True |
| flat-card | AVIF | 1064 | 1.142 | 2.154 | 1.266 | False |
| flat-card | JPEG | 5847 | 0.265 | 0.393 | 2.037 | False |
| alpha-emblem | PNG | 1283 | 0.470 | 0.600 | 0.000 | True |
| alpha-emblem | WEBP | 722 | 0.183 | 0.258 | 0.000 | True |
| alpha-emblem | AVIF | 1808 | 1.884 | 3.384 | 0.768 | False |
| gradient-grain | PNG | 90856 | 1.074 | 1.291 | 0.000 | True |
| gradient-grain | WEBP | 56788 | 0.888 | 1.091 | 0.000 | True |
| gradient-grain | AVIF | 5914 | 1.554 | 2.031 | 3.516 | False |
| gradient-grain | JPEG | 7795 | 0.335 | 0.476 | 3.672 | False |

The dimensional lower bound for an 8-bit RGBA destination alone is `width×height×4`: 256,000 B here; a 2 MP image consumes about 8 MB before decoder working storage, color transforms, scratch, and destination allocation. This is **not measured peak memory**. For freeze require an encoded input ceiling, dimensions/product validation before full allocation, pixel format/metadata/profile limits, measured peak memory and wall time, and unknown/unsupported codec fallback. Preserve received bytes without activating media metadata or using remote links. Opaque types cannot be recovered by a generic typed field renderer without bits describing their presentation.

Treat this as directional: lossless WebP beat unquantized optimized PNG on all three samples, but the strongest result does not establish a measured device-budget pass or justify adding an obligatory codec. Both illustration/diagram samples should prefer semantic geometry when inputs are known; raster remains suitable when the source is inherently a bitmap.

## Reproduce

Run under a separate optional Pillow environment with all four codec features present. The main prototype remains standard-library-only.

```python
from io import BytesIO
from math import hypot, sqrt
from random import Random
from statistics import median
from time import perf_counter_ns
from PIL import Image, ImageDraw, features

def images():
    card = Image.new("RGB", (320, 200), "#eaf1f6")
    d = ImageDraw.Draw(card)
    d.rectangle((8, 8, 310, 190), outline="#101820", width=3)
    d.text((20, 18), "N0SIM / EXERCISE ONLY", fill="#101820")
    for i in range(8):
        d.rectangle((20 + i * 33, 167 - i * 12, 42 + i * 33, 167), fill="#4789a4")
    emblem = Image.new("RGBA", (320, 200))
    d = ImageDraw.Draw(emblem)
    d.ellipse((47, 17, 271, 178), fill=(70, 120, 165, 225))
    d.polygon(((65, 140), (160, 49), (224, 139)), fill=(230, 180, 86, 240))
    d.rectangle((100, 144, 218, 154), fill=(20, 33, 46, 255))
    rng = Random(1729)
    photo = Image.new("RGB", (320, 200))
    photo.putdata([tuple(int(max(0, min(255, v + noise))) for v in
                        (220-r*.48, 180-r*.34+x/12, 107-r*.18+y/8))
                   for y in range(200) for x in range(320)
                   for r in [hypot(x-90,y-120)] for noise in [rng.gauss(0,5)]])
    return {"flat-card": card, "alpha-emblem": emblem, "gradient-grain": photo}

def run():
    print("Codec versions", {x: features.version(x) for x in ("zlib","jpg","webp","avif")})
    print("sample codec bytes median_ms p95_ms rmse_bytes exact_visible")
    for key, src in images().items():
        expected = src.convert("RGBA").tobytes()
        settings = [
            ("PNG", {"optimize": True}),
            ("WEBP", {"lossless": True, "method": 6, "exact": True}),
            ("AVIF", {"quality": 65, "subsampling": "4:4:4", "max_threads": 1}),
        ]
        if src.mode == "RGB":
            settings += [("JPEG", {"quality": 80, "optimize": True, "progressive": False,
                                    "subsampling": 0})]
        for name, args in settings:
            sink = BytesIO()
            src.save(sink, name, **args)
            data = sink.getvalue()
            def decode():
                with Image.open(BytesIO(data)) as p:
                    p.load()
                    return p.convert("RGBA").tobytes()
            trybytes = decode()
            compare = [(a,b) for i,(a,b) in enumerate(zip(expected, trybytes))
                       if i%4==3 or expected[i//4*4+3] or trybytes[i//4*4+3]]
            ms = []
            for _ in range(4): decode()
            for _ in range(100):
                t = perf_counter_ns()
                decode()
                ms.append((perf_counter_ns()-t)/1000000)
            rms = sqrt(sum((a-b)**2 for a,b in compare) / len(compare))
            print(key, name, len(data), f"{median(ms):.3f}", f"{sorted(ms)[94]:.3f}",
                  f"{rms:.3f}", rms == 0)

if __name__ == "__main__":
    run()
```
