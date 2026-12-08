# Tunes and Music library: 0.2 proposal (ADR 0019 draft)

Prototype and data for [ADR 0019](../../docs/adr/0019-tunes-and-music-library.md). Draft only.

## Starter library (library 14, version 1)

`library/tunes-starter-v1.stlb` holds 100 tunes, ids 1-100. Ids 1-16 are unchanged from the first starter library; ids 17-100 were added for ham events, groups and occasions. Ids 101 and up are reserved for later tunes (append-only, never reused). The container is 12,674 bytes (5,330 bytes with zstd-19). It is receiver-side data and is never sent on the air.

"As notes" is the size of the same tune written into the card as ordinary audio ops (NOTES, or PATDEF/PLAY loops when smaller, plus TEMPO/PROGRAM, or CW/TONE for signals), measured with the existing encoder `scribe.format.encode_ops`. "As id" is a bare `TUNE` (0x95) reference.

| id | tune | category | occasions | TUNE bytes | as id | as notes |
|---|---|---|---|---|---|---|
| 1 | Silent Night (Stille Nacht) | Holiday | christmas | `9501` | 2 B | 117 B |
| 2 | Jingle Bells (chorus) | Holiday | christmas | `9502` | 2 B | 87 B |
| 3 | O Come, All Ye Faithful (Adeste Fideles) | Holiday | christmas | `9503` | 2 B | 170 B |
| 4 | Amazing Grace (New Britain) | Melody (public domain) | funeral | `9504` | 2 B | 104 B |
| 5 | Auld Lang Syne | Melody (public domain) | new-year | `9505` | 2 B | 140 B |
| 6 | Ode to Joy (Beethoven, Symphony No. 9) | Melody (public domain) | celebration | `9506` | 2 B | 149 B |
| 7 | Taps | Bugle call | memorial, veterans, funeral | `9507` | 2 B | 80 B |
| 8 | Happy Birthday to You | Melody (public domain) | birthday | `9508` | 2 B | 78 B |
| 9 | CQ Fanfare | Ham jingle | contest | `9509` | 2 B | 24 B |
| 10 | 73 Best Regards | Ham jingle | new-qso, celebration | `950a` | 2 B | 29 B |
| 11 | QSL Confirmed | Ham jingle | new-qso | `950b` | 2 B | 24 B |
| 12 | Morse CQ (CW) | CW signature | contest | `950c` | 2 B | 15 B |
| 13 | Morse 73 (CW) | CW signature | new-qso | `950d` | 2 B | 8 B |
| 14 | Two-Tone Alert | Alert / notification chime | emcom, skywarn | `950e` | 2 B | 14 B |
| 15 | Message Received Beep | Alert / notification chime | net | `950f` | 2 B | 14 B |
| 16 | Rising Chime | Alert / notification chime | celebration | `9510` | 2 B | 20 B |
| 17 | Joy to the World (Antioch) | Holiday | christmas | `9511` | 2 B | 41 B |
| 18 | Hark! The Herald Angels Sing (Mendelssohn) | Holiday | christmas | `9512` | 2 B | 71 B |
| 19 | Deck the Halls | Holiday | christmas | `9513` | 2 B | 105 B |
| 20 | O Christmas Tree (O Tannenbaum) | Holiday | christmas | `9514` | 2 B | 44 B |
| 21 | We Wish You a Merry Christmas | Holiday | christmas | `9515` | 2 B | 84 B |
| 22 | Good King Wenceslas | Holiday | christmas | `9516` | 2 B | 59 B |
| 23 | God Rest Ye Merry, Gentlemen | Holiday | christmas | `9517` | 2 B | 89 B |
| 24 | The First Noel | Holiday | christmas | `9518` | 2 B | 80 B |
| 25 | Away in a Manger (Mueller) | Holiday | christmas | `9519` | 2 B | 41 B |
| 26 | O Little Town of Bethlehem (St. Louis) | Holiday | christmas | `951a` | 2 B | 50 B |
| 27 | Angels We Have Heard on High | Holiday | christmas | `951b` | 2 B | 50 B |
| 28 | Up on the Housetop | Holiday | christmas | `951c` | 2 B | 54 B |
| 29 | Jolly Old Saint Nicholas | Holiday | christmas | `951d` | 2 B | 47 B |
| 30 | The Star-Spangled Banner | Patriotic | july4, memorial, veterans, sports | `951e` | 2 B | 56 B |
| 31 | America the Beautiful | Patriotic | july4, thanksgiving | `951f` | 2 B | 35 B |
| 32 | My Country, 'Tis of Thee | Patriotic | july4, memorial, veterans | `9520` | 2 B | 47 B |
| 33 | Battle Hymn of the Republic | Patriotic | july4, memorial, veterans | `9521` | 2 B | 47 B |
| 34 | Yankee Doodle | Patriotic | july4 | `9522` | 2 B | 45 B |
| 35 | The Stars and Stripes Forever (trio) | Patriotic | july4, veterans, celebration | `9523` | 2 B | 84 B |
| 36 | Hail to the Chief | Patriotic | celebration | `9524` | 2 B | 65 B |
| 37 | Anchors Aweigh | Patriotic | navy, veterans | `9525` | 2 B | 78 B |
| 38 | The Marines' Hymn | Patriotic | marines, veterans | `9526` | 2 B | 53 B |
| 39 | Reveille (bugle call) | Bugle call | army, veterans | `9527` | 2 B | 65 B |
| 40 | Mess Call (bugle call) | Bugle call | army, navy, marines | `9528` | 2 B | 62 B |
| 41 | Oh! Susanna | Folk and Traditional | celebration, field-day | `9529` | 2 B | 93 B |
| 42 | Camptown Races | Folk and Traditional | celebration | `952a` | 2 B | 51 B |
| 43 | Home on the Range | Folk and Traditional | field-day | `952b` | 2 B | 32 B |
| 44 | Red River Valley | Folk and Traditional | celebration | `952c` | 2 B | 44 B |
| 45 | She'll Be Coming 'Round the Mountain | Folk and Traditional | celebration, field-day | `952d` | 2 B | 54 B |
| 46 | Shenandoah | Folk and Traditional | navy | `952e` | 2 B | 44 B |
| 47 | When the Saints Go Marching In | Folk and Traditional | celebration, funeral | `952f` | 2 B | 53 B |
| 48 | Turkey in the Straw | Bluegrass and old-time | celebration, field-day | `9530` | 2 B | 159 B |
| 49 | Twinkle, Twinkle, Little Star | Children's | jota-scouts | `9531` | 2 B | 89 B |
| 50 | Mary Had a Little Lamb | Children's | jota-scouts | `9532` | 2 B | 83 B |
| 51 | Row, Row, Row Your Boat | Children's | jota-scouts | `9533` | 2 B | 86 B |
| 52 | London Bridge Is Falling Down | Children's | jota-scouts | `9534` | 2 B | 44 B |
| 53 | Frere Jacques | Children's | jota-scouts | `9535` | 2 B | 47 B |
| 54 | Old MacDonald Had a Farm | Children's | jota-scouts, field-day | `9536` | 2 B | 39 B |
| 55 | Take Me Out to the Ball Game | Folk and Traditional | sports | `9537` | 2 B | 51 B |
| 56 | For He's a Jolly Good Fellow | Folk and Traditional | celebration, birthday | `9538` | 2 B | 54 B |
| 57 | Fur Elise (Beethoven) | Classical themes | celebration | `9539` | 2 B | 110 B |
| 58 | Canon in D (Pachelbel) | Classical themes | wedding | `953a` | 2 B | 53 B |
| 59 | William Tell Overture (finale) | Classical themes | celebration, sports | `953b` | 2 B | 69 B |
| 60 | In the Hall of the Mountain King (Grieg) | Classical themes | halloween | `953c` | 2 B | 84 B |
| 61 | Brahms' Lullaby | Children's | celebration | `953d` | 2 B | 86 B |
| 62 | Wedding March (Mendelssohn) | Classical themes | wedding | `953e` | 2 B | 56 B |
| 63 | Bridal Chorus (Wagner) | Classical themes | wedding | `953f` | 2 B | 71 B |
| 64 | The Blue Danube (Strauss) | Classical themes | celebration | `9540` | 2 B | 48 B |
| 65 | Eine kleine Nachtmusik (Mozart) | Classical themes | celebration | `9541` | 2 B | 45 B |
| 66 | Pomp and Circumstance (Elgar) | Classical themes | graduation | `9542` | 2 B | 71 B |
| 67 | Morning Mood (Grieg) | Classical themes | celebration | `9543` | 2 B | 44 B |
| 68 | Hallelujah Chorus (Handel) | Classical themes | christmas, easter, celebration | `9544` | 2 B | 50 B |
| 69 | Wildwood Flower (I'll Twine 'Mid the Ringlets) | Bluegrass and old-time | celebration | `9545` | 2 B | 44 B |
| 70 | Soldier's Joy | Bluegrass and old-time | veterans, celebration | `9546` | 2 B | 159 B |
| 71 | Arkansas Traveler | Bluegrass and old-time | field-day | `9547` | 2 B | 129 B |
| 72 | Cripple Creek | Bluegrass and old-time | field-day | `9548` | 2 B | 120 B |
| 73 | Old Joe Clark | Bluegrass and old-time | field-day | `9549` | 2 B | 90 B |
| 74 | Sally Goodin | Bluegrass and old-time | field-day | `954a` | 2 B | 132 B |
| 75 | Bile Them Cabbage Down | Bluegrass and old-time | field-day | `954b` | 2 B | 102 B |
| 76 | Sourwood Mountain | Bluegrass and old-time | field-day | `954c` | 2 B | 81 B |
| 77 | Salt Creek (Salt River) | Bluegrass and old-time | field-day | `954d` | 2 B | 159 B |
| 78 | John Henry | Bluegrass and old-time | field-day | `954e` | 2 B | 50 B |
| 79 | Down in the Valley | Bluegrass and old-time | field-day | `954f` | 2 B | 44 B |
| 80 | Wabash Cannonball (The Great Rock Island Route) | Bluegrass and old-time | celebration | `9550` | 2 B | 81 B |
| 81 | Will the Circle Be Unbroken | Bluegrass and old-time | funeral, celebration | `9551` | 2 B | 71 B |
| 82 | Keep on the Sunny Side | Bluegrass and old-time | celebration | `9552` | 2 B | 57 B |
| 83 | Shall We Gather at the River | Bluegrass and old-time | funeral, celebration | `9553` | 2 B | 98 B |
| 84 | Simple Gifts | Bluegrass and old-time | thanksgiving, celebration | `9554` | 2 B | 101 B |
| 85 | Irish Washerwoman | Folk and Traditional | st-patricks | `9555` | 2 B | 150 B |
| 86 | Londonderry Air (Danny Boy) | Folk and Traditional | st-patricks | `9556` | 2 B | 56 B |
| 87 | Scotland the Brave | Patriotic | celebration | `9557` | 2 B | 107 B |
| 88 | We Gather Together | Hymns and Sacred | thanksgiving | `9558` | 2 B | 74 B |
| 89 | Eternal Father, Strong to Save (Navy Hymn) | Hymns and Sacred | navy, veterans, memorial | `9559` | 2 B | 56 B |
| 90 | Drunken Sailor | Folk and Traditional | navy | `955a` | 2 B | 120 B |
| 91 | Net Open | Ham jingle | net | `955b` | 2 B | 30 B |
| 92 | Net Close | Ham jingle | net | `955c` | 2 B | 32 B |
| 93 | QSL Thanks | Ham jingle | new-qso | `955d` | 2 B | 36 B |
| 94 | Weather Alert | Ham jingle | skywarn | `955e` | 2 B | 27 B |
| 95 | EMCOM Drill | Ham jingle | emcom | `955f` | 2 B | 42 B |
| 96 | New QSO | Ham jingle | new-qso, contest | `9560` | 2 B | 36 B |
| 97 | 73 Cheers | Ham jingle | celebration, new-qso | `9561` | 2 B | 33 B |
| 98 | Contest Start | Ham jingle | contest | `9562` | 2 B | 36 B |
| 99 | Field Day | Ham jingle | field-day | `9563` | 2 B | 38 B |
| 100 | Net Check-In | Ham jingle | net | `9564` | 2 B | 23 B |

