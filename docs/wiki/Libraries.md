# Libraries

Part of the [[Home|SCRIBE 1.0 draft]]. [[Opcodes]] [[Schematics]] [[Maps]]

## 6. Standard tables (pre-installed)

**Fonts** (Hershey, public domain): 0 futural, 1 futuram (bold), 2 rowmans, 3 rowmand,
4 rowmant, 5 timesr, 6 timesrb, 7 timesi, 8 timesib, 9 scripts, 10 scriptc, 11 cursive,
12 gothiceng, 13 greek, 14 cyrillic, 15 markers, 16 meteorology, 17 symbolic, 18 japanese,
19 music. The glyph advance is the Hershey `right-left` width.

**Symbols** (ids 128+): 128 tower, 129 yagi, 130 dipole, 131 radio, 132 star, 133 arrow,
134 house, 135 tent, 136 tree, 137 bolt, 138 check, 139 warning, 140 globe, 141 sun,
142 cloud, 143 mic. Each is drawn in a 64×64 box centred on (0,0). Their
definitions are themselves SCRIBE op lists (`scribe/stdlib.py`).

Hashes are the first 4 bytes of SHA-256 over the canonical bytes defined in
`scribe.libs` (8 bytes would not fit the `h4` field; the stream header carries
only the first 2). They detect a mismatch. They are not an authentication code.

## B.1 Registry

| id | name | version | range | in set 1 | hash4 |
|---|---|---:|---|---|---|
| 1 | hershey-fonts | 1 | font ids 0-19 | yes | `933d6f18` |
| 2 | symbols | 1 | symbol ids 128-255 | yes | `fc4fbc2d` |
| 3 | palette | 1 | paint slots 0-15 | yes | `93a2cd7f` |
| 4 | zstd-dict | 1 | - | yes | `3cdd96c6` |
| 5 | schematic | 1 | symbol ids 256-511 | yes | `8fc6ef9f` |
| 6 | stx | 1 | - | no | `201c66ea` |
| 7 | gm-synth | 1 | programs 0-127, drums 35-81 | yes | `a4a040c0` |
| 8 | ne110-land | 1 | basemap 2 | yes | `56542f9f` |
| 9 | schematic-std | 1 | SCHEM type indices 0-1023 | yes | `67453c3c` |
| 10 | map-symbols | 1 | symbol ids 512-639 | yes | `e76b2226` |

Library 6 (STX1) is core grammar, not a member of set 1. Set 1 therefore names
nine libraries: 1, 2, 3, 4, 5, 7, 8, 9 and 10.

## B.2 Palette (library 3)

| slot | name | R | G | B |
|---:|---|---:|---:|---:|
| 0 | black | 0 | 0 | 0 |
| 1 | white | 255 | 255 | 255 |
| 2 | gray | 128 | 128 | 128 |
| 3 | silver | 192 | 192 | 192 |
| 4 | red | 255 | 0 | 0 |
| 5 | maroon | 128 | 0 | 0 |
| 6 | yellow | 255 | 255 | 0 |
| 7 | olive | 128 | 128 | 0 |
| 8 | lime | 0 | 255 | 0 |
| 9 | green | 0 | 128 | 0 |
| 10 | aqua | 0 | 255 | 255 |
| 11 | teal | 0 | 128 | 128 |
| 12 | blue | 0 | 0 | 255 |
| 13 | navy | 0 | 0 | 128 |
| 14 | fuchsia | 255 | 0 | 255 |
| 15 | purple | 128 | 0 | 128 |

## B.3 Hershey fonts (library 1)

| id | file |
|---:|---|
| 0 | futural |
| 1 | futuram |
| 2 | rowmans |
| 3 | rowmand |
| 4 | rowmant |
| 5 | timesr |
| 6 | timesrb |
| 7 | timesi |
| 8 | timesib |
| 9 | scripts |
| 10 | scriptc |
| 11 | cursive |
| 12 | gothiceng |
| 13 | greek |
| 14 | cyrillic |
| 15 | markers |
| 16 | meteorology |
| 17 | symbolic |
| 18 | japanese |
| 19 | music |

## B.4 General symbols (library 2), USE ids

| id | name |
|---:|---|
| 128 | tower |
| 129 | yagi |
| 130 | dipole |
| 131 | radio |
| 132 | star |
| 133 | arrow |
| 134 | house |
| 135 | tent |
| 136 | tree |
| 137 | bolt |
| 138 | check |
| 139 | warning |
| 140 | globe |
| 141 | sun |
| 142 | cloud |
| 143 | mic |

