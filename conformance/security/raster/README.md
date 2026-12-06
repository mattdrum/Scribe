# Static raster receive tests
Four ordinary 3 × 2 RGB image files are the same six fictional color swatches
encoded with Pillow's PNG, JPEG, WebP and AVIF writers (default settings).
No file is malformed or oversized. The budget-edge test lowers the test budget to
six and five decoded pixels instead of constructing an expensive input.
