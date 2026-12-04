"""Crop a small DEM layer pack from an SRTM 1-arcsecond .hgt tile (public domain, NASA/NGA).

  python tools/build_dem_crop.py refs/dem/N36W083.hgt  layers/dem/srtm1_em86qe.npz  36.12 36.28 -82.80 -82.60

The result is a *receiver-side layer pack*: SCRIBE streams only ever reference the layer ("contours,
20 m"); the receiver draws it from data like this (SPEC 15.10). int16 metres, rows north to south."""
import sys
from pathlib import Path

import numpy as np

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
la0, la1, lo0, lo1 = (float(v) for v in sys.argv[3:7])
name = src.stem                                      # e.g. N36W083
tlat = int(name[1:3]) * (1 if name[0] == "N" else -1)
tlon = int(name[4:7]) * (1 if name[3] == "E" else -1)
n = 3601
z = np.fromfile(src, ">i2").reshape(n, n).astype(np.int16)
step = 1.0 / (n - 1)                                  # 1 arcsecond
r0, r1 = int(round((tlat + 1 - la1) / step)), int(round((tlat + 1 - la0) / step))
c0, c1 = int(round((lo0 - tlon) / step)), int(round((lo1 - tlon) / step))
crop = z[r0:r1 + 1, c0:c1 + 1].copy()
crop[crop < -1000] = 0                                # SRTM voids
np.savez_compressed(dst, z=crop, lat_n=tlat + 1 - r0 * step, lon_w=tlon + c0 * step, step=step,
                    source="SRTM 1-arcsec (NASA/NGA, public domain), tile " + name)
print(dst, crop.shape, crop.min(), crop.max(), dst.stat().st_size, "bytes")
