# Records

Part of the [[Home|SCRIBE 1.0 draft]]. [[Maps]] [[File-Format]]

## 12. Typed data records (r chunk, ancillary)

Records carry *data*, not drawing. A receiver can file them in a log, a map or a calendar
even if it never renders the picture. Each record is one op. kv keys are
`(index << 1) | is_string` from the per-type tables below (`scribe/records.py`). Indexes
0-47 are core, 48-95 registered, 96+ private.

| op | fields | kv keys (index order) | text equivalent |
|---|---|---|---|
| A0 META | kv | TITLE s, AUTHOR s, CREATED i (unix min), DESC s, LICENSE s, LANG s, SOFTWARE s, SERIAL i, URL s, KEYWORDS s | JSON |
| A1 GEO | u id, s lat, s lon (1e-5° ≈ 1.1 m), kv | NAME s, ALT i (m), ACC i, TIME i, NOTE s | |
| A2 GRID | u value, b chars | - | Maidenhead, mixed radix 18,18,10,10,24,24,10,10,24,24 |
| A3 APRS | s lat, s lon, b symbol table, b symbol code, kv | COURSE, SPEED, ALT, COMMENT s, WIND_DIR, WIND, GUST, TEMP (°F), RAIN_1H, RAIN_24H, RAIN_MID (0.01 in), HUM, BARO (0.1 hPa), SRC s, DST s, PATH s | APRS101 position + weather |
| A4 VCARD | kv | FN, N, ORG, TITLE, TEL, EMAIL, URL, ADR, NOTE (s), CALL s, GRID i, TZ s | vCard 4.0 |
| A5 QSO | kv | CALL s, QSO_DATE i (days since 1970), TIME_ON i (min), FREQ i (Hz), MODE i (enum), MODE_STR s, RST_SENT s, RST_RCVD s, GRIDSQUARE i, NAME, QTH s, TX_PWR i (W), COMMENT, STATION_CALLSIGN, OPERATOR s, TIME_OFF i, SUBMODE, PROP_MODE, SAT_NAME s | ADIF 3 |
| A6 SCHED | u id, u base (unix min), rows | START i (min from base), DUR i, FREQ i (Hz), MODE i, LABEL s, EVERY i (min), NET s | iCal / CSV |
| A7 DATASET | u id, kv, SER | TITLE, XLABEL, YLABEL s, X0, DX, YEXP (values × 10^YEXP), UNIT s, XEXP | CSV |
| A8 ORBIT | u satnum, u yy, u day×1e8, u incl×1e4, u raan×1e4, u ecc×1e7, u argp×1e4, u M×1e4, u n×1e8 (rev/day), u rev, s ndot×1e8, s nddot mant, s exp, s bstar mant, s exp, u elset, str intl designator, str name | - | NORAD two-line elements; **rebuilds the exact TLE lines incl. checksums** |
| A9 HASH | b alg (1 SHA-256), u scope (0 = all stream bytes before this chunk), bytes digest (may be truncated) | | |
| AA SIG | b alg (1 Ed25519), str signer, bytes key (8-byte key id = SHA-256(pubkey)[:8], or the 32-byte key), bytes signature | | signs every stream byte before the r chunk that holds the SIG |

MODE enum: CW SSB USB LSB AM FM RTTY PSK31 FT8 FT4 JS8 SSTV OLIVIA MFSK DIGITALVOICE PKT VARA ARDOP
PACTOR M17 DSTAR DMR C4FM FSQ JT65 WSPR MSK144 Q65 HELL THOR SCRIBE DATA QUILL (index = code); other modes use MODE_STR. QUILL uses SUBMODE HF or FM.
