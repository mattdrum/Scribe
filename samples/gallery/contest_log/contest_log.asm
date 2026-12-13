; SCRIBE assembly (377 bytes)
.scribe {'version': 2, 'grammar': 2, 'caps': 33, 'libset': 1, 'form': 'file'}  ; caps: text records
.canvas 700 360 17
  COLOR 16, 255, 253, 248  ; #fffdf8
  COLOR 17, 29, 53, 87  ; #1d3557
  COLOR 18, 255, 210, 63  ; #ffd23f
  COLOR 19, 26, 26, 26  ; #1a1a1a
  COLOR 20, 244, 241, 234  ; #f4f1ea
.chunk D {'pass_': 0, 'cmode': 1}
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
TABLE (16, 48), (1, [70, 100, 90, 80, 80, 80], 30, [['UTC', 'Call', 'MHz', 'Sent', 'Rcvd', 'Grid'], ['1432', 'W1AW', '14.074', 'FN42', 'FN31', '-08'], ['1436', 'VE3XYZ', '14.074', 'FN42', 'FN03', '-12'], ['1441', 'K2QRP', '7.074', 'FN42', 'FN20', '-04'], ['1502', 'G4ABC', '21.074', 'FN42', 'IO91', '+02']])
.chunk r {'cmode': 1}
QSO [('CALL', 'W1AW'), ('QSO_DATE', 20789), ('TIME_ON', 872), ('FREQ', 14074000), ('MODE', 8), ('RST_SENT', 'FN42'), ('RST_RCVD', '-08'), ('GRIDSQUARE', 47608270), ('STATION_CALLSIGN', 'K2XYZ'), ('OPERATOR', 'K2XYZ'), ('TX_PWR', 5)]
QSO [('CALL', 'VE3XYZ'), ('QSO_DATE', 20789), ('TIME_ON', 876), ('FREQ', 14074000), ('MODE', 8), ('RST_SENT', 'FN42'), ('RST_RCVD', '-12'), ('GRIDSQUARE', 82428), ('STATION_CALLSIGN', 'K2XYZ'), ('OPERATOR', 'K2XYZ'), ('TX_PWR', 5)]
QSO [('CALL', 'K2QRP'), ('QSO_DATE', 20789), ('TIME_ON', 881), ('FREQ', 7074000), ('MODE', 8), ('RST_SENT', 'FN42'), ('RST_RCVD', '-04'), ('GRIDSQUARE', 82564), ('STATION_CALLSIGN', 'K2XYZ'), ('OPERATOR', 'K2XYZ'), ('TX_PWR', 5)]
