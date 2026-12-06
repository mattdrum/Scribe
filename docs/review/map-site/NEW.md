# New electrical parts and site equipment

Each row shows the same centreline at 13, 26 and 44 px. Thin, Spec and Heavy are 3/8, 1/2 and 1 grid unit. Light theme is on the left and dark on the right. The 13 px thin row is below the supported floor. Electrical proofs use the exact tag-2 path at caller-selected weight; an ordinary SCHEM circuit uses its own wire and body weights. Equipment IDs are pack-local. [Review index](README.md) · [Exact costs](costs.csv)

## Tube schematics

![Dual triode · centre-tapped heater, Dual triode · internal shield, Gas voltage regulator, all sizes and weights on both papers](sheets/new-1024.png)

**1024 · Dual triode · centre-tapped heater.** Two independent plate/grid/cathode systems share one envelope and a centre-tapped heater (12AX7). Pins: P1, G1, K1, P2, G2, K2, H1, H2, HC. First placement +261/+261/+261 B. [12AX7 twin-triode data sheet](https://www.r-type.org/pdfs/12ax7.pdf)

**1025 · Dual triode · internal shield.** The 6DJ8 has one heater pair and an inter-section shield connected to its own pin. Pins: P1, G1, K1, P2, G2, K2, H1, H2, SH. First placement +262/+262/+262 B. [ECC88 / 6DJ8 internal connections](https://www.r-type.org/pdfs/ecc88.pdf)

**1026 · Gas voltage regulator.** A cold cathode surrounds the anode in a gas-filled envelope. No heater is fitted (0D3/VR150). Pins: A, K. First placement +127/+127/+127 B. [0D3 regulator data sheet](https://www.r-type.org/pdfs/0d3.pdf)

![Tuning eye, Pentode · suppressor tied to cathode, all sizes and weights on both papers](sheets/new-1027.png)

**1027 · Tuning eye.** The triode plate drives the deflection electrode beside the fluorescent target (6E5). Pins: P, G, K, T, H1, H2. First placement +173/+173/+173 B. [6E5 indicator data sheet](https://www.r-type.org/pdfs/6e5.pdf)

**1028 · Pentode · suppressor tied to cathode.** G3 connects inside the envelope to K. Only control and screen grids have external leads; heater omitted as on the stock pentode. Pins: P, G1, G2, K. First placement +221/+221/+221 B. [EL84 internal electrode connections](https://www.r-type.org/pdfs/el84.pdf)

## RF schematics

![Ferrite isolator, Pass/reject cavity duplexer, Diplexer, all sizes and weights on both papers](sheets/new-1029.png)

**1029 · Ferrite isolator.** A circulator’s third port ends in an internal matched load. Pins: IN, OUT. First placement +129/+129/+129 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**1030 · Pass/reject cavity duplexer.** Separate transmit and receive branches have tuned reject notches at the opposite frequency. Pins: TX, RX, ANT. First placement +129/+129/+129 B. [Pass/reject cavity arrangements and coupling loops](https://www.repeater-builder.com/antenna/pdf/emr-antenna-duplexer-manual.pdf)

**1031 · Diplexer.** Complementary low-pass and high-pass branches split frequency bands at a common port. Pins: COM, LOW, HIGH. First placement +101/+101/+101 B. [ARRL Antenna Book, transmission lines and matching networks](https://www.arrl.org/arrl-antenna-book)

![Triplexer, Tunable cavity resonator, Gas discharge arrestor, all sizes and weights on both papers](sheets/new-1032.png)

**1032 · Triplexer.** Three band-selective paths share one common feed. Pins: COM, LOW, MID, HIGH. First placement +126/+126/+126 B. [ARRL Antenna Book, transmission lines and matching networks](https://www.arrl.org/arrl-antenna-book)

**1033 · Tunable cavity resonator.** Coupling loops flank a grounded quarter-wave resonator and a tuning plunger. Pins: IN, OUT. First placement +112/+112/+112 B. [Pass/reject cavity arrangements and coupling loops](https://www.repeater-builder.com/antenna/pdf/emr-antenna-duplexer-manual.pdf)

**1034 · Gas discharge arrestor.** Two opposed electrodes and the gas dot distinguish a sealed GDT from an open-air gap. Pins: A, B. First placement +111/+111/+111 B. [IEC 60617, protective devices](https://webstore.iec.ch/en/publication/2723)

![Quarter-wave shorted-stub arrestor, Metal-oxide varistor, Bidirectional TVS, all sizes and weights on both papers](sheets/new-1035.png)

**1035 · Quarter-wave shorted-stub arrestor.** A shorted shunt stub is a DC return and an RF open at its quarter-wave design frequency. Pins: LINE, PROTECTED. First placement +96/+96/+96 B. [ARRL Antenna Book, transmission lines and matching networks](https://www.arrl.org/arrl-antenna-book)

**1036 · Metal-oxide varistor.** A diagonal nonlinear-characteristic bar crosses the resistive body. Pins: 1, 2. First placement +79/+79/+79 B. [IEC 60617, protective devices](https://webstore.iec.ch/en/publication/2723)

**1037 · Bidirectional TVS.** Opposed avalanche junctions protect both polarities. The MOV has its own distinct symbol. Pins: 1, 2. First placement +100/+100/+100 B. [IEC 60617, protective devices](https://webstore.iec.ch/en/publication/2723)

![Coax relay · SPDT, Coax antenna selector · four-way, T/R sequencer, all sizes and weights on both papers](sheets/new-1038.png)

**1038 · Coax relay · SPDT.** A single common contact selects two RF throws. A dashed linkage connects the coil to the armature. Pins: COM, NC, NO, C1, C2. First placement +136/+136/+136 B. [IEC 60617, switching devices](https://webstore.iec.ch/en/publication/2723)

**1039 · Coax antenna selector · four-way.** Four selectable output contacts surround the common wiper. Pins: COM, P1, P2, P3, P4. First placement +131/+131/+131 B. [IEC 60617, switching devices](https://webstore.iec.ch/en/publication/2723)

**1040 · T/R sequencer.** Three staggered edges sequence receiver mute, RF changeover and amplifier enable. Pins: PTT, RX MUTE, ANT, PA. First placement +133/+133/+133 B. [ARRL Handbook, repeaters and station control](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![Quadrature hybrid combiner, Isolated two-way power divider, Coax termination with return, all sizes and weights on both papers](sheets/new-1041.png)

**1041 · Quadrature hybrid combiner.** The four-port hybrid has two driven ports, a sum port and a separate isolation port. Pins: A, B, SUM, ISO. First placement +134/+134/+134 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**1042 · Isolated two-way power divider.** Two quarter-wave branches feed the outputs; an isolation resistor bridges them. Pins: COM, OUT1, OUT2. First placement +108/+108/+108 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**1043 · Coax termination with return.** The matched load exposes its RF return for wiring. Stock type 131 remains the one-port dummy load. Pins: RF, RET. First placement +78/+78/+78 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

## Racks

![19-inch open rack, 19-inch rack cabinet, 1U rack module, all sizes and weights on both papers](sheets/new-64.png)

**64 · 19-inch open rack.** Two exposed uprights, cross members and separate feet. First placement +91/+91/+91 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

**65 · 19-inch rack cabinet.** A full-height door, keyed handle and plinth enclose the rails. First placement +61/+61/+61 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

**66 · 1U rack module.** A full-width face with mounting ears, 1 rack unit. First placement +43/+43/+43 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

![2U rack module, 3U rack module, Outdoor enclosure, all sizes and weights on both papers](sheets/new-67.png)

**67 · 2U rack module.** A full-width face with mounting ears, 2 rack units. First placement +43/+43/+43 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

**68 · 3U rack module.** A full-width face with mounting ears, 3 rack units. First placement +43/+43/+43 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

**69 · Outdoor enclosure.** Sealed door, external hinges, latch and bottom cable glands. First placement +74/+77/+77 B. [NEMA 250, outdoor enclosure construction](https://www.nema.org/docs/default-source/standards-document-library/nema-250-2014-contents-and-scope.pdf)

![Rack shelf, all sizes and weights on both papers](sheets/new-70.png)

**70 · Rack shelf.** Folded tray, front lip and two mounting ears. First placement +53/+53/+53 B. [IEC 60297-3-100, 482.6 mm mounting dimensions](https://webstore.iec.ch/en/publication/1283)

## Repeater site

![Repeater controller, Combined TX/RX repeater, Cavity duplexer can set, all sizes and weights on both papers](sheets/new-71.png)

**71 · Repeater controller.** Control display, logic indicators and I/O connector. First placement +76/+76/+79 B. [ARRL Handbook, repeaters and station control](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**72 · Combined TX/RX repeater.** Separate exciter and receiver faces in a common chassis. First placement +97/+97/+117 B. [ARRL Handbook, repeaters and station control](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**73 · Cavity duplexer can set.** Three tuned cans, adjustable rods and coax jumpers stand for a multi-cavity installation. First placement +98/+98/+98 B. [Pass/reject cavity arrangements and coupling loops](https://www.repeater-builder.com/antenna/pdf/emr-antenna-duplexer-manual.pdf)

![Transmitter combiner, Receiver multicoupler, Isolator panel, all sizes and weights on both papers](sheets/new-74.png)

**74 · Transmitter combiner.** Several transmitter paths converge on one antenna port. First placement +80/+80/+77 B. [ARRL Handbook, receivers and RF power amplifiers](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**75 · Receiver multicoupler.** One antenna feed fans out to parallel receiver outputs. First placement +97/+97/+92 B. [ARRL Handbook, receivers and RF power amplifiers](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**76 · Isolator panel.** Ferrite section, directional through path and termination. First placement +87/+87/+87 B. [ARRL Handbook, receivers and RF power amplifiers](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![Link radio, Voice-over-IP node box, all sizes and weights on both papers](sheets/new-77.png)

**77 · Link radio.** One radio face and an outgoing link arrow. First placement +89/+89/+87 B. [ARRL Handbook, repeaters and station control](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**78 · Voice-over-IP node box.** Network jack, audio waveform and radio jack identify a radio-to-voice-network node. First placement +73/+73/+75 B. [Link-node hardware and the simplex / repeater interface](https://www.echolink.org/interfaces.htm)

## Power

![UPS, Battery bank, Rectifier / charger, all sizes and weights on both papers](sheets/new-79.png)

**79 · UPS.** Front display and battery-backed AC output. First placement +60/+63/+63 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**80 · Battery bank.** Three separate cells with visible intercell straps. First placement +80/+92/+95 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**81 · Rectifier / charger.** AC ripple on the input and DC bars on the output. First placement +72/+72/+74 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![Solar panel, Solar charge controller, Generator, all sizes and weights on both papers](sheets/new-82.png)

**82 · Solar panel.** Tilted cell grid on a supporting stand. First placement +61/+61/+61 B. [ARRL Handbook, power sources and storage](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**83 · Solar charge controller.** Display over three paired connection positions for array, battery and load. First placement +64/+67/+67 B. [ARRL Handbook, power sources and storage](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**84 · Generator.** Engine block and alternator in a portable tubular frame. First placement +97/+96/+91 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![Transfer switch, AC power distribution unit, DC distribution panel, all sizes and weights on both papers](sheets/new-85.png)

**85 · Transfer switch.** Two source contacts and a mechanical changeover feeding one load. First placement +56/+56/+58 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**86 · AC power distribution unit.** A rack strip of repeated AC outlet slots. First placement +79/+79/+79 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**87 · DC distribution panel.** Keyed two-pole DC outlets form horizontal pairs. First placement +79/+79/+91 B. [ARRL Handbook, power supplies and station power](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

## Network and data

![Router, Ethernet switch, Rack server, all sizes and weights on both papers](sheets/new-88.png)

**88 · Router.** Opposing routed paths distinguish the gateway from a switch. First placement +69/+69/+73 B. [ARRL Handbook, digital communications and networking](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**89 · Ethernet switch.** Repeated same-size Ethernet jacks across the face. First placement +70/+70/+70 B. [ARRL Handbook, digital communications and networking](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**90 · Rack server.** Hot-swap drive sleds and an intake grille. First placement +79/+85/+85 B. [ARRL Handbook, digital communications and networking](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![Single-board computer, TNC / packet modem, Sound-card interface, all sizes and weights on both papers](sheets/new-91.png)

**91 · Single-board computer.** Exposed processor, GPIO header and board-edge ports. First placement +70/+70/+79 B. [Single-board computer mechanical and connector drawings](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)

**92 · TNC / packet modem.** Serial packet transitions between a host port and a radio port. First placement +68/+68/+71 B. [ARRL Handbook, packet radio](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**93 · Sound-card interface.** Audio jacks flank an analogue waveform. First placement +90/+90/+80 B. [ARRL Handbook, station audio and interfacing](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

![GPS time reference, Mesh radio node, all sizes and weights on both papers](sheets/new-94.png)

**94 · GPS time reference.** A clock face and one-pulse-per-second output. First placement +79/+84/+84 B. [GPS timing and frequency reference](https://www.gps.gov/applications/timing/)

**95 · Mesh radio node.** Twin radiators and a triangular link graph identify a mesh node. First placement +57/+57/+59 B. [Amateur mesh node hardware and links](https://docs.arednmesh.org/)

## Site infrastructure

![Equipment shelter, Ground bus bar, Coax entry panel, all sizes and weights on both papers](sheets/new-96.png)

**96 · Equipment shelter.** Service door and side ventilation below the roofline. First placement +57/+62/+62 B. [ARRL Antenna Book, building antenna systems and towers](https://www.arrl.org/arrl-antenna-book)

**97 · Ground bus bar.** Bonding lugs share a bar supported on two standoffs. First placement +110/+110/+100 B. [Grounding and Bonding for the Radio Amateur](https://www.arrl.org/grounding-and-bonding-for-the-amateur)

**98 · Coax entry panel.** Bulkhead coax connectors in a bonded entrance plate. First placement +109/+109/+151 B. [Grounding and Bonding for the Radio Amateur](https://www.arrl.org/grounding-and-bonding-for-the-amateur)

![Cable ladder, Tower base, all sizes and weights on both papers](sheets/new-99.png)

**99 · Cable ladder.** Parallel stringers joined by regularly spaced rungs. First placement +55/+55/+55 B. [ARRL Antenna Book, building antenna systems and towers](https://www.arrl.org/arrl-antenna-book)

**100 · Tower base.** Lattice feet and anchor bolts land in a concrete foundation. First placement +67/+67/+67 B. [ARRL Antenna Book, building antenna systems and towers](https://www.arrl.org/arrl-antenna-book)

## Ham equipment

![Transmitting triode, all sizes and weights on both papers](sheets/new-101.png)

**101 · Transmitting triode.** 3-500Z side elevation and terminal diagram. The finned anode connects only to the top cap. The G leader joins the three grid terminals (2, 3, 4); the two separate lower contacts are filament (1, 5). First placement +178/+184/+184 B. [3-500Z envelope and base drawing](https://frank.pocnet.net/sheets/088/3/3-500Z.pdf)

## RF hardware

![Coax gas arrestor, Shorted coax stub, Coax transfer relay, all sizes and weights on both papers](sheets/new-102.png)

**102 · Coax gas arrestor.** Two inline coax connectors, a replaceable gas capsule and a separate bonding lug. First placement +61/+64/+75 B. [IEC 60617, protective devices](https://webstore.iec.ch/en/publication/2723)

**103 · Shorted coax stub.** A long capped side arm on the through-line tee identifies a quarter-wave shunt stub. First placement +48/+54/+54 B. [ARRL Antenna Book, transmission lines and matching networks](https://www.arrl.org/arrl-antenna-book)

**104 · Coax transfer relay.** A common socket faces two switched sockets; a separate pair of control posts drives the coil. First placement +82/+82/+85 B. [IEC 60617, switching devices](https://webstore.iec.ch/en/publication/2723)

![Coax termination plug, Coax power divider, all sizes and weights on both papers](sheets/new-105.png)

**105 · Coax termination plug.** A single coax plug ends in a compact finned load without a through connector. First placement +70/+70/+73 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)

**106 · Coax power divider.** One common connector feeds two equal output sockets through a symmetric divider. First placement +71/+71/+82 B. [ARRL Handbook, RF design and test equipment](https://home.arrl.org/PRODUCTFILES/2003373106/Handbook%20100%20Table%20of%20Contents.pdf)
