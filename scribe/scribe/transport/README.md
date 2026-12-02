# scribe.transport (PARTS)

Packetisation, erasure repair and progressive reception for SCRIBE messages on small-MTU lossy links (Meshtastic, MeshCore, APRS, AX.25, QR sequences).

```
python -m scribe.transport presets                       # MTU presets with sources
python -m scribe.transport split msg.sbrd -o parts --mtu meshtastic --repair 25%
python -m scribe.transport join parts --drop 2,5 -o out.sbrd --render out.png   # drop = demo loss; partial -> best-effort render
python -m scribe.transport airtime msg.sbrd --mtu meshtastic --repair 25%
python -m scribe.transport sim --trials 4000 --e2e 100  # writes results/SIM_REPORT.md, sim_results.json, delivery_vs_loss.png
python -m pytest -q scribe/transport/tests
```

* `TRANSPORT_SPEC.md`: wire format, FEC, repair rules, limits. `results/SIM_REPORT.md`: all simulation tables.
* `data/*.bin`: stream-form snapshots of the sample messages used by the simulation and tests.
* `results/partial_demo/`: a chunked map with 2 and 4 of 10 fragments lost, rendered with the missing-data banner.
