`srtm1_em86qe.npz` is a receiver-side *layer pack*: a 721 x 577 crop (36.12-36.28 N, 82.80-82.60 W, covering the fictional station in grid EM86qe) of the SRTM 1-arcsecond
tile N36W083 (NASA/NGA, public domain). SCRIBE messages never carry it; an `MLAYER` op just names "contours, 20 m" and the receiver draws them from
data like this. Build more packs with `tools/build_dem_crop.py`.
