# Raster baseline and decoder-resource screen

Research only; no new codec, cap, threshold, resource-counter rule, or decoder behavior is adopted. From the repository root with Python dependencies (Cairo or cairocffi as the Linux lab binding):

```sh
PYTHONPATH=scribe python research/phase3/raster/measure.py --trials 100
PYTHONPATH=scribe python research/phase3/raster/bounds.py --trials 100
```

## P3-RASTER-BASELINE

Three procedural fictional inputs, stock IMAGE plus independent D sibling, actual SCRIBE files. PNG level 9; JPEG/WebP/AVIF quality setting 85 (not perceptually matched); JPEG 4:4:4; WebP method 4. Pixel RMSE after candidate EXIF handling is not a perceptual metric. Candidate guard checks codec, announced dimensions and pixel count before conversion. Boundary cases include the exact 2 MP/1 MP and adjacent rectangle crossing each limit and side 2048/2049, plus unknown, mismatched and empty image controls. Stock strict rejects unsupported cap 128; stock best effort keeps both D chunks. The new Core ALT/placeholder and target-device color/orientation behavior are not implemented or qualified. The stock normal-profile renderer verified the good sibling's pixel.

| Fictional scene | PNG file B | JPEG | WebP | AVIF |
|---|---:|---:|---:|---:|
| Flat+alpha | 456 | Not comparable | 526 | 845 |
| Oriented synthetic photo | 35,981 | 6,558 | 5,162 | 7,103 |
| Gray ramp | 254 | 2,355 | 354 | 463 |

**Recommend bounded PNG as the baseline candidate; retain WebP as the sole optional photo candidate to investigate.** PNG was smaller and exact on the graphics controls; WebP saved 85.7% on one synthetic photo, but did not win graphics. Never require JPEG to preserve alpha. Before adopting a codec: use broader held-out, perceptually matched tests, platform availability and rights review, and old-viewer placeholder/ALT/color/alpha/orientation vectors. No codec is newly qualified.

## P3-BOUNDS

Reference-host only. 100 warm trials per workload, Cairo drawing at 800×480, fresh process per workload. Incremental RSS high-water after fixture construction vs after decode/render; p95 and max in the JSON. This is not a hard cap or e-ink/Android/Pi/web evidence.

| Workload | Decode p95 | Render p95 | Peak incremental RSS |
|---|---:|---:|---:|
| Normal 827 B | 1.19 ms | 2.53 ms | 2.1 MiB |
| Near raw ceiling 261,829 B | 238.62 ms | 10.25 ms | 6.6 MiB |
| 2 MP raster, 3,646 B | 3.42 ms | 22.46 ms | 38.3 MiB |

An external deadline terminated an intentionally idle Linux test child, and a process address-space cap refused an ordinary test allocation. Neither is a decoder incident replay or proof of native/browser isolation. **Keep 256 KiB/2 MP as test candidates only; use ≤1 MP as the candidate low-memory raster entry point, require independent hard memory accounting, and do not freeze a work/byte coefficient.** One 2 MP raster already exceeded the 32 MiB low-memory candidate increment on this host. Follow up with the actual deterministic meters, target-device cold/near-limit and WASM memory/worker contract before choosing limits.