Licences: the melodies are public domain (composed or published before 1931, or traditional), transcribed from the basic melody: public-domain Mutopia editions, Wikimedia Commons (Taps), the Nottingham Music Database (ABC), or by hand. Composer or source and year are given per entry in `library/tunes-starter-catalog.json`. The jingles, CW signatures and chimes are original to the project and dedicated to the public domain (CC0). Per-entry source and licence are in `library/tunes-starter-catalog.json`.

## Files

| file | what it is |
|---|---|
| `library/tunes-starter-v1.stlb` | binary library container `STUN` |
| `library/tunes-starter-catalog.json` | the same 100 entries with occasions, source and licence |
| `scripts/build_starter.py` | builds the starter library: keeps ids 1-16, adds `extra_tunes.py` and seed originals |
| `scripts/extra_tunes.py` | new tunes (ids 17+), bar by bar, with occasions, source and licence |
| `scripts/checkbars.py` | checks that every bar of a hand-transcribed tune has the same length |
| `scripts/readme_table.py` | prints the table above |
| `scripts/libfile.py` | container reader/writer |
| `scripts/tune_ref.py` | reference TUNE/TUNEX encoder and decoder |
| `scripts/tune_resolve.py` | resolves a reference against the library into ordinary audio ops |

## Editor convert-on-edit prototype

