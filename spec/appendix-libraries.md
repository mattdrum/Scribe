# Appendix B. Libraries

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
| 11 | logos | 1 | symbol ids 640-652 | no | `417adaf9` |
| 12 | radio-panels | 1 | scoped symbol ids 16384-16386 | no | `c98690d3` |
| 13 | flags | 1 | scoped symbol ids 20000-20708 | no | `44a29b42` |
| 14 | symbol-effects | 1 | scoped parametric symbol ids | no | `9c41dffe` |
| 15 | us-state-flags | 1 | scoped symbol ids 20710-20760 | no | `6f9449b1` |
| 16 | station | 1 | scoped station symbols and equipment dictionary IDs | no | `6db123db` |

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

## Common logos (library 11)

| ID | Symbol |
| ---: | --- |
| 640 | GitHub |
| 641 | Mastodon |
| 642 | YouTube |
| 643 | Arduino |
| 644 | KiCad |
| 645 | Raspberry Pi |
| 646 | Linux |
| 647 | Bluetooth |
| 648 | MQTT |
| 649 | IEEE |
| 650 | OpenStreetMap |
| 651 | Creative Commons |
| 652 | Signal |

## Radio front panels (library 12)

| ID | Symbol |
| ---: | --- |
| 16384 | Icom IC-7300 |
| 16385 | Yaesu FT-891 |
| 16386 | Baofeng UV-5R |

## Flags (library 13)