## B.5 Schematic USE symbols (library 5)

Twenty-four bodies, ids 256–279. Ids 280–511 are reserved in this library.
The 145-type schematic library is library 9 (Appendix C), not these USE ids.

| id | name |
|---:|---|
| 256 | resistor |
| 257 | capacitor |
| 258 | capacitor_pol |
| 259 | inductor |
| 260 | diode |
| 261 | led |
| 262 | npn |
| 263 | pnp |
| 264 | ground |
| 265 | antenna |
| 266 | battery |
| 267 | switch |
| 268 | opamp |
| 269 | crystal |
| 270 | transformer |
| 271 | fuse |
| 272 | speaker |
| 273 | coax |
| 274 | lamp |
| 275 | potentiometer |
| 276 | varcap |
| 277 | junction |
| 278 | mic_s |
| 279 | rx_tx |

## B.6 Map symbols (library 10)

Allocated range 512–639. 49 symbols are defined, ids 512–560. Drawing is the op list in `mapsyms.py`. The APRS column is the primary-table code.

| index | id | name | APRS | GPX `<sym>` |
|---:|---:|---|---|---|
| 0 | 512 | pin | — | Waypoint |
| 1 | 513 | flag | — | Flag, Red |
| 2 | 514 | flag_blue | — | Flag, Blue |
| 3 | 515 | triangle | \ | Triangle |
| 4 | 516 | square | — | Square |
| 5 | 517 | diamond | — | Diamond |
| 6 | 518 | star | — | Star |
| 7 | 519 | dot | / | Dot |
| 8 | 520 | x_mark | . | X |
| 9 | 521 | house | - | Residence |
| 10 | 522 | car | > | Car |
| 11 | 523 | truck | k | Truck |
| 12 | 524 | bicycle | b | Bike Trail |
| 13 | 525 | boat | s | Boat Ramp |
| 14 | 526 | aircraft | ' | Airport |
| 15 | 527 | helicopter | X | Helipad |
| 16 | 528 | hospital | h | Hospital |
| 17 | 529 | red_cross | + | First Aid |
| 18 | 530 | fire | : | Fire |
| 19 | 531 | police | P | Police Station |
| 20 | 532 | school | K | School |
| 21 | 533 | tent | ; | Campground |
| 22 | 534 | shelter | z | Shelter |
| 23 | 535 | water | w | Drinking Water |
| 24 | 536 | command_post | c | Command Post |
| 25 | 537 | eoc | o | EOC |
| 26 | 538 | antenna | r | Radio Beacon |
| 27 | 539 | yagi | y | Yagi |
| 28 | 540 | digipeater | # | Digipeater |
| 29 | 541 | repeater | n | Repeater |
| 30 | 542 | balloon | O | Balloon |
| 31 | 543 | weather | _ | Weather Station |
| 32 | 544 | dish | ` | Dish |
| 33 | 545 | person | [ | Person |
| 34 | 546 | ambulance | a | Ambulance |
| 35 | 547 | fire_truck | f | Fire Truck |
| 36 | 548 | hotel | H | Lodging |
| 37 | 549 | aid_station | A | Medical Facility |
| 38 | 550 | summit | — | Summit |
| 39 | 551 | trailhead | — | Trailhead |
| 40 | 552 | parking | — | Parking Area |
| 41 | 553 | danger | — | Danger Area |
| 42 | 554 | fuel | — | Gas Station |
| 43 | 555 | food | — | Restaurant |
| 44 | 556 | restroom | — | Restroom |
| 45 | 557 | eyeball | E | Observation |
| 46 | 558 | grid | G | Grid |
| 47 | 559 | camera | — | Photo |
| 48 | 560 | atv | V | ATV |

## B.7 Part-number table (library 9 text values)

Index `k` in a text value (`k > 0`) selects entry `k - 1`.

| k | part |
|---:|---|
| 1 | 2N3904 |
| 2 | 2N3906 |
| 3 | 2N2222A |
| 4 | 2N2907 |
| 5 | 2N4401 |
| 6 | 2N4403 |
| 7 | BC547 |
| 8 | BC557 |
| 9 | 2N7000 |
| 10 | BS170 |
| 11 | IRF510 |
| 12 | IRF530 |
| 13 | BS250 |
| 14 | MPF102 |
| 15 | J310 |
| 16 | 2N5457 |
| 17 | 2N3819 |
| 18 | BF998 |
| 19 | BF981 |
| 20 | 3N211 |
| 21 | 40673 |
| 22 | 1N4148 |
| 23 | 1N914 |
| 24 | 1N4001 |
| 25 | 1N4007 |
| 26 | 1N5817 |
| 27 | 1N5819 |
| 28 | 1N34A |
| 29 | 1N60 |
| 30 | BAT41 |
| 31 | BAT85 |
| 32 | BB112 |
| 33 | MV209 |
| 34 | 1N4733A |
| 35 | 1N4742A |
| 36 | 1N5408 |
| 37 | LM386 |
| 38 | NE602 |
| 39 | SA612 |
| 40 | NE5532 |
| 41 | TL072 |
| 42 | LM358 |
| 43 | LM741 |
| 44 | NE555 |
| 45 | LM317 |
| 46 | 7805 |
| 47 | 7809 |
| 48 | 7812 |
| 49 | 78L05 |
| 50 | 78L09 |
| 51 | LM7805 |
| 52 | TDA2822 |
| 53 | MC1350 |
| 54 | CD4066 |
| 55 | 74HC00 |
| 56 | 74HC04 |
| 57 | 74HC74 |
| 58 | ATTINY85 |
| 59 | ATMEGA328P |
| 60 | SI5351 |
| 61 | AD9850 |
| 62 | 12AX7 |
| 63 | 12AU7 |
| 64 | 12AT7 |
| 65 | 6AU6 |
| 66 | 6BA6 |
| 67 | 6BE6 |
| 68 | 6V6 |
| 69 | 6L6 |
| 70 | 6146 |
| 71 | 807 |
| 72 | EL84 |
| 73 | 6C4 |
| 74 | 6SN7 |
| 75 | 5Y3 |
| 76 | 5U4 |
| 77 | 6X4 |
| 78 | 1T4 |
| 79 | 3A4 |
| 80 | 1N4744A |
| 81 | FT37-43 |
| 82 | FT50-43 |
| 83 | T37-2 |
| 84 | T37-6 |
| 85 | T50-2 |
| 86 | T50-6 |
| 87 | T68-2 |
| 88 | BN43-202 |
| 89 | FT82-43 |
| 90 | FT114-43 |
| 91 | FT240-43 |
| 92 | FT140-43 |
| 93 | TO-220 |
| 94 | LED |
| 95 | RED |
| 96 | GRN |
| 97 | 50R |
| 98 | 8R |
| 99 | 1:1 |
| 100 | 4:1 |
| 101 | 9:1 |
| 102 | 49:1 |
| 103 | SO-239 |
| 104 | BNC |
| 105 | SMA |
| 106 | PL-259 |
| 107 | 2N5109 |
| 108 | 2SC1971 |
| 109 | RD16HHF1 |
| 110 | RD06HHF1 |
| 111 | MRF101 |
| 112 | BFR92 |

## B.8 IC pin-name table

| k | name |
|---:|---|
| 1 | `VCC` |
| 2 | `GND` |
| 3 | `VDD` |
| 4 | `VSS` |
| 5 | `VEE` |
| 6 | `IN` |
| 7 | `OUT` |
| 8 | `IN+` |
| 9 | `IN-` |
| 10 | `OUT1` |
| 11 | `OUT2` |
| 12 | `IN1` |
| 13 | `IN2` |
| 14 | `EN` |
| 15 | `CLK` |
| 16 | `D` |
| 17 | `Q` |
| 18 | `/Q` |
| 19 | `R` |
| 20 | `S` |
| 21 | `RST` |
| 22 | `CS` |
| 23 | `SCK` |
| 24 | `SDA` |
| 25 | `SCL` |
| 26 | `MOSI` |
| 27 | `MISO` |
| 28 | `TX` |
| 29 | `RX` |
| 30 | `ADJ` |
| 31 | `BYP` |
| 32 | `NC` |
| 33 | `OSC` |
| 34 | `OSC1` |
| 35 | `OSC2` |
| 36 | `OSCB` |
| 37 | `OSCE` |
| 38 | `INA` |
| 39 | `INB` |
| 40 | `OUTA` |
| 41 | `OUTB` |
| 42 | `GAIN` |
| 43 | `BIAS` |
| 44 | `V+` |
| 45 | `V-` |
| 46 | `~` |
| 47 | `A` |
| 48 | `B` |
| 49 | `C` |
| 50 | `CT` |
| 51 | `FB` |
| 52 | `SW` |
| 53 | `COMP` |
| 54 | `SS` |
| 55 | `PG` |
| 56 | `LO` |
| 57 | `RF` |
| 58 | `IF` |
| 59 | `AF` |
| 60 | `AGC` |
| 61 | `MUTE` |
