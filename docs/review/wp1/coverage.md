# WP1 coverage and provisional costs

Source rows are coverage targets, not verified claims, fit verdicts or registry assignments. See both ratification boxes before interpreting any earlier ID. No catalog rows are copied into a production registry.

## Gap → work package

| Gap | Owner / follow-up | Disposition |
|---|---|---|
| G1 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G2 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G3 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G4 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G5 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G6 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G7 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G8 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G9 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G10 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G11 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G12 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G13 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G14 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G15 | WP3 | Reserved proposal only; S1 approval and a surviving WP3 style required. |
| G16 | WP1, WP3, WP5 | WP1 proposal; no emission. See ADR 0013a. |
| G17 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G18 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G19 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G20 | WP3 | Owned by later WP; no implementation in S1. |
| G21 | WP3 | Owned by later WP; no implementation in S1. |
| G22 | WP3 | Owned by later WP; no implementation in S1. |
| G23 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G24 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G25 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G26 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G27 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G28 | WP2, WP4, WP5 | Owned by later WP; no implementation in S1. |
| G29 | WP1, WP2, WP5 | WP1 proposal; no emission. See ADR 0013a. |
| G30 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G31 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G32 | WP1, WP2, WP4 | WP1 proposal; no emission. See ADR 0013a. |
| G33 | WP1, WP4 | WP1 proposal; no emission. See ADR 0013a. |
| G34 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G35 | WP1, WP2, WP4 | WP1 proposal; no emission. See ADR 0013a. |
| G36 | WP2, WP4 | Owned by later WP; no implementation in S1. |
| G37 | WP2, WP5 | Owned by later WP; no implementation in S1. |
| G38 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G39 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G40 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G41 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G42 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G43 | None | Deferred; recurrence is not a V1 allocation. |
| G44 | WP2, WP4, WP6 | Owned by later WP; no implementation in S1. |
| G45 | None | Withdrawn in the catalog; no allocation. |
| G46 | WP3 | Owned by later WP; no implementation in S1. |
| G47 | WP1 | WP1 proposal; no emission. See ADR 0013a. |
| G48 | WP4 | Owned by later WP; no implementation in S1. |
| G49 | WP1, WP3 | WP1 proposal; no emission. See ADR 0013a. |
| G50 | WP2, WP4, WP5 | Owned by later WP; no implementation in S1. |
| G51 | WP2, WP4, WP5 | Owned by later WP; no implementation in S1. |

D1–D14 mapping: D1 WP1/2/4; D2 WP2/4; D3 WP4; D4 WP1/2/5; D5 WP2/5; D6 WP4/5; D7–D8 WP2/4; D9 WP2/4/6; D10 WP2/5; D11 WP1/3; D12 WP1; D13 WP3; D14 WP2/5.

## Slot cost table (all provisional)

U is the unsigned encoded byte count; S is its existing signed analogue; L is UTF-8 bytes; B is the body length including its inner prefixes. Costs include the key and value, not a possible list-count boundary (measure by actual complete TPLREF). Absent = 0 B. Bounds/provisional enums not expressible by an existing scalar stay held for S1.