`scripts/editor_hybrid.py` models the editor rule:

* A tune placed from the library and left unchanged is written as `95 <id>` (2 bytes for ids 1-127).
* Tempo, transpose, instrument, volume and bar-range choices are not note edits: the placement stays an id and is written as TUNEX.
* Any note edit (pitch, length, move, delete, insert) converts the placement to plain audio ops at that moment. The card then carries those ops instead of the id. Overrides already chosen are baked into the plain ops. Nothing is shown to the user.
* The conversion is one-way.

`scripts/test_editor_hybrid.py` checks these cases (5 tests).

## Test vectors

`vectors/tune-vectors.json` (23 vectors, built by `scripts/make_vectors.py`, checked by `scripts/check_vectors.py`):

* plays from the library: bare TUNE, CW signature, alert chime, TUNEX tempo/transpose, bar range, pickup bar 0, instrument/volume
* unknown id: with inline fallback (plays it), with a title only (silent), bare (silent)
* retired id: bare (silent), with inline fallback (plays it)
* TUNEX with reserved flag bit 7 and unknown bytes: skipped by `len`, the next op is read
* id 0 rejected (TUNE and TUNEX)
* library update that reuses an id rejected; appending a new id accepted
* editor hybrid: stock tune written as an id, after one note edit written as plain ops
* new tunes: Joy to the World, Star-Spangled Banner (pickup), Cripple Creek, Row Row Row Your Boat (tpq 12), Pomp and Circumstance, Net Open

Size: the 100 tunes written as bare ids cost 200 B in total, against 6,749 B written as ordinary audio ops.

## Occasions and sources (ids 17-100)

Each catalog entry has an `occasions` list (christmas, july4, memorial, veterans, field-day, jota-scouts, contest, net, emcom, skywarn, wedding, graduation, birthday, new-year, halloween, thanksgiving, st-patricks, easter, navy, army, marines, sports, funeral, celebration). New tunes are short: the recognizable phrase, usually 4-9 bars.

Public-domain check: every new melody was composed or published before 1931, or is traditional. Left out for copyright doubt: Blackberry Blossom (the usual jam version is Arthur Smith's, 1935), Whiskey Before Breakfast (earliest known printing 1957, Andy De Jarlis), I'll Fly Away (1932), The Wild Blue Yonder (1939), How Great Thou Art (English words 1949). Weaker classical picks (Toreador, Can-Can, Turkish March, Chopin Funeral March, Minuet in G) were trimmed to fit about 100 tunes.
