# Dimensioned models: sources and calculations

The three dimensioned models (`model_yagi`, `model_tower`, `model_ground_plane`) use real designs. Model units
are millimetres (yagi, ground plane) and 1/16 inch (tower). Every number in a dimension line is *measured by the
receiver* from the model geometry; nothing in the file stores the value.

## model_yagi: DK7ZB 3-element 2 m Yagi, 50 ohm version

Source: Martin Steyer, DK7ZB, "3-Element-50Ohm-Yagi for 144-146 MHz", boom length 60 cm,
<http://dk7zb.darc.de/2m_veryshort/3ele_28.htm>. Elements are mounted insulated above the boom (polyamide clamps).

| element | position on boom | length, 6 mm elements |
|---|---:|---:|
| reflector | 0 mm | 1034 mm |
| radiator (dipole, centre gap 12 mm in the model) | 350 mm | 988 mm |
| director | 600 mm | 884 mm |

Spacings 350 mm and 250 mm, 600 mm between reflector and director. The model puts a 20 x 20 mm square aluminium
boom of 650 mm under them (DK7ZB suggests 15 or 20 mm square, about 65 cm long). The radiator is drawn as two halves
with a 12 mm feed gap, so the 988 mm tip-to-tip length includes the gap.

Published performance (DK7ZB theory page for the 50 ohm type, 6 mm elements, 0.3 lambda boom): gain 5.0 dBd,
front-to-rear (V/R) 20 dB, SWR below 1.5 over 6.7 % bandwidth.

Check: `tools/antenna_calcs/yagi_nec.py` models the same wires in NEC2 (free space, boom ignored, 31 segments per
element, 3 mm element radius). Result at 145.0 MHz: feed impedance 49.8 - j0.0 ohm (SWR 1.00 in 50 ohm), gain
7.13 dBi = 4.98 dBd, F/B 19.3 dB, 3 dB beamwidth 67 degrees (E-plane) by 119 degrees (H-plane). Across
144 to 146 MHz the SWR stays below 1.08 and the gain is 4.97 to 5.01 dBd. The parameter table in the sample uses
145.0 MHz, 5.0 dBd, F/B 19 dB, 50 ohm, 6 mm. The tolerance of "+-1 mm" on the element lengths is a builder's cutting
tolerance chosen for the sample (to show the tolerance field); it is not part of DK7ZB's table.

## model_tower: ROHN 25G, four 10 ft sections

Source: ROHN 25G data sheet (ROHN Products), "Built on an 11 1/4 in equilateral triangle design", 10 ft standard
section, 1 1/4 in O.D. tubular legs, 5/16 in solid round steel bracing, hot-dip galvanized after fabrication; section
weight 40 lb (18.2 kg) per the dealer listing. Older catalogues give a 12 1/2 in face for the same tower; the model uses the
current 11 1/4 in leg centre-to-centre spacing. <https://rohnnet.com/> (25G guyed tower sheet), GME Supply "Rohn 25G Mid
Section" (leg 1.250 in, centre-to-centre leg spacing 11.250 in, cross member 0.313 in).

Model: 4 sections = 40 ft (12.19 m), legs at the corners of an 11.25 in triangle, zig-zag bracing drawn as six
diagonals per face per section (the real bracing pattern differs; only the sizes are data-sheet values), a 2.25 in O.D.
mast stub 18 in long as on the data sheet's top-section drawing. The plan detail is a one-foot slice.

## model_ground_plane: 2 m quarter-wave vertical

Rule of thumb: radiator length (ft) = 234 / f(MHz) (ARRL Antenna Book) = 491.9 mm at 145 MHz; free-space lambda/4 =
516.9 mm. The sample uses the NEC2-resonant length instead: `tools/antenna_calcs/gp_nec.py` bisects the radiator length
for zero reactance with four radials 5 % longer than the radiator, drooping 45 degrees, 4 mm rods, 20 mm hub, free space:

* resonant radiator 477.6 mm (rounded to 478 mm), radials 502 mm (1.05 x), 45 degrees below horizontal
* feed impedance 39.1 + j0.3 ohm, SWR 1.28 in 50 ohm at 145.0 MHz (1.32 at 144, 1.26 at 146 MHz)
* peak gain 3.30 dBi at the horizon (free space, vertical polarisation)

The radiator is shown also in wavelengths (0.231 lambda at 145 MHz) to show the lambda unit.

## Reproduce

    pip install PyNEC numpy
    python tools/antenna_calcs/yagi_nec.py
    python tools/antenna_calcs/gp_nec.py
    python samples/gallery/build.py model_yagi model_tower model_ground_plane
    python samples/gallery/build.py --readme model_yagi model_tower model_ground_plane