| ID | Key | Type | Owner / template family | Present bytes | State |
|---:|---|---|---|---|---|
| 199 | drill | enum | EmComm, FORM, WX, STATUS | 3 | provisional; 2 B key |
| 200 | address | literal text | bureau, postcard, station | 2 + U(2+L) + 2+L (L≤96) | provisional |
| 201 | email | str | station, address opt-in | 2 + U(L) + L (L≤96) | provisional |
| 202 | rsv_s | rsv | SSTV | 3–4 | provisional |
| 203 | rsv_r | rsv | SSTV | 3–4 | provisional |
| 204 | sstv_mode | enum | SSTV | 3 | provisional |
| 205 | operators | calls | DX/club/contest | 2 + U(B) + B, B=U(n)+Σ(U(L)+L) | provisional |
| 206 | ref_name | literal text | portable/DX/bureau | 2 + U(2+L) + 2+L (L≤96) | provisional |
| 207 | qso_kind | enum | bureau, SWL | 3 | reserved only |
| 208 | prop_mode | enum | SAT/QSL | 3 | reserved only |
| 209 | eme_rpt | enum | EME | 3 | reserved only |
| 210 | station_kind | enum | mobile/portable/station | 3 | reserved only |
| 211 | platform_name | text | mobile/maritime/aero | 2 + U(B) + B | reserved only |
| 212 | rank | uint | contest certificate | 2 + U(v) | reserved only |
| 213 | rank_scope | enum | contest certificate | 3 | reserved only |
| 214 | cert_no | uint | award certificate | 2 + U(v) | reserved only |
| 215 | heard_working | call | SWL | 3 + L (L≤16) | reserved only |
| 216 | swl_id | str | SWL | 2 + U(L) + L | reserved only |
| 217 | dmr_id | uint | DV | 2 + U(v) | reserved only |
| 218 | talkgroup | uint | DV | 2 + U(v) | reserved only |
| 219 | color_code | uint | DV | 3 | reserved only |
| 220 | reflector | str | DV | 2 + U(L) + L | reserved only |
| 221 | wpm | uint | CW | 2 + U(v) | reserved only |
| 222 | key_type | enum | CW | 3 | reserved only |
| 223 | art1 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 224 | art2 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 225 | art3 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 226 | art4 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 227 | art5 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 228 | art6 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 229 | art7 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 230 | art8 | image 54 | styles declaring a binding | 3 + B (B=2–9) | provisional |
| 231 | `phone` | text ≤20 | welfare, help card, resource request | 2 + U(L) + L | provisional |
| 232 | `transport` | enum RF path (VHF/UHF/HF/packet/Winlink/mesh/other) | check-in, delivery slip | 3 | provisional |
| 233 | `service` | enum (ARES/RACES/CERT/SKYWARN/MARS/Red Cross/club/other) | check-in, badge | 3 | provisional |
| 234 | `capacity` | count | shelter, hospital | 2 + U(v) | provisional |
| 235 | `occupancy` | count | shelter, hospital | 2 + U(v) | provisional |
| 236 | `backup_control` | call | net log, net preamble | 2 + U(L) + L | provisional |
| 237 | `relay_call` | call | net relay, delivery slip | 2 + U(L) + L | provisional |
| 238 | `datetime_end` | datetime | events, alerts, nets | 2 + U(v) | provisional |
| 239 | `humidity` | percent | wx station, APRS wx | 3 | provisional |
| 240 | `dew_c` | temp | wx station | 2 + S(v) | provisional |
| 241 | `cloud_cover` | enum (clear/few/scattered/broken/overcast) | wx station | 3 | provisional |
| 242 | `wmo_ww` | u present-weather code | wx station | 2 + U(v) | provisional |
| 243 | `wx_basis` | enum measured/estimated | spotter, wx | 3 | provisional |
| 244 | `snow_depth_cm` | u | winter report | 2 + U(v) | provisional |
| 245 | `swe_mm` | u | winter report | 2 + U(v) | provisional |
| 246 | `flood_depth_cm` | u | flood report | 2 + U(v) | provisional |
| 247 | `ice_mm` | u | ice report | 2 + U(v) | provisional |
| 248 | `flood_trend` | enum rising/steady/falling | flood report | 3 | provisional |
| 249 | `obs_id` | text ≤12 | spotter, CoCoRaHS-style | 2 + U(L) + L | provisional |
| 250 | `aprs_msg_id` | text ≤5 alnum | APRS message | 2 + U(L) + L | provisional |
| 251 | `object_name` | text ≤9 | APRS object | 2 + U(L) + L | provisional |
| 252 | `ant_gain_dbi` | s | station card | 2 + S(v) | provisional |
| 253 | `pos_ambiguity` | enum 0–4 | APRS position | 3 | provisional |
| 254 | `license_class` | enum | station, badge | 3 | provisional |
| 255 | `bands_ops` | flags(band) | station card | 3–12 | provisional |
| 256 | `modes_ops` | flags(mode) | station card | 3–12 | provisional |
| 257 | `capabilities` | flags (HF, VHF, packet, Winlink, mesh, generator, mobile, first aid …) | readiness card, call-out response | 3–12 | provisional |
| 258 | `training` | flags (ICS-100/200/700/800, SKYWARN, CERT, FEMA IS-…) | readiness card | 3–12 | provisional |
| 259 | `heard_status` | enum heard/worked/not heard/beacon | sat status | 3 | provisional |
| 260 | `tca_utc` | utc | pass plan | 2 + U(v) | provisional |
| 261 | `sat_mode_e` | enum (V/U, U/V, L/U, FM, linear, digi, SSTV) | sat templates | 3 | provisional |
| 262 | `priority` | enum low/routine/urgent/immediate | resource request, ICS 213RR, HICS 213 | 3 | provisional |
| 263 | `vtec` | text ≤24 | warning relay | 2 + U(L) + L | provisional |
| 264 | `wx_office` | text 3 (NWS WFO id) | spotter, warning relay | 2 + U(L) + L | provisional |
| 265 | `damage_level` | enum affected/minor/major/destroyed | damage line | 3 | provisional |
| 266 | `structure_kind` | enum residential/business/government/infrastructure | damage line | 3 | provisional |
| 267 | `visitors` | count | events | 2 + U(v) | provisional |
| 268 | `intensity` | enum MMI I–X | earthquake report | 3 | provisional |
| 269 | `qsos_cw` | count | FD summary | 2 + U(v) | provisional |
| 270 | `qsos_digital` | count | FD summary | 2 + U(v) | provisional |
| 271 | `qsos_phone` | count | FD summary | 2 + U(v) | provisional |