| ID | Code | Flag |
| ---: | --- | --- |
| 20002 | AC | Ascension Island flag |
| 20003 | AD | Andorra flag |
| 20004 | AE | United Arab Emirates flag |
| 20005 | AF | Afghanistan flag |
| 20006 | AG | Antigua and Barbuda flag |
| 20008 | AI | Anguilla flag |
| 20011 | AL | Albania flag |
| 20012 | AM | Armenia flag |
| 20014 | AO | Angola flag |
| 20016 | AQ | Antarctica flag |
| 20017 | AR | Argentina flag |
| 20018 | AS | American Samoa flag |
| 20019 | AT | Austria flag |
| 20020 | AU | Australia flag |
| 20022 | AW | Aruba flag |
| 20023 | AX | Åland Islands flag |
| 20025 | AZ | Azerbaijan flag |
| 20026 | BA | Bosnia and Herzegovina flag |
| 20027 | BB | Barbados flag |
| 20029 | BD | Bangladesh flag |
| 20030 | BE | Belgium flag |
| 20031 | BF | Burkina Faso flag |
| 20032 | BG | Bulgaria flag |
| 20033 | BH | Bahrain flag |
| 20034 | BI | Burundi flag |
| 20035 | BJ | Benin flag |
| 20037 | BL | Saint Barthélemy flag |
| 20038 | BM | Bermuda flag |
| 20039 | BN | Brunei Darussalam flag |
| 20040 | BO | Bolivia flag |
| 20704 | BQ-BO | Bonaire flag |
| 20705 | BQ-SA | Saba flag |
| 20706 | BQ-SE | Sint Eustatius flag |
| 20042 | BQ | Bonaire, Sint Eustatius and Saba flag |
| 20043 | BR | Brazil flag |
| 20044 | BS | Bahamas flag |
| 20045 | BT | Bhutan flag |
| 20047 | BV | Bouvet Island flag |
| 20048 | BW | Botswana flag |
| 20050 | BY | Belarus flag |
| 20051 | BZ | Belize flag |
| 20052 | CA | Canada flag |
| 20054 | CC | Cocos (Keeling) Islands flag |
| 20055 | CD | Congo, The Democratic Republic of the flag |
| 20057 | CF | Central African Republic flag |
| 20058 | CG | Congo flag |
| 20059 | CH | Switzerland flag |
| 20060 | CI | Côte d'Ivoire flag |
| 20062 | CK | Cook Islands flag |
| 20063 | CL | Chile flag |
| 20064 | CM | Cameroon flag |
| 20065 | CN | China flag |
| 20066 | CO | Colombia flag |
| 20069 | CR | Costa Rica flag |
| 20072 | CU | Cuba flag |
| 20073 | CV | Cabo Verde flag |
| 20074 | CW | Curaçao flag |
| 20075 | CX | Christmas Island flag |
| 20076 | CY | Cyprus flag |
| 20077 | CZ | Czechia flag |
| 20082 | DE | Germany flag |
| 20087 | DJ | Djibouti flag |
| 20088 | DK | Denmark flag |
| 20090 | DM | Dominica flag |
| 20092 | DO | Dominican Republic flag |
| 20103 | DZ | Algeria flag |
| 20106 | EC | Ecuador flag |
| 20108 | EE | Estonia flag |
| 20110 | EG | Egypt flag |
| 20111 | EH | Western Sahara flag |
| 20121 | ER | Eritrea flag |
| 20122 | ES | Spain flag |
| 20123 | ET | Ethiopia flag |
| 20124 | EU | European Union flag |
| 20138 | FI | Finland flag |
| 20139 | FJ | Fiji flag |
| 20140 | FK | Falkland Islands (Malvinas) flag |
| 20142 | FM | Micronesia, Federated States of flag |
| 20144 | FO | Faroe Islands flag |
| 20147 | FR | France flag |
| 20156 | GA | Gabon flag |
| 20700 | GB-ENG | England flag |
| 20701 | GB-NIR | Northern Ireland flag |
| 20702 | GB-SCT | Scotland flag |
| 20703 | GB-WLS | Wales flag |
| 20157 | GB | United Kingdom flag |
| 20159 | GD | Grenada flag |
| 20707 | GE-AB | Abkhazia flag |
| 20708 | GE-OS | South Ossetia flag |
| 20160 | GE | Georgia flag |
| 20161 | GF | French Guiana flag |
| 20162 | GG | Guernsey flag |
| 20163 | GH | Ghana flag |
| 20164 | GI | Gibraltar flag |
| 20167 | GL | Greenland flag |
| 20168 | GM | Gambia flag |
| 20169 | GN | Guinea flag |
| 20171 | GP | Guadeloupe flag |
| 20172 | GQ | Equatorial Guinea flag |
| 20173 | GR | Greece flag |
| 20174 | GS | South Georgia and the South Sandwich Islands flag |
| 20175 | GT | Guatemala flag |
| 20176 | GU | Guam flag |
| 20178 | GW | Guinea-Bissau flag |
| 20180 | GY | Guyana flag |
| 20192 | HK | Hong Kong flag |
| 20194 | HM | Heard Island and McDonald Islands flag |
| 20195 | HN | Honduras flag |
| 20199 | HR | Croatia flag |
| 20201 | HT | Haiti flag |
| 20202 | HU | Hungary flag |
| 20210 | IC | Canary Islands flag |
| 20211 | ID | Indonesia flag |
| 20212 | IE | Ireland flag |
| 20219 | IL | Israel flag |
| 20220 | IM | Isle of Man flag |
| 20221 | IN | India flag |
| 20222 | IO | British Indian Ocean Territory flag |
| 20224 | IQ | Iraq flag |
| 20225 | IR | Iran flag |
| 20226 | IS | Iceland flag |
| 20227 | IT | Italy flag |
| 20238 | JE | Jersey flag |
| 20246 | JM | Jamaica flag |
| 20248 | JO | Jordan flag |
| 20249 | JP | Japan flag |
| 20264 | KE | Kenya flag |
| 20266 | KG | Kyrgyzstan flag |
| 20267 | KH | Cambodia flag |
| 20268 | KI | Kiribati flag |
| 20272 | KM | Comoros flag |
| 20273 | KN | Saint Kitts and Nevis flag |
| 20275 | KP | North Korea flag |
| 20277 | KR | South Korea flag |
| 20282 | KW | Kuwait flag |
| 20284 | KY | Cayman Islands flag |
| 20285 | KZ | Kazakhstan flag |
| 20286 | LA | Laos flag |
| 20287 | LB | Lebanon flag |
| 20288 | LC | Saint Lucia flag |
| 20294 | LI | Liechtenstein flag |
| 20296 | LK | Sri Lanka flag |
| 20303 | LR | Liberia flag |
| 20304 | LS | Lesotho flag |
| 20305 | LT | Lithuania flag |
| 20306 | LU | Luxembourg flag |
| 20307 | LV | Latvia flag |
| 20310 | LY | Libya flag |
| 20312 | MA | Morocco flag |
| 20314 | MC | Monaco flag |
| 20315 | MD | Moldova flag |
| 20316 | ME | Montenegro flag |
| 20317 | MF | Saint Martin (French part) flag |
| 20318 | MG | Madagascar flag |
| 20319 | MH | Marshall Islands flag |
| 20322 | MK | North Macedonia flag |
| 20323 | ML | Mali flag |
| 20324 | MM | Myanmar flag |
| 20325 | MN | Mongolia flag |
| 20326 | MO | Macao flag |
| 20327 | MP | Northern Mariana Islands flag |
| 20328 | MQ | Martinique flag |
| 20329 | MR | Mauritania flag |
| 20330 | MS | Montserrat flag |
| 20331 | MT | Malta flag |
| 20332 | MU | Mauritius flag |
| 20333 | MV | Maldives flag |
| 20334 | MW | Malawi flag |
| 20335 | MX | Mexico flag |
| 20336 | MY | Malaysia flag |
| 20337 | MZ | Mozambique flag |
| 20338 | NA | Namibia flag |
| 20340 | NC | New Caledonia flag |
| 20342 | NE | Niger flag |
| 20343 | NF | Norfolk Island flag |
| 20344 | NG | Nigeria flag |
| 20346 | NI | Nicaragua flag |
| 20349 | NL | Netherlands flag |
| 20352 | NO | Norway flag |
| 20353 | NP | Nepal flag |
| 20355 | NR | Nauru flag |
| 20358 | NU | Niue flag |
| 20363 | NZ | New Zealand flag |
| 20376 | OM | Oman flag |
| 20390 | PA | Panama flag |
| 20394 | PE | Peru flag |
| 20395 | PF | French Polynesia flag |
| 20396 | PG | Papua New Guinea flag |
| 20397 | PH | Philippines flag |
| 20400 | PK | Pakistan flag |
| 20401 | PL | Poland flag |
| 20402 | PM | Saint Pierre and Miquelon flag |
| 20403 | PN | Pitcairn flag |
| 20407 | PR | Puerto Rico flag |
| 20408 | PS | Palestine, State of flag |
| 20409 | PT | Portugal flag |
| 20412 | PW | Palau flag |
| 20414 | PY | Paraguay flag |
| 20416 | QA | Qatar flag |
| 20446 | RE | Réunion flag |
| 20456 | RO | Romania flag |
| 20460 | RS | Serbia flag |
| 20462 | RU | Russian Federation flag |
| 20464 | RW | Rwanda flag |
| 20468 | SA | Saudi Arabia flag |
| 20469 | SB | Solomon Islands flag |
| 20470 | SC | Seychelles flag |
| 20471 | SD | Sudan flag |
| 20472 | SE | Sweden flag |
| 20474 | SG | Singapore flag |
| 20475 | SH | Saint Helena, Ascension and Tristan da Cunha flag |
| 20476 | SI | Slovenia flag |
| 20477 | SJ | Svalbard and Jan Mayen flag |
| 20478 | SK | Slovakia flag |
| 20479 | SL | Sierra Leone flag |
| 20480 | SM | San Marino flag |
| 20481 | SN | Senegal flag |
| 20482 | SO | Somalia flag |
| 20485 | SR | Suriname flag |
| 20486 | SS | South Sudan flag |
| 20487 | ST | Sao Tome and Principe flag |
| 20489 | SV | El Salvador flag |
| 20491 | SX | Sint Maarten (Dutch part) flag |
| 20492 | SY | Syria flag |
| 20493 | SZ | Eswatini flag |
| 20494 | TA | Tristan da Cunha flag |
| 20496 | TC | Turks and Caicos Islands flag |
| 20497 | TD | Chad flag |
| 20499 | TF | French Southern Territories flag |
| 20500 | TG | Togo flag |
| 20501 | TH | Thailand flag |
| 20503 | TJ | Tajikistan flag |
| 20504 | TK | Tokelau flag |
| 20505 | TL | Timor-Leste flag |
| 20506 | TM | Turkmenistan flag |
| 20507 | TN | Tunisia flag |
| 20508 | TO | Tonga flag |
| 20511 | TR | Türkiye flag |
| 20513 | TT | Trinidad and Tobago flag |
| 20515 | TV | Tuvalu flag |
| 20516 | TW | Taiwan flag |
| 20519 | TZ | Tanzania flag |
| 20520 | UA | Ukraine flag |
| 20526 | UG | Uganda flag |
| 20532 | UM | United States Minor Outlying Islands flag |
| 20538 | US | United States flag |
| 20544 | UY | Uruguay flag |
| 20545 | UZ | Uzbekistan flag |
| 20546 | VA | Holy See (Vatican City State) flag |
| 20548 | VC | Saint Vincent and the Grenadines flag |
| 20550 | VE | Venezuela flag |
| 20552 | VG | Virgin Islands, British flag |
| 20554 | VI | Virgin Islands, U.S. flag |
| 20559 | VN | Vietnam flag |
| 20566 | VU | Vanuatu flag |
| 20577 | WF | Wallis and Futuna flag |
| 20590 | WS | Samoa flag |
| 20608 | XK | Kosovo flag |
| 20628 | YE | Yemen flag |
| 20643 | YT | Mayotte flag |
| 20650 | ZA | South Africa flag |
| 20662 | ZM | Zambia flag |
| 20672 | ZW | Zimbabwe flag |

