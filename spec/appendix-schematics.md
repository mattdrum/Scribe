# Appendix C. Schematic symbol library 9

145 types. Pins are listed in index order. `IEC` means the type has a distinct IEC 60617 body; connectivity does not change. A type index below 128 is one varint byte.

| idx | name | category | refdes | pins | IEC |
|---:|---|---|---|---|---|
| 0 | resistor | passive | R | 1 2 | yes |
| 1 | capacitor | passive | C | 1 2 |  |
| 2 | capacitor_pol | passive | C | + - | yes |
| 3 | inductor | passive | L | 1 2 |  |
| 4 | diode | diode | D | A K | yes |
| 5 | led | diode | D | A K | yes |
| 6 | npn | transistor | Q | B C E | yes |
| 7 | pnp | transistor | Q | B C E | yes |
| 8 | ground | power | — | 1 |  |
| 9 | antenna | antenna | ANT | 1 |  |
| 10 | battery | source | BT | + - |  |
| 11 | switch | switch | SW | 1 2 |  |
| 12 | opamp | analog | U | - + OUT | yes |
| 13 | crystal | passive | Y | 1 2 |  |
| 14 | transformer | magnetic | T | P1 P2 S1 S2 |  |
| 15 | fuse | protection | F | 1 2 | yes |
| 16 | speaker | audio | LS | 1 2 |  |
| 17 | coax | connector | J | C S |  |
| 18 | lamp | indicator | DS | 1 2 |  |
| 19 | potentiometer | passive | RV | 1 2 W | yes |
| 20 | varcap | passive | C | 1 2 |  |
| 21 | junction | annotation | — | 1 |  |
| 22 | mic | audio | MK | 1 2 |  |
| 23 | rx_tx | block | U | ANT |  |
| 24 | resistor_var | passive | R | 1 2 | yes |
| 25 | trimpot | passive | RV | 1 2 W | yes |
| 26 | thermistor | passive | TH | 1 2 | yes |
| 27 | ldr | passive | R | 1 2 | yes |
| 28 | cap_trim | passive | C | 1 2 |  |
| 29 | cap_feedthru | passive | C | 1 2 G |  |
| 30 | inductor_iron | passive | L | 1 2 |  |
| 31 | inductor_ferrite | passive | L | 1 2 |  |
| 32 | inductor_tapped | passive | L | 1 2 T |  |
| 33 | inductor_var | passive | L | 1 2 |  |
| 34 | inductor_toroid | passive | L | 1 2 |  |
| 35 | transformer_air | magnetic | T | P1 P2 S1 S2 |  |
| 36 | transformer_ferrite | magnetic | T | P1 P2 S1 S2 |  |
| 37 | transformer_ct | magnetic | T | P1 P2 S1 CT S2 |  |
| 38 | transformer_multi | magnetic | T | P1 P2 S1 S2 S3 S4 |  |
| 39 | balun | magnetic | T | P1 P2 S1 S2 |  |
| 40 | ferrite_bead | passive | FB | 1 2 |  |
| 41 | resonator | passive | Y | 1 2 G |  |
| 42 | breaker | protection | CB | 1 2 |  |
| 43 | switch_spdt | switch | SW | C A B |  |
| 44 | switch_dpdt | switch | SW | 1C 1A 1B 2C 2A 2B |  |
| 45 | push_no | switch | SW | 1 2 |  |
| 46 | push_nc | switch | SW | 1 2 |  |
| 47 | switch_rotary | switch | SW | C 1 2 3 4 |  |
| 48 | relay_coil | relay | K | A1 A2 | yes |
| 49 | relay_spst | relay | K | A1 A2 COM NO | yes |
| 50 | relay_spdt | relay | K | A1 A2 COM NC NO | yes |
| 51 | zener | diode | D | A K | yes |
| 52 | schottky | diode | D | A K | yes |
| 53 | photodiode | diode | D | A K | yes |
| 54 | varactor | diode | D | A K | yes |
| 55 | tvs | diode | D | 1 2 | yes |
| 56 | bridge | diode | D | AC1 AC2 - + | yes |
| 57 | scr | diode | Q | A K G | yes |
| 58 | njfet | transistor | Q | D S G | yes |
| 59 | pjfet | transistor | Q | D S G | yes |
| 60 | nmos | transistor | Q | D S G | yes |
| 61 | pmos | transistor | Q | D S G | yes |
| 62 | nmos_depl | transistor | Q | D S G | yes |
| 63 | pmos_depl | transistor | Q | D S G | yes |
| 64 | no_connect | annotation | — | 1 |  |
| 65 | nmos_power | transistor | Q | D S G | yes |
| 66 | tube_diode | tube | V | P K |  |
| 67 | triode | tube | V | P G K |  |
| 68 | tetrode | tube | V | P G1 G2 K |  |
| 69 | pentode | tube | V | P G3 G2 G1 K |  |
| 70 | beam_tetrode | tube | V | P G2 G1 K |  |
| 71 | heater | tube | V | H1 H2 |  |
| 72 | triode_dh | tube | V | P G F1 F2 |  |
| 73 | test_point | annotation | TP | 1 |  |
| 74 | neon | indicator | DS | 1 2 |  |
| 75 | comparator | analog | U | - + OUT | yes |
| 76 | opamp_pwr | analog | U | - + OUT V+ V- | yes |
| 77 | gate_and | logic | U | I1 I2 O | yes |
| 78 | gate_nand | logic | U | I1 I2 O | yes |
| 79 | gate_or | logic | U | I1 I2 O | yes |
| 80 | gate_nor | logic | U | I1 I2 O | yes |
| 81 | gate_xor | logic | U | I1 I2 O | yes |
| 82 | gate_xnor | logic | U | I1 I2 O | yes |
| 83 | gate_not | logic | U | I O | yes |
| 84 | gate_buf | logic | U | I O | yes |
| 85 | ic | ic | U | 1 2 3 4 5 6 7 8 |  |
| 86 | reg_fixed | power | U | IN OUT GND |  |
| 87 | reg_adj | power | U | IN OUT ADJ |  |
| 88 | vsrc_dc | source | V | + - | yes |
| 89 | vsrc_ac | source | V | 1 2 |  |
| 90 | isrc | source | I | + - | yes |
| 91 | battery_multi | source | BT | + - |  |
| 92 | ground_chassis | power | — | 1 |  |
| 93 | ground_signal | power | — | 1 | yes |
| 94 | rail_up | power | — | 1 |  |
| 95 | rail_down | power | — | 1 |  |
| 96 | net_label | annotation | — | 1 |  |
| 97 | port | annotation | — | 1 |  |
| 98 | offpage | annotation | — | 1 |  |
| 99 | meter_v | meter | M | 1 2 |  |
| 100 | meter_a | meter | M | 1 2 |  |
| 101 | meter_ma | meter | M | 1 2 |  |
| 102 | meter | meter | M | 1 2 |  |
| 103 | headphones | audio | J | 1 2 |  |
| 104 | key | audio | S | 1 2 |  |
| 105 | paddle | audio | S | DIT DAH COM |  |
| 106 | motor | misc | M | 1 2 |  |
| 107 | buzzer | audio | BZ | + - |  |
| 108 | antenna_dipole | antenna | ANT | 1 2 |  |
| 109 | antenna_loop | antenna | ANT | 1 2 |  |
| 110 | antenna_yagi | antenna | ANT | 1 |  |
| 111 | antenna_vertical | antenna | ANT | 1 |  |
| 112 | antenna_gp | antenna | ANT | 1 |  |
| 113 | antenna_loopstick | antenna | L | 1 2 |  |
| 114 | coax_cable | connector | W | 1 2 S |  |
| 115 | conn_bnc | connector | J | C S |  |
| 116 | conn_so239 | connector | J | C S |  |
| 117 | conn_sma | connector | J | C S |  |
| 118 | jack_mono | connector | J | T S |  |
| 119 | jack_stereo | connector | J | T R S |  |
| 120 | header | connector | J | 1 2 |  |
| 121 | terminal | connector | TB | 1 |  |
| 122 | rf_amp | rf | U | IN OUT |  |
| 123 | mixer | rf | U | RF IF LO |  |
| 124 | oscillator | rf | U | OUT |  |
| 125 | filter_lp | rf | FL | IN OUT |  |
| 126 | filter_hp | rf | FL | IN OUT |  |
| 127 | filter_bp | rf | FL | IN OUT |  |
| 128 | tube_rect_fw | tube | V | P1 P2 F1 F2 |  |
| 129 | nmos_dualgate | transistor | Q | D S G1 G2 | yes |
| 130 | block | block | U | IN OUT |  |
| 131 | dummy_load | rf | R | 1 |  |
| 132 | filter_bs | rf | FL | IN OUT |  |
| 133 | attenuator | rf | AT | IN OUT |  |
| 134 | coupler | rf | DC | IN OUT REF FWD |  |
| 135 | circulator | rf | U | 1 2 3 |  |
| 136 | spark_gap | protection | E | 1 2 |  |
| 137 | optocoupler | ic | U | A K C E |  |
| 138 | lamp_incand | indicator | DS | 1 2 |  |
| 139 | triac | diode | Q | MT1 MT2 G |  |
| 140 | phototransistor | transistor | Q | C E | yes |
| 141 | dc_jack | connector | J | + - |  |
| 142 | crystal_filter | rf | FL | IN OUT |  |
| 143 | vsrc_pulse | source | V | 1 2 |  |
| 144 | earphone | audio | J | 1 2 |  |