## Catalog rows → implementation and acceptance

| Catalog / section | Catalog row | Work package / gate |
|---|---|---|
| QSL §2 | QSL-01 / classic-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-02 / classic-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-03 / minimal-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-04 / minimal-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-05 / dx-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-06 / dx-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-07 / holiday-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-08 / holiday-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-09 / ft8-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-10 / ft8-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-11 / swl-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-12 / swl-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-13 / postcard-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-14 / ticket-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-15 / badge-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-16 / photo-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-17 / logo-hero-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-18 / big-call-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-19 / map-hero-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-20 / retro-QSL-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-21 / vintage-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-22 / split-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-23 / compact-text | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-24 / square | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-25 / kv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-01 / classic-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-02 / dx-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-03 / pota-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-04 / log-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-05 / log-compact | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-06 / contest-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-07 / sat-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-01 / pota-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-02 / pota-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-03 / sota-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-04 / sota-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-05 / wwff-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-06 / iota-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-07 / summit-profile-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-08 / trail-map-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-01 / contest-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-02 / contest-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-03 / fd-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-04 / ss-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-05 / certificate-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-06 / compact | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-01 / sat-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-02 / sat-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-01 / eyeball-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-02 / eyeball-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-03 / event-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSO-01 / report-card | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N01 / bureau-std-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N02 / tnx-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N03 / jarl-grid-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N04 / logbook-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N05 / typewriter-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N06 / photo-banner-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N07 / photo-polaroid-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N08 / photo-trio-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N09 / shack-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N10 / qth-scenic-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N11 / map-greatcircle-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N12 / map-locator-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N13 / flag-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N14 / art-hero-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N15 / art-corner-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N16 / art-side-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N17 / art-bg-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N18 / sticker-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N19 / crest-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N20 / early-1920s-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N21 / mid-century-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N22 / telegram-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N23 / dxpedition-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N24 / qsl-route-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N25 / digital-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N26 / cw-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N27 / dv-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N28 / mesh-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N29 / repeater-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N30 / event-qsl-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N31 / club-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N32 / award-cert-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N33 / award-cert-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N34 / mobile-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N35 / maritime-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N36 / aero-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N37 / swl-report-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N38 / swl-reply-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N39 / confirm-record-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N40 / qrp-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N41 / label-strip | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSL-N42 / sstv-qsl | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CQ-N01 / cq-sstv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSO-N01 / reply-sstv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSO-N02 / about-sstv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | QSO-N03 / tnx73-sstv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N01 / contest-sstv | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-N01 / sstv-receipt | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-N01 / bureau-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-N02 / digital-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | LOG-N03 / swl-log-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N01 / p2p-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N02 / s2s-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N03 / nfer-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N04 / portable-photo-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N05 / lighthouse-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N06 / castle-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N07 / bunker-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N08 / hunter-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N09 / county-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N10 / rover-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | PORT-N11 / activation-cert-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N02 / cqww-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N03 / vhf-grid-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N04 / qso-party-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N05 / sprint-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N06 / wfd-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N07 / fd-photo-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | CON-N08 / contest-cert-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-N02 / sat-vucc-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-N03 / sat-footprint-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-N04 / eme-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | SAT-N05 / iss-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-N01 / special-event-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-N02 / special-event-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-N03 / hamfest-badge-P | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | EVT-N04 / event-cert-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| QSL §2 | NET-N01 / net-cert-L | WP3 curation / coverage; WP1 only where a registry gap is cited |
| Templates §2.1 | 1 / **ICS 213 General Message** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 2 / **ICS 214 Activity Log** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 3 / **ICS 205 Incident Radio Communications Plan** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 4 / **ICS 205A Communications List** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 5 / **ICS 206 Medical Plan** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 6 / **ICS 211 Incident Check-In List** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 7 / **ICS 309 Communications Log** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 8 / **ICS 201 Incident Briefing** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 9 / **ARRL Radiogram (NTS message)** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 10 / **SKYWARN Spotter Report** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 1 / ICS 213 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 2 / ICS 214 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 3 / ICS 205 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 4 / ICS 205A | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 5 / ICS 206 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 6 / ICS 211 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 7 / ICS 309 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 8 / ICS 201 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 9 / ARRL Radiogram (NTS message) | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.1 | 10 / SKYWARN Spotter Report | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | form / required | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 213** / to, from, subject, date, time, message | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 214** / incident_name, op period, name, position, home agency, ≥1 log row, prepared by | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 205** / incident_name, op period, ≥1 channel row, prepared by | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 205A** / incident_name, op period, ≥1 contact row, prepared by | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 206** / incident_name, op period, ≥1 aid station, ≥1 hospital, procedures, prepared by, approved by | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 211** / incident_name, check-in date/time, ≥1 check-in row | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 309** (ARES/RACES, not NIMS) / incident_name, op period, net, operator name and call, ≥1 log row | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ICS 201** / incident_name, date/time prepared, prepared by, situation, objectives | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **ARRL Radiogram** / number, precedence, station of origin, check, place, time filed, date, address, text, signature | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.2 | **SKYWARN spotter report** / who, call or id, event, date, time, where (latlon or place) | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 11 / **ICS 202** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 12 / **ICS 203** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 13 / **ICS 204** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 14 / **ICS 213RR** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 15 / **ICS 210** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 16 / **HICS 213** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 17 / **ARC Daily Shelter** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 18 / **WL FSR** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 19 / **Damage Survey** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 20 / **Hospital Status** | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.3 | 21 / **ICS 207** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 22 / **ICS 208** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 23 / **ICS 217A** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 24 / **ICS 221** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 25 / **ICS 214A** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 26 / **HICS 214** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 27 / **HICS 203** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 28 / **HICS 251** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 29 / **HICS 254** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 30 / **Hospital Beds** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 31 / **ARC Welfare Inquiry** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 32 / **ARC 5739** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 33 / **Incident Status** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 34 / **CERT 1** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 35 / **CERT 2** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 36 / **IARU** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 37 / **ICS 209** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 38 / **ICS 215** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 39 / **ICS 215A** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 40 / **ICS 218** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 41 / **ICS 220** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 42 / **ICS 225** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 43 / **ICS 260** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 44 / **ICS-216** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 45 / **HICS 206** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 46 / **HICS 259** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 47 / **HICS 255** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 48 / **ARC 6409** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 49 / **ARC 6409-B** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 50 / **ARC Staff Request** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 51 / **ARC 204** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 52 / **ARC 213** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 53 / **ARC S&W** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 54 / **CERT 3** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 55 / **CERT 4** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 56 / **CERT 5** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 57 / **CERT 7** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 58 / **Casualty Rpt** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 59 / **Mob-Demob** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 60 / **SHARES Msg** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 61 / **SHARES SPOTREP** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 62 / **SHARES RFI** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 63 / **MARS Daily** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 64 / **MARS IN/EEI** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 65 / **MARS Net** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 66 / **MARS 16-line** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 67 / **After Action** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 68 / **DYFI** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 69 / **RRI 213 Radiogram** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.3 | 70 / **Multi-client** | Deferred: Tier B v1.x or Tier C namespace; no V1 layout imported |
| Templates §2.4 | 120 / form | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 121 / ics-213 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 122 / ics-213-reply | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 123 / ics-214 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 124 / ics-205 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 125 / ics-205a | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 126 / ics-206 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 127 / ics-211 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 128 / ics-309 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 129 / ics-201 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 130 / radiogram | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 131 / welfare-message | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 161 / skywarn | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 150 / ics-202 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 151 / ics-203 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 152 / ics-204 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 153 / ics-213rr | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 154 / ics-210 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 155 / hics-213 | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 156 / arc-daily-shelter | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 157 / wl-fsr | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 158 / damage-survey | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.4 | 159 / hospital-status | WP2 semantic ADR; WP4 descriptor and golden; WP5 editor |
| Templates §2.5 | contest / exchange (sent) | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | ARRL Field Day / class (e.g. 3A) + ARRL/RAC section | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | Winter Field Day / class (H/I/O/M) + section | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | ARRL Sweepstakes / serial, precedence, call, check, section | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | CQ WW (CW/SSB) / RST + CQ zone | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | CQ WPX, Helvetia, REF and similar / RST + serial | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | IARU HF Championship / RST + ITU zone or HQ society | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | ARRL DX / RST + state/province (W/VE stations) or power (DX stations) | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | NAQP / name-state sprints / name + state/province/country | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | State QSO parties / RST/serial + county or state | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | ARRL June VHF / grid contests / 4-character grid | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | generic contest card / any | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.5 | entry summary / Cabrillo header / category, claimed score, operators, club | WP3 registry and WP4 export; source rules before quoting |
| Templates §2.6 | 100 / net-checkin | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 101 / net-roster | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 102 / net-preamble | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 103 / net-traffic-list | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 104 / net-schedule | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 105 / net-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 106 / net-relay | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 107 / net-checkin-full | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 108 / net-checkout | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 109 / net-announcement | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 132 / shelter-status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 133 / resource-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 134 / sitrep | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 135 / triage-tally | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 136 / tactical-assignment | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 137 / road / infrastructure status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 138 / station-status (EmComm) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 139 / welfare-inquiry | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 140 / i-am-safe | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 141 / damage-line (windshield) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 142 / hospital-status-card | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 143 / utilities-status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 144 / ack-receipt | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 145 / delivery-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 146 / activation-notice | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 147 / availability-response | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 148 / sar-segment-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 149 / evacuation-notice | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 160 / wx-report (generic) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 162 / skywarn-compact | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 163 / wx-observation | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 164 / precip-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 165 / storm-damage | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 166 / hurricane-net report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 167 / cocorahs-daily | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 168 / flood-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 169 / winter-wx-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 170 / warning-relay | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 171 / quake-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 172 / wx-summary | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 200 / status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 201 / aprs-position | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 202 / aprs-message | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 203 / beacon-status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 204 / i-am-ok / check-in status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 205 / aprs-object | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 206 / aprs-weather | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 207 / aprs-bulletin | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 208 / track-summary | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 209 / help-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 210 / mesh-node-status | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 215 / station | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 216 / station-card (business card) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 217 / shack / equipment list | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 218 / operator-bio | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 219 / emcomm-profile | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 220 / club-card | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 221 / repeater-card | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 222 / field-station-plan | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 230 / sat-qso | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 231 / sat-pass-plan | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 232 / sat-log | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 233 / iss / sstv-receipt | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 234 / sat-status-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 235 / rover-sked | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 180 / event-card | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 181 / eyeball | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 182 / hamfest | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 183 / special-event station | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 184 / public-service checkpoint | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 185 / participant-tracking | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 186 / club-meeting | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 187 / public-service-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 188 / event-schedule | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 189 / special-event-listing | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 190 / hamfest-listing | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 191 / ve-session-notice | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 192 / volunteer-shift | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 80 / contest-qso | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 81 / contest-log | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 82 / field-day | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 83 / winter-field-day | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 84 / sweepstakes | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 85 / cqww | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 86 / serial-contest (generic) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 87 / state-qso-party | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 88 / name-state sprint (NAQP-style) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 89 / vhf-contest (grid) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 90 / contest-score / certificate | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 91 / iaru-hf | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 92 / arrl-dx | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 93 / contest-entry-summary | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 94 / multiplier-sheet | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 95 / field-day-summary | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 40 / cq | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 41 / cq-dx | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 42 / cq-pota | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 43 / cq-sota | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 44 / cq-contest | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 45 / cq-net | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 46 / qso-exchange | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 47 / signal-report | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 48 / sked-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 49 / sked-confirm | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 50 / station-info-exchange | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 51 / 73-closing | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 52 / qrz?-reply / call-back | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 53 / qsy | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 54 / test / beacon | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 55 / cq-sat | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 56 / cq-repeater / monitoring | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 57 / traffic-call (QTC) | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 58 / qsl-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.6 | 59 / qsp-relay-request | WP3 style coverage; WP1 field reconciliation; WP4 if form-backed |
| Templates §2.7 | FORM 1 / form-official | WP2 layout and WP4 form goldens |
| Templates §2.7 | FORM 2 / form-compact | WP2 layout and WP4 form goldens |
| Templates §2.7 | FORM 3 / **form-phone** | WP2 layout and WP4 form goldens |
| Templates §2.7 | FORM 4 / **form-thread** | WP2 layout and WP4 form goldens |
| Templates §2.7 | FORM 5 / **form-blank-print** | WP2 layout and WP4 form goldens |
| Templates §2.7 | FORM 6 / **form-summary-card** | WP2 layout and WP4 form goldens |
| Templates §2.7 | NET 1 / checkin-compact | WP3 curation / coverage |
| Templates §2.7 | NET 2 / roster-P | WP3 curation / coverage |
| Templates §2.7 | NET 3 / preamble-P | WP3 curation / coverage |
| Templates §2.7 | NET 4 / report-L | WP3 curation / coverage |
| Templates §2.7 | NET 6 / **checkin-card-L** | WP3 curation / coverage |
| Templates §2.7 | NET 7 / **traffic-list-P** | WP3 curation / coverage |
| Templates §2.7 | NET 8 / **schedule-board-L** | WP3 curation / coverage |
| Templates §2.7 | NET 9 / **roster-compact** | WP3 curation / coverage |
| Templates §2.7 | NET 10 / **net-log-sheet-P** | WP3 curation / coverage |
| Templates §2.7 | NET 11 / **announcement-banner-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 1 / status-board-L | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 2 / compact-P | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 3 / **chip-compact** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 4 / **welfare-card-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 5 / **status-tiles-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 6 / **hospital-board-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 7 / **damage-card-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 8 / **sitrep-P** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 9 / **tally-board-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 10 / **tactical-assign-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 11 / **callout-response-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 12 / **resource-request-L** | WP3 curation / coverage |
| Templates §2.7 | EMCOMM 13 / **delivery-slip-L** | WP3 curation / coverage |
| Templates §2.7 | WX 1 / wx-L | WP3 curation / coverage |
| Templates §2.7 | WX 2 / wx-compact | WP3 curation / coverage |
| Templates §2.7 | WX 3 / wx-map-L | WP3 curation / coverage |
| Templates §2.7 | WX 4 / **spotter-card-L** | WP3 curation / coverage |
| Templates §2.7 | WX 5 / **wx-station-L** | WP3 curation / coverage |
| Templates §2.7 | WX 6 / **precip-gauge-L** | WP3 curation / coverage |
| Templates §2.7 | WX 7 / **wx-damage-photo-L** | WP3 curation / coverage |
| Templates §2.7 | WX 8 / **alert-banner-L** | WP3 curation / coverage |
| Templates §2.7 | WX 9 / **wx-summary-P** | WP3 curation / coverage |
| Templates §2.7 | WX 10 / **flood-gauge-L** | WP3 curation / coverage |
| Templates §2.7 | STATUS 1 / status-L | WP3 curation / coverage |
| Templates §2.7 | STATUS 2 / position-map-L | WP3 curation / coverage |
| Templates §2.7 | STATUS 3 / compact | WP3 curation / coverage |
| Templates §2.7 | STATUS 4 / **i-am-ok-L** | WP3 curation / coverage |
| Templates §2.7 | STATUS 5 / **object-map-L** | WP3 curation / coverage |
| Templates §2.7 | STATUS 6 / **aprs-wx-compact** | WP3 curation / coverage |
| Templates §2.7 | STATUS 7 / **help-card-L** | WP3 curation / coverage |
| Templates §2.7 | STATUS 8 / **track-L** | WP3 curation / coverage |
| Templates §2.7 | STATUS 9 / **bulletin-banner** | WP3 curation / coverage |
| Templates §2.7 | STATUS 10 / **beacon-chip** | WP3 curation / coverage |
| Templates §2.7 | STATION 1 / station-L | WP3 curation / coverage |
| Templates §2.7 | STATION 2 / business-card | WP3 curation / coverage |
| Templates §2.7 | STATION 3 / shack-P | WP3 curation / coverage |
| Templates §2.7 | STATION 4 / bio-P | WP3 curation / coverage |
| Templates §2.7 | STATION 5 / **business-card-P** | WP3 curation / coverage |
| Templates §2.7 | STATION 6 / **badge-card-P** | WP3 curation / coverage |
| Templates §2.7 | STATION 7 / **bio-L** | WP3 curation / coverage |
| Templates §2.7 | STATION 8 / **shack-photo-L** | WP3 curation / coverage |
| Templates §2.7 | STATION 9 / **emcomm-profile-P** | WP3 curation / coverage |
| Templates §2.7 | STATION 10 / **club-card-L** | WP3 curation / coverage |
| Templates §2.7 | STATION 11 / **repeater-card-L** | WP3 curation / coverage |
| Templates §2.7 | STATION 12 / **station-compact** | WP3 curation / coverage |
| Templates §2.7 | SAT 1 / sat-L | WP3 curation / coverage |
| Templates §2.7 | SAT 2 / sat-P | WP3 curation / coverage |
| Templates §2.7 | SAT 3 / pass-plan-L | WP3 curation / coverage |
| Templates §2.7 | SAT 9 / **sat-compact** | WP3 curation / coverage |
| Templates §2.7 | SAT 10 / **pass-table-P** | WP3 curation / coverage |
| Templates §2.7 | SAT 11 / **sat-polar-L** | WP3 curation / coverage |
| Templates §2.7 | SAT 12 / **sat-status-L** | WP3 curation / coverage |
| Templates §2.7 | SAT 13 / **rover-sked-L** | WP3 curation / coverage |
| Templates §2.7 | EVENT 1 / eyeball-L | WP3 curation / coverage |
| Templates §2.7 | EVENT 2 / eyeball-P | WP3 curation / coverage |
| Templates §2.7 | EVENT 3 / event-L | WP3 curation / coverage |
| Templates §2.7 | EVENT 4 / checkpoint-compact | WP3 curation / coverage |
| Templates §2.7 | EVENT 9 / **hamfest-flyer-P** | WP3 curation / coverage |
| Templates §2.7 | EVENT 10 / **meeting-card-L** | WP3 curation / coverage |
| Templates §2.7 | EVENT 11 / **tracker-board-L** | WP3 curation / coverage |
| Templates §2.7 | EVENT 12 / **checkpoint-log-P** | WP3 curation / coverage |
| Templates §2.7 | EVENT 13 / **event-poster-P** | WP3 curation / coverage |
| Templates §2.7 | EVENT 14 / **schedule-L** | WP3 curation / coverage |
| Templates §2.7 | CONTEST 1 / contest-L | WP3 curation / coverage |
| Templates §2.7 | CONTEST 2 / contest-P | WP3 curation / coverage |
| Templates §2.7 | CONTEST 3 / fd-L | WP3 curation / coverage |
| Templates §2.7 | CONTEST 4 / ss-L | WP3 curation / coverage |
| Templates §2.7 | CONTEST 5 / certificate-L | WP3 curation / coverage |
| Templates §2.7 | CONTEST 6 / compact | WP3 curation / coverage |
| Templates §2.7 | CONTEST 15 / **contest-summary-P** | WP3 curation / coverage |
| Templates §2.7 | CONTEST 16 / **rate-sheet-L** | WP3 curation / coverage |
| Templates §2.7 | CONTEST 17 / **mult-sheet-L** | WP3 curation / coverage |
| Templates §2.7 | CONTEST 18 / **score-board-L** | WP3 curation / coverage |
| Templates §2.7 | LOG 1 / classic-log-L | WP3 curation / coverage |
| Templates §2.7 | LOG 2 / dx-log-L | WP3 curation / coverage |
| Templates §2.7 | LOG 3 / pota-log-L | WP3 curation / coverage |
| Templates §2.7 | LOG 4 / log-P | WP3 curation / coverage |
| Templates §2.7 | LOG 5 / log-compact | WP3 curation / coverage |
| Templates §2.7 | LOG 6 / contest-log-L | WP3 curation / coverage |
| Templates §2.7 | LOG 7 / sat-log-L | WP3 curation / coverage |
| Templates §2.7 | LOG 11 / **log-wide-L** | WP3 curation / coverage |
| Templates §2.7 | LOG 12 / **log-cabrillo-L** | WP3 curation / coverage |
| Templates §2.7 | LOG 13 / **log-sheet-P** | WP3 curation / coverage |
| Templates §2.7 | LOG 14 / **log-summary-L** | WP3 curation / coverage |
| Templates §2.7 | LOG 15 / **log-tally-P** | WP3 curation / coverage |
| Templates §2.7 | CQ 1 / cq-L | WP3 curation / coverage |
| Templates §2.7 | CQ 2 / cq-P | WP3 curation / coverage |
| Templates §2.7 | CQ 3 / cq-banner | WP3 curation / coverage |
| Templates §2.7 | CQ 4 / cq-compact | WP3 curation / coverage |
| Templates §2.7 | CQ 6 / **cq-sat-L** | WP3 curation / coverage |
| Templates §2.7 | CQ 7 / **cq-ref-badge-L** | WP3 curation / coverage |
| Templates §2.7 | QSO 1 / exchange-L | WP3 curation / coverage |
| Templates §2.7 | QSO 2 / exchange-P | WP3 curation / coverage |
| Templates §2.7 | QSO 3 / compact | WP3 curation / coverage |
| Templates §2.7 | QSO 4 / report-card | WP3 curation / coverage |
| Templates §2.7 | QSO 8 / **sked-card-L** | WP3 curation / coverage |
| QSL §7 | QSL-R2-01 / Tropical / Island | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-02 / Mountains / Summit | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-03 / Parks / Forest | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-04 / Lighthouse / Coastal | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-05 / Aurora / Polar | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-06 / Night Sky | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-07 / Field Day / Tent | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-08 / Desert / Canyon | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-09 / Satellite / Space | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-10 / Vintage QSL | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-11 / Minimal / Modern | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-12 / Circuit Board / PCB Traces | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |
| QSL §7 | QSL-R2-13 / Circuit Board / PCB Assembly | WP1 palette policy and unassigned ranges; WP3 curation and both appearance gates |

Enumerated rows: QSL §2: 130, Templates §2.1: 20, Templates §2.2: 11, Templates §2.3: 60, Templates §2.4: 23, Templates §2.5: 13, Templates §2.6: 114, Templates §2.7: 112, QSL §7: 13.

### Source checks and outstanding proof

- Used the [ARLHS rules](https://arlhs.com/awards/general-rules/) for lighthouse names and [ARRL IARU HF rules](https://www.arrl.org/iaru-hf-world-championship) for HQ society vs zone.
- Mode and program labels, print/bureau margins, frame legibility, APRS sizes, third-party export formats, licensing, official form dimensions, and any contest/weather/satellite rules not checked against the primary source are not imported as conformance thresholds. Keep them on the workplan §6 verification list (WP2/3/4). No copied third-party forms or receiver claims.
- Repo proof: WP0 production programs are not brought into this docs/test draft. Width/hash dependence, theme indices and additional ADR allocation remain integration gates; no cache or library version is finalized. The offline studies use only existing SCRIBE drawing operations.
