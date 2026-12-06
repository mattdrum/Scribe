; SCRIBE assembly (453 bytes)
.scribe {'version': 1, 'caps': 33, 'libset': 1, 'form': 'file'}  ; caps: text records
.chunk H {'w': 700, 'h': 360, 'bg': 17}
COLOR 16, 255, 253, 248  ; #fffdf8
COLOR 17, 29, 53, 87  ; #1d3557
COLOR 18, 255, 210, 63  ; #ffd23f
COLOR 19, 26, 26, 26  ; #1a1a1a
COLOR 20, 244, 241, 234  ; #f4f1ea
.chunk D {'pass_': 0}
FILL 17
STROKE 18
RECT (0, 0), 700, 360
FILL 18
STROKE 0
RECT (0, 0), 700, 28
WIDTH 4
FONT 1
TSIZE 13
TCOLOR 2
TEXT (10, 20), 'CONTEST LOG  (ADIF records in the file)'
WIDTH 2
TSIZE 9
TALIGN 2
TCOLOR 19
TEXT (692, 20), 'FT8'
TALIGN 0
TCOLOR 20
FILL 21
STROKE 18
TSIZE 12
TABLE (16, 48), (1, [70, 100, 90, 80, 80, 80], 30, [['UTC', 'Call', 'MHz', 'Sent', 'Rcvd', 'Grid'], ['1432', 'W1AW', '14.074', '-06', 'AA01', '-08'], ['1436', 'WA4XAB', '14.074', '-06', 'AA02', '-12'], ['1441', 'K2XYZ', '7.074', '-06', 'AA03', '-04'], ['1502', 'N4SOS', '21.074', '-06', 'AA04', '+02']])
.chunk r {}
QSO [('CALL', 'W1AW'), ('QSO_DATE', 20789), ('TIME_ON', 872), ('FREQ', 14074000), ('MODE', 8), ('RST_SENT', '-06'), ('RST_RCVD', '-08'), ('GRIDSQUARE', 4614), ('STATION_CALLSIGN', 'W1QTH'), ('OPERATOR', 'W1QTH'), ('TX_PWR', 5)]
QSO [('CALL', 'WA4XAB'), ('QSO_DATE', 20789), ('TIME_ON', 876), ('FREQ', 14074000), ('MODE', 8), ('RST_SENT', '-06'), ('RST_RCVD', '-12'), ('GRIDSQUARE', 20), ('STATION_CALLSIGN', 'W1QTH'), ('OPERATOR', 'W1QTH'), ('TX_PWR', 5)]
QSO [('CALL', 'K2XYZ'), ('QSO_DATE', 20789), ('TIME_ON', 881), ('FREQ', 7074000), ('MODE', 8), ('RST_SENT', '-06'), ('RST_RCVD', '-04'), ('GRIDSQUARE', 28), ('STATION_CALLSIGN', 'W1QTH'), ('OPERATOR', 'W1QTH'), ('TX_PWR', 5)]