## U.S. state flags (library 15)

| ID | Code | Flag |
| ---: | --- | --- |
| 20710 | US-AK | Alaska state flag |
| 20711 | US-AL | Alabama state flag |
| 20712 | US-AR | Arkansas state flag |
| 20713 | US-AZ | Arizona state flag |
| 20714 | US-CA | California state flag |
| 20715 | US-CO | Colorado state flag |
| 20716 | US-CT | Connecticut state flag |
| 20717 | US-DE | Delaware state flag |
| 20718 | US-FL | Florida state flag |
| 20719 | US-GA | Georgia state flag |
| 20720 | US-HI | Hawaii state flag |
| 20721 | US-IA | Iowa state flag |
| 20722 | US-ID | Idaho state flag |
| 20723 | US-IL | Illinois state flag |
| 20724 | US-IN | Indiana state flag |
| 20725 | US-KS | Kansas state flag |
| 20726 | US-KY | Kentucky state flag |
| 20727 | US-LA | Louisiana state flag |
| 20728 | US-MA | Massachusetts state flag |
| 20729 | US-MD | Maryland state flag |
| 20730 | US-ME | Maine state flag |
| 20731 | US-MI | Michigan state flag |
| 20732 | US-MN | Minnesota state flag |
| 20733 | US-MO | Missouri state flag |
| 20734 | US-MS | Mississippi state flag |
| 20735 | US-MT | Montana state flag |
| 20736 | US-NC | North Carolina state flag |
| 20737 | US-ND | North Dakota state flag |
| 20738 | US-NE | Nebraska state flag |
| 20739 | US-NH | New Hampshire state flag |
| 20740 | US-NJ | New Jersey state flag |
| 20741 | US-NM | New Mexico state flag |
| 20742 | US-NV | Nevada state flag |
| 20743 | US-NY | New York state flag |
| 20744 | US-OH | Ohio state flag |
| 20745 | US-OK | Oklahoma state flag |
| 20746 | US-OR | Oregon state flag |
| 20747 | US-PA | Pennsylvania state flag |
| 20748 | US-RI | Rhode Island state flag |
| 20749 | US-SC | South Carolina state flag |
| 20750 | US-SD | South Dakota state flag |
| 20751 | US-TN | Tennessee state flag |
| 20752 | US-TX | Texas state flag |
| 20753 | US-UT | Utah state flag |
| 20754 | US-VA | Virginia state flag |
| 20755 | US-VT | Vermont state flag |
| 20756 | US-WA | Washington state flag |
| 20757 | US-WI | Wisconsin state flag |
| 20758 | US-WV | West Virginia state flag |
| 20759 | US-WY | Wyoming state flag |
| 20760 | US-OR-reverse | Oregon state flag (reverse) |

Library 14 gradient symbol IDs are defined in §31 of the specification.

## Station symbols and project parts (library 16)

Equipment IDs and the three existing radio front panels are specified in §31. The following short IDs are individually assigned.

| ID | Symbol |
| ---: | --- |
| 653 | Transceivers |
| 654 | Computers |
| 655 | Antennas |
| 656 | Towers |
| 657 | Rotators |
| 658 | Software |
| 659 | Amplifiers |
| 660 | Tuners |
| 661 | Feedlines |
| 662 | Power supplies |
| 663 | Interfaces |
| 664 | Accessories |
| 665 | Operating modes |
| 670 | Double-line frame |
| 671 | Clipped-corner frame |
| 672 | Ticket frame |
| 673 | Folded ribbon |
| 674 | Pennant |
| 675 | Diamond divider |
| 676 | Morse 73 divider |
| 677 | Summit badge |
| 678 | Compass rose |
| 679 | Callsign nameplate |
| 680 | Signal meter |
| 681 | Locator grid inset |
| 682 | Yagi silhouette |
| 683 | Vertical ground plane |
| 684 | Loop silhouette |
| 685 | Laurel sprig |
| 686 | Postmark rings |
| 687 | Signal bars |
| 688 | Field activation shield |
| 690 | IC-7300 rear panel |
| 691 | FT-891 rear panel |
| 700 | PL-259 plug |
| 701 | SO-239 socket |
| 702 | BNC plug |
| 703 | BNC jack |
| 704 | SMA plug |
| 705 | SMA jack |
| 706 | Type N plug |
| 707 | Type N jack |
| 708 | TNC plug |
| 709 | TNC jack |
| 712 | NE555P |
| 713 | LM358P |
| 714 | Raspberry Pi Pico board |
| 715 | Pico printed enclosure |
| 716 | Pi 5 snap-fit enclosure |
| 717 | NE555P timer schematic |
| 718 | LM358P amplifier section |
| 719 | Handheld transceiver |
| 720 | Mobile transceiver |
| 721 | SDR module |
| 722 | Single-board computer |
| 723 | Hand microphone |
| 724 | 1N4148 |
| 725 | 1N4007 |
| 726 | L7805CV |
| 727 | USB Type-A plug |
| 728 | USB Type-A receptacle |
| 729 | USB Type-C plug |
| 730 | USB Type-C receptacle |
| 731 | 5.5 × 2.1 mm DC barrel plug |
| 732 | 5.5 × 2.1 mm DC barrel receptacle |
