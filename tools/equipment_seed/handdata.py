"""Hand-curated entries for the SCRIBE equipment dictionary (everything that is not scraped from RigPix).

Every row carries a source URL. A numeric field is filled only when the source states it; otherwise it is
left blank. Sources: manufacturer pages and datasheets (Times Microwave, Rohn, Hy-Gain manuals, Lab599,
KiwiSDR, RX-888 vendors), project home pages for software.
"""

# ---------------------------------------------------------------- extra rigs (not in RigPix) -------------------
# make, model, type, bands_raw, modes_raw, max_power_w, year_from, source_url, note
EXTRA_RIGS = [
    ("Lab599", "TX-500 Discovery", "HF transceiver", "160-6 m (RX 0.5-56 MHz)", "all modes", 10, "",
     "https://lab599.com/", "Portable QRP. Source states 160-6 m, all modes, 10 W"),
    ("Lab599", "TX-500MP", "HF transceiver", "160-6 m (RX 0.5-56 MHz)", "all modes", 10, "",
     "http://lab599.com/products/tproduct/506522908-156161928462-tx-500mp", "7 W on 45-56 MHz"),
    ("QRP Labs", "QMX+", "HF transceiver", "160-6 m", "multi-mode", "", "",
     "https://www.qrp-labs.com/qmx.html", "Kit. Page title: 160-6m multi-mode transceiver"),
    ("QRP Labs", "QMX", "HF transceiver", "", "", "", "",
     "https://www.qrp-labs.com/qmx.html", "Multi-band transceiver kit"),
    ("QRP Labs", "QDX", "HF transceiver", "", "digital", "", "",
     "https://www.qrp-labs.com/qdx.html", "Digital transceiver kit"),
    ("QRP Labs", "QDX-M", "HF transceiver", "", "digital", 5, "",
     "https://www.qrp-labs.com/qdx.html", "5 W digital transceiver"),
    ("QRP Labs", "QCX-mini", "HF transceiver", "", "CW", 5, "",
     "https://www.qrp-labs.com/qcxmini.html", "5 W CW transceiver kit"),
    ("QRP Labs", "QCX+", "HF transceiver", "", "CW", 5, "",
     "https://www.qrp-labs.com/qcx.html", "5 W CW transceiver kit"),
    ("KiwiSDR", "KiwiSDR 2", "SDR receiver", "0.01-30 MHz", "AM / SSB / CW / FM (browser)", "", "",
     "https://www.wimo.com/en/kiwisdr-2", "14-bit ADC, up to 4 simultaneous users, GPS"),
    ("RX-888", "RX-888 MkII", "SDR receiver", "0.001-64 / 64-1700 MHz", "", "", "",
     "https://hamimports.com/radio/rx-888-mk-ii/", "16-bit LTC2208 at 130 MSPS; 64 MHz (HF) and 10 MHz (VHF) real-time bandwidth"),
]

# ---------------------------------------------------------------- computers (generic classes) ------------------
# name, class, os, cpu_class, ram, interfaces, source_url, note
COMPUTERS = [
    ("Windows desktop PC", "desktop", "Windows", "x86-64", "", "USB;serial;soundcard;Ethernet;WiFi", "", "generic class"),
    ("Windows laptop", "laptop", "Windows", "x86-64", "", "USB;soundcard;Ethernet;WiFi;Bluetooth", "", "generic class"),
    ("Windows tablet", "tablet", "Windows", "x86-64", "", "USB;WiFi;Bluetooth", "", "generic class"),
    ("Windows on ARM laptop", "laptop", "Windows", "ARM64", "", "USB;WiFi;Bluetooth", "", "generic class"),
    ("Linux desktop PC", "desktop", "Linux", "x86-64", "", "USB;serial;soundcard;Ethernet;WiFi", "", "generic class"),
    ("Linux laptop", "laptop", "Linux", "x86-64", "", "USB;soundcard;Ethernet;WiFi;Bluetooth", "", "generic class"),
    ("Mac (Apple silicon)", "desktop/laptop", "macOS", "ARM64", "", "USB;soundcard;Ethernet;WiFi;Bluetooth", "", "generic class"),
    ("Mac (Intel)", "desktop/laptop", "macOS", "x86-64", "", "USB;soundcard;Ethernet;WiFi;Bluetooth", "", "generic class"),
    ("Chromebook", "laptop", "ChromeOS", "", "", "USB;WiFi;Bluetooth", "", "generic class"),
    ("Mini PC (NUC class)", "mini PC", "", "x86-64", "", "USB;Ethernet;WiFi", "", "generic class"),
    ("Android phone", "phone", "Android", "ARM64", "", "USB-OTG;WiFi;Bluetooth;GPS", "", "generic class"),
    ("Android tablet", "tablet", "Android", "ARM64", "", "USB-OTG;WiFi;Bluetooth;GPS", "", "generic class"),
    ("iPhone", "phone", "iOS", "ARM64", "", "WiFi;Bluetooth;GPS", "", "generic class"),
    ("iPad", "tablet", "iPadOS", "ARM64", "", "USB-C;WiFi;Bluetooth", "", "generic class"),
    ("Raspberry Pi 5", "SBC", "Linux", "ARM64 (Cortex-A76, BCM2712)", "1;2;4;8;16 GB", "USB;Ethernet;WiFi;Bluetooth;GPIO",
     "https://www.raspberrypi.com/products/raspberry-pi-5/", "BCM2712 quad-core 64-bit Cortex-A76 at 2.4 GHz"),
    ("Raspberry Pi 4 Model B", "SBC", "Linux", "ARM64 (Cortex-A72, BCM2711)", "", "USB;Ethernet;WiFi;Bluetooth;GPIO",
     "https://www.raspberrypi.com/products/raspberry-pi-4-model-b/specifications/", "BCM2711 quad-core Cortex-A72 at 1.8 GHz. RAM options not recorded"),
    ("Raspberry Pi 3 Model B+", "SBC", "Linux", "ARM64 (Cortex-A53, BCM2837B0)", "1 GB", "USB;Ethernet;WiFi;Bluetooth;GPIO",
     "https://www.raspberrypi.com/news/raspberry-pi-product-series-explained/", "BCM2837B0 quad-core Cortex-A53"),
    ("Raspberry Pi Zero 2 W", "SBC", "Linux", "ARM64 (Cortex-A53, RP3A0)", "512 MB", "USB;WiFi;Bluetooth;GPIO",
     "https://pip-assets.raspberrypi.com/categories/584-raspberry-pi-zero-2-w/documents/RP-008359-DS-1-raspberry-pi-zero-2-w-product-brief.pdf",
     "RP3A0 SiP: BCM2710A1 quad-core Cortex-A53 at 1 GHz"),
    ("Raspberry Pi (other model)", "SBC", "Linux", "", "", "USB;GPIO", "", "generic class"),
    ("Orange Pi / other ARM SBC", "SBC", "Linux", "ARM64", "", "USB;Ethernet;GPIO", "", "generic class"),
    ("BeagleBone class SBC", "SBC", "Linux", "ARM32", "", "USB;Ethernet;GPIO", "", "generic class (KiwiSDR 2 is built on a BeagleBone)"),
    ("x86 single-board computer", "SBC", "", "x86-64", "", "USB;Ethernet", "", "generic class"),
    ("ESP32 microcontroller board", "microcontroller", "", "", "", "WiFi;Bluetooth;GPIO", "", "generic class (Meshtastic boards use ESP32 or nRF52)"),
    ("nRF52 microcontroller board", "microcontroller", "", "", "", "Bluetooth;GPIO", "", "generic class (Meshtastic boards use ESP32 or nRF52)"),
    ("Arduino class board", "microcontroller", "", "", "", "GPIO;serial", "", "generic class"),
    ("Server / VPS", "server", "Linux", "x86-64", "", "Ethernet", "", "generic class (gateways, Pat, Winlink CMS tools)"),
]

# ---------------------------------------------------------------- antenna types (taxonomy, no gain claims) ------
# name, family, directivity, parameters that apply, note
ANTENNA_TYPES = [
    ("Dipole", "wire", "bidirectional", "bands;height;length", "half-wave, centre fed"),
    ("Inverted-V", "wire", "bidirectional", "bands;height;length", "dipole with centre raised and ends drooped"),
    ("Folded dipole", "wire", "bidirectional", "bands;height", ""),
    ("Off-centre-fed dipole (OCF / Windom)", "wire", "bidirectional", "bands;height;length", ""),
    ("End-fed half wave (EFHW)", "wire", "bidirectional", "bands;height;length", "needs a matching transformer"),
    ("End-fed long wire", "wire", "", "bands;height;length", "random wire or long wire with tuner"),
    ("G5RV", "wire", "bidirectional", "bands;height;length", ""),
    ("Doublet / ladder-line fed dipole", "wire", "bidirectional", "bands;height;length", ""),
    ("Multiband trap dipole", "wire", "bidirectional", "bands;height;length", ""),
    ("Sloper", "wire", "", "bands;height;length", ""),
    ("Loop (full-wave wire)", "wire", "", "bands;height;length", "delta, quad or horizontal loop of wire"),
    ("Rhombic", "wire", "directional", "bands;height;length", ""),
    ("Beverage", "receive", "directional", "bands;length;height", "low-band receiving antenna"),
    ("Receive loop (small)", "receive", "", "bands;height", ""),
    ("Active receive probe/whip", "receive", "omni", "bands;height", ""),
    ("Magnetic loop (magloop)", "loop", "bidirectional", "bands;height;diameter", "small transmitting loop"),
    ("Vertical (quarter-wave, ground mounted)", "vertical", "omni", "bands;height;radials", ""),
    ("Ground plane", "vertical", "omni", "bands;height;radials", "vertical with radials"),
    ("Trap / multiband vertical", "vertical", "omni", "bands;height;radials", ""),
    ("Half-wave vertical (end-fed)", "vertical", "omni", "bands;height", ""),
    ("J-pole", "vertical", "omni", "bands;height", ""),
    ("Slim Jim", "vertical", "omni", "bands;height", ""),
    ("Collinear vertical", "vertical", "omni", "bands;height;gain", "VHF/UHF base station antenna"),
    ("Discone", "vertical", "omni", "bands;height", "wideband"),
    ("Mobile whip (HF)", "mobile", "omni", "bands;height", ""),
    ("Mobile whip (VHF/UHF)", "mobile", "omni", "bands;gain", ""),
    ("Screwdriver antenna", "mobile", "omni", "bands;height", ""),
    ("Handheld rubber duck", "mobile", "omni", "bands", ""),
    ("Yagi-Uda", "beam", "directional", "bands;elements;boom;gain;height", "n-element parasitic beam"),
    ("Log-periodic dipole array (LPDA)", "beam", "directional", "bands;elements;boom;gain;height", ""),
    ("Quad (cubical quad)", "beam", "directional", "bands;elements;boom;gain;height", ""),
    ("Moxon rectangle", "beam", "directional", "bands;height", ""),
    ("Hex beam", "beam", "directional", "bands;elements;height", ""),
    ("Delta loop beam", "beam", "directional", "bands;elements;height", ""),
    ("Lazy H / phased array", "beam", "directional", "bands;elements;height", ""),
    ("Turnstile", "satellite", "", "bands;height", ""),
    ("Quadrifilar helix (QFH)", "satellite", "", "bands;height", "weather satellite receiving"),
    ("Eggbeater", "satellite", "", "bands;height", ""),
    ("Handheld Arrow-style Yagi (satellite)", "satellite", "directional", "bands;elements;gain", ""),
    ("Parabolic dish", "microwave", "directional", "bands;gain;diameter", ""),
    ("Patch / panel antenna", "microwave", "directional", "bands;gain", ""),
    ("Helical antenna", "microwave", "directional", "bands;gain", ""),
    ("LoRa / Meshtastic stub or whip", "mobile", "omni", "bands;gain", "868/915 MHz class antennas on mesh nodes"),
    ("NVIS loop / dipole (low)", "wire", "", "bands;height", ""),
    ("T2FD", "wire", "", "bands;height;length", "terminated tilted folded dipole"),
]

# ---------------------------------------------------------------- towers and masts ------------------------------
# name, kind, face_width_in, section_ft, std_guyed_height_ft, source_url, note
TOWERS = [
    ("Rohn 25G", "guyed lattice tower", "11.25", "10;7", "190", "https://rohnnet.com/wp-content/uploads/2025/09/68bb2b09d3366_Guyed_Towers_25G_26-46.pdf",
     "Equilateral triangle, 11 1/4 in. Standard designs: guyed to 190 ft, bracketed 100 ft, self-supporting 40 ft (2015 catalog)"),
    ("Rohn 45G", "guyed lattice tower", "16.75", "10;20", "300", "https://rohnnet.com/wp-content/uploads/2025/09/68bb2b09e8e23_Guyed_Towers_45G_48-71.pdf",
     "Equilateral triangle, 16 3/4 in. 10 ft sections (20 ft solid sections on order). Guyed to 300 ft, bracketed 100 ft, self-supporting 45 ft"),
    ("Rohn 55G", "guyed lattice tower", "17", "10", "400", "https://rohnnet.com/wp-content/uploads/2025/09/68bb2b0a2a722_Guyed_Towers_55G_102-122.pdf",
     "Equilateral triangle, 17 in. Guyed to 400 ft, bracketed 100 ft, self-supporting 60 ft"),
    ("Guyed lattice tower (other)", "guyed lattice tower", "", "", "", "", "generic class"),
    ("Self-supporting lattice tower", "self-supporting tower", "", "", "", "", "generic class"),
    ("Crank-up tower", "crank-up tower", "", "", "", "", "generic class"),
    ("Tilt-over crank-up tower", "tilt-over tower", "", "", "", "", "generic class"),
    ("Tilt-over mast / tilt base", "tilt-over tower", "", "", "", "", "generic class"),
    ("Telescoping push-up mast", "push-up mast", "", "", "", "", "generic class"),
    ("Fiberglass telescoping pole", "push-up mast", "", "", "", "", "generic class (portable / field day)"),
    ("Guyed steel mast", "mast", "", "", "", "", "generic class"),
    ("TV mast / chimney mount", "mast", "", "", "", "", "generic class"),
    ("Roof tripod", "roof mount", "", "", "", "", "generic class"),
    ("Wall bracket / eave mount", "roof mount", "", "", "", "", "generic class"),
    ("Monopole", "monopole", "", "", "", "", "generic class"),
    ("Tree / rope support", "other", "", "", "", "", "generic class"),
    ("Trailer / mobile mast", "mobile mast", "", "", "", "", "generic class (COW, field day trailer)"),
]

# ---------------------------------------------------------------- rotators with sourced specs ------------------
# make, model, type, wind_in_tower, wind_outside, effective_moment_ftlb, vertical_load_kg, vertical_momentary_kg,
# mast_od_mm, wind_unit, source_url, note
HAMIV = "https://www.qsl.net/w8rid/Manuals/Rotors/HAM-IV.pdf"
T2X = "https://qrzcq.com/pub/RADIO_MANUALS/HY_GAIN/HY-GAIN--T-2XX-ROTATOR.pdf"
NV = "https://www.nutsvolts.com/magazine/article/rotators"
YG = "https://yaesu.com/jp/en/products/ama_cpro.html"
ROTATORS_SRC = [
    ("Hy-Gain", "HAM-IV", "azimuth", "15 ft2", "7.5 ft2", "2800", "", "", "52", HAMIV,
     "Max mast 2 1/16 in. Manual lists wind surface area, effective moment, brake: no vertical load rating"),
    ("Hy-Gain", "T2X Tailtwister", "azimuth", "20 ft2", "10 ft2", "3400", "", "", "52", T2X,
     "Max mast 2 1/16 in. Manual does not state a vertical load rating"),
    ("Hy-Gain", "CD-45II", "azimuth", "8.5 ft2", "5 ft2", "1200", "", "", "", NV, "From the ARRL table reproduced by Nuts & Volts"),
    ("Hy-Gain", "AR-40", "azimuth", "3 ft2", "1.5 ft2", "300", "", "", "", NV, "From the ARRL table reproduced by Nuts & Volts"),
    ("Yaesu", "G-450A", "azimuth", "1 m2", "", "", "100", "300", "32-63", "https://yaesu.com/Files/4CB6273C-1018-01AF-FA4D504B591F641A/G-450A%20Operating%20Manual.pdf", "Continuous / momentary vertical load. Values quoted from the Yaesu manual via search; the PDF could not be re-downloaded from the build box"),
    ("Yaesu", "G-800DXA", "azimuth", "2 m2", "", "", "200", "800", "38-63", "https://www.yaesu.com/downloadFile.cfm?FileCatID=155&FileContentType=application%2Fpdf&FileID=16801&FileName=G-800DXA_1000DXA_2800DXA_OM_ENG_EAA67X101_2102B-BS.pdf", "As above"),
    ("Yaesu", "G-1000DXA", "azimuth", "2.2 m2", "", "", "200", "800", "38-63", "https://www.yaesu.com/downloadFile.cfm?FileCatID=155&FileContentType=application%2Fpdf&FileID=16801&FileName=G-800DXA_1000DXA_2800DXA_OM_ENG_EAA67X101_2102B-BS.pdf", "As above"),
    ("Yaesu", "G-2800DXA", "azimuth", "3 m2", "", "", "300", "1200", "48-63", "https://www.yaesu.com/downloadFile.cfm?FileCatID=155&FileContentType=application%2Fpdf&FileID=16801&FileName=G-800DXA_1000DXA_2800DXA_OM_ENG_EAA67X101_2102B-BS.pdf", "As above"),
]

# ---------------------------------------------------------------- feedline (Times Microwave datasheets) --------
TM = "https://timesmicrowave.com/wp-content/uploads/2024/04/lmr-complete-guide.pdf"
# name, kind, z_ohm, od_in, loss dB/100ft at 30, 50, 150, 450, 900 MHz, source, note
FEEDLINES = [
    ("LMR-195", "coax", 50, "0.195", (2.0, 2.5, 4.4, 7.8, 11.1), TM, "Times Microwave datasheet, 25 C, VSWR 1.0"),
    ("LMR-240", "coax", 50, "0.240", (1.3, 1.7, 3.0, 5.3, 7.6), TM, "Times Microwave selection guide, 25 C"),
    ("LMR-400", "coax", 50, "0.405", (0.7, 0.9, 1.5, 2.7, 3.9), "https://timesmicrowave.com/wp-content/uploads/2022/06/lmr-400-datasheet.pdf", "Times Microwave datasheet, 25 C, VSWR 1.0"),
    ("LMR-600", "coax", 50, "0.590", (0.4, 0.5, 1.0, 1.7, 2.5), "https://www.timesmicrowave.com/wp-content/uploads/2022/06/wc19-complete-LMR-catalog.pdf", "Times Microwave catalog, 25 C, VSWR 1.0"),
    ("LMR-900", "coax", 50, "0.870", (0.288, 0.374, 0.658, 1.17, 1.70), TM, "Times Microwave selection guide, 25 C"),
    ("LMR-1200", "coax", 50, "1.200", (0.209, 0.272, 0.481, 0.864, 1.27), TM, "Times Microwave selection guide, 25 C"),
    ("RG-213 / RG-214", "coax", 50, "0.405", (1.2, 1.6, 2.8, 5.2, 8.0), TM, "Competitor's data as published in the Times selection guide"),
    ("RG-8X", "coax", 50, "0.242", (2.0, 2.5, 4.7, 8.6, 12.8), TM, "Competitor's data as published in the Times selection guide"),
    ("RG-58", "coax", 50, "0.195", (2.5, 3.1, 6.2, 10.6, 16.5), TM, "Competitor's data as published in the Times selection guide"),
    ("1/2 in. LDF hardline (Andrew-type, 1/2 in.)", "hardline", 50, "0.630", (0.369, 0.479, 0.845, 1.51, 2.21), TM, "Times LDF-class column of the selection guide (the guide lists it as 1/2 in. LDF)"),
    ("Belden 9913 / 9913F7", "coax", 50, "", None, "", "type only, loss not recorded"),
    ("RG-174", "coax", 50, "", None, "", "type only, loss not recorded"),
    ("RG-6 (75 ohm)", "coax", 75, "", None, "", "type only"),
    ("RG-59 (75 ohm)", "coax", 75, "", None, "", "type only"),
    ("Ladder line 450 ohm", "open wire", 450, "", None, "", "type only (balanced line)"),
    ("Ladder line 300 ohm (twin-lead)", "twin lead", 300, "", None, "", "type only (balanced line)"),
    ("Ladder line 600 ohm", "open wire", 600, "", None, "", "type only (balanced line)"),
    ("Cat5e / Cat6 Ethernet", "data", "", "", None, "", "type only"),
    ("Other coax", "coax", 50, "", None, "", "generic"),
]

# ---------------------------------------------------------------- interfaces ------------------------------------
# make, model, kind, url, note
INTERFACES = [
    ("Tigertronics", "SignaLink USB", "soundcard interface", "https://www.tigertronics.com/slusbmain.htm", ""),
    ("Digirig", "Digirig Mobile", "soundcard + CAT interface", "https://digirig.net/", ""),
    ("Digirig", "Digirig Lite", "soundcard interface", "https://digirig.net/", ""),
    ("West Mountain Radio", "RIGblaster Advantage", "soundcard interface", "https://www.westmountainradio.com/", ""),
    ("West Mountain Radio", "RIGblaster nomic", "soundcard interface", "https://www.westmountainradio.com/", ""),
    ("MFJ", "MFJ-1204", "soundcard interface", "https://www.mfjenterprises.com/", ""),
    ("microHAM", "USB Interface III", "soundcard + CAT interface", "https://www.microham.com/", ""),
    ("Yaesu", "SCU-17", "USB interface", "https://www.yaesu.com/", "CAT and audio for FT-DX/FT-991 class rigs"),
    ("Icom", "CT-17", "CI-V level converter", "https://www.icomamerica.com/", ""),
    ("NW Digital Radio", "DRAWS HAT", "Raspberry Pi radio HAT", "https://nw-digital-radio.com/", ""),
    ("Mobilinkd", "TNC4", "Bluetooth TNC", "https://www.mobilinkd.com/", ""),
    ("Kantronics", "KPC-3+", "TNC", "https://www.kantronics.com/", ""),
    ("Byonics", "TinyTrak4", "APRS tracker/TNC", "https://www.byonics.com/", ""),
    ("K1EL", "WinKeyer USB", "CW keyer", "https://www.k1el.com/", ""),
    ("SCS", "PTC-IIIusb", "PACTOR modem", "https://www.p4dragon.com/", ""),
    ("SCS", "P4dragon DR-7800", "PACTOR modem", "https://www.p4dragon.com/", ""),
    ("RigExpert", "TI-8000", "USB interface", "https://rigexpert.com/", ""),
    ("RigExpert", "AA-35 ZOOM", "antenna analyzer", "https://rigexpert.com/", ""),
    ("NanoVNA", "NanoVNA-H4", "vector network analyzer", "https://nanovna.com/", ""),
    ("AIOC", "All-In-One-Cable", "USB audio/serial cable", "https://github.com/skuep/AIOC", ""),
]

# ---------------------------------------------------------------- digital modes ---------------------------------
# name, family, url
MODES = [
    ("CW", "Morse", "https://en.wikipedia.org/wiki/Morse_code"), ("SSB voice", "analog voice", ""),
    ("AM voice", "analog voice", ""), ("FM voice", "analog voice", ""),
    ("FT8", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"), ("FT4", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"),
    ("JT65", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"), ("JT9", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"),
    ("WSPR", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"), ("FST4", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"),
    ("Q65", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"), ("MSK144", "WSJT", "https://wsjtx.github.io/wsjtx/index.html"),
    ("JS8", "JS8Call", "http://js8call.com/"),
    ("PSK31", "PSK", ""), ("PSK63", "PSK", ""), ("PSK125", "PSK", ""), ("RTTY", "FSK", ""),
    ("Olivia", "MFSK", ""), ("MFSK16", "MFSK", ""), ("Contestia", "MFSK", ""), ("DominoEX", "MFSK", ""),
    ("THOR", "MFSK", ""), ("FSQ", "MFSK", ""), ("Hellschreiber", "FSK", ""), ("SSTV", "image", ""),
    ("FreeDV", "digital voice", "https://freedv.org/"), ("VARA HF", "Winlink", "https://rosmodem.wordpress.com/"),
    ("VARA FM", "Winlink", "https://rosmodem.wordpress.com/"), ("VARA SAT", "Winlink", "https://rosmodem.wordpress.com/"),
    ("ARDOP", "Winlink", "https://winlink.org/"), ("PACTOR", "Winlink", "https://www.p4dragon.com/"),
    ("Winlink packet (AX.25)", "Winlink", "https://winlink.org/"), ("Packet 1200 baud AFSK", "packet", ""),
    ("Packet 9600 baud", "packet", ""), ("APRS", "packet", ""), ("LoRa APRS", "LoRa", ""),
    ("Meshtastic", "LoRa", "https://meshtastic.org/"), ("MeshCore", "LoRa", ""),
    ("D-STAR", "digital voice", ""), ("DMR", "digital voice", ""), ("Yaesu System Fusion (C4FM)", "digital voice", ""),
    ("P25", "digital voice", ""), ("NXDN", "digital voice", ""), ("M17", "digital voice", "https://m17project.org/"),
    ("SCRIBE", "image / graphics", "https://github.com/mattdrum/Scribe"),
]

# ---------------------------------------------------------------- software (modes verified against the page) ----
# name, category, url, modes claimed (checked against the fetched page; unverified ones are dropped)
SOFTWARE = [
    ("WSJT-X", "digital modes", "https://wsjtx.github.io/wsjtx/index.html", "FT8;FT4;JT65;JT9;WSPR;MSK144;Q65;FST4"),
    ("JTDX", "digital modes", "https://jtdx.tech/", "FT8;FT4;JT65;JT9"),
    ("MSHV", "digital modes", "https://lz2hv.org/mshv", "FT8;FT4;MSK144"),
    ("JS8Call", "digital modes", "http://js8call.com/", "JS8"),
    ("fldigi", "digital modes", "http://www.w1hkj.com/", "PSK31;RTTY;Olivia;MFSK;THOR;Hellschreiber;DominoEX;Contestia"),
    ("FLrig", "rig control", "http://www.w1hkj.com/", ""),
    ("FLmsg", "forms/messaging", "http://www.w1hkj.com/", ""),
    ("FLAMP", "file transfer", "http://www.w1hkj.com/", ""),
    ("GridTracker", "digital modes helper", "https://gridtracker.org/", ""),
    ("FreeDV", "digital voice", "https://freedv.org/", "FreeDV"),
    ("Winlink Express", "email", "https://winlink.org/WinlinkExpress", "VARA HF;VARA FM;ARDOP;PACTOR"),
    ("VARA HF/FM modem", "modem", "https://rosmodem.wordpress.com/", "VARA HF;VARA FM"),
    ("Pat (Winlink client)", "email", "https://getpat.io/", "ARDOP;VARA"),
    ("Direwolf", "packet/APRS", "https://github.com/wb2osz/direwolf", "APRS"),
    ("SoundModem", "packet/APRS", "https://www.cantab.net/users/john.wiseman/Documents/SoundModem.html", ""),
    ("YAAC", "APRS", "https://www.ka2ddo.org/ka2ddo/YAAC.html", "APRS"),
    ("Xastir", "APRS", "https://xastir.org/", "APRS"),
    ("APRSdroid", "APRS", "https://aprsdroid.org/", "APRS"),
    ("N1MM Logger+", "logging/contest", "https://n1mm.hamdocs.com/", ""),
    ("Log4OM", "logging", "https://www.log4om.com/", ""),
    ("Ham Radio Deluxe", "logging/rig control", "https://www.hamradiodeluxe.com/", ""),
    ("DXLab Suite", "logging", "https://www.dxlabsuite.com/", ""),
    ("N3FJP Software", "logging/contest", "https://www.n3fjp.com/", ""),
    ("Win-Test", "contest logging", "https://www.win-test.com/", ""),
    ("CQRLOG", "logging", "https://www.cqrlog.com/", ""),
    ("QLog", "logging", "https://github.com/foldynl/QLog", ""),
    ("Cloudlog", "logging", "https://www.magicbug.co.uk/cloudlog/", ""),
    ("TQSL (LoTW)", "logging", "https://www.arrl.org/tqsl-download", ""),
    ("HamClock", "propagation display", "https://www.clearskyinstitute.com/ham/HamClock/", ""),
    ("Hamlib (rigctld)", "rig control", "https://hamlib.github.io/", ""),
    ("Omni-Rig", "rig control", "https://www.dxatlas.com/omnirig/", ""),
    ("SDR++", "SDR", "https://www.sdrpp.org/", ""),
    ("SDR#", "SDR", "https://airspy.com/download/", ""),
    ("GQRX", "SDR", "https://gqrx.dk/", ""),
    ("SDRuno", "SDR", "https://www.sdrplay.com/sdruno/", ""),
    ("SDR Console", "SDR", "https://www.sdr-radio.com/", ""),
    ("HDSDR", "SDR", "https://www.hdsdr.de/", ""),
    ("CubicSDR", "SDR", "https://cubicsdr.com/", ""),
    ("OpenWebRX", "SDR", "https://www.openwebrx.de/", ""),
    ("Thetis", "SDR transceiver", "https://github.com/ramdor/Thetis", ""),
    ("SmartSDR", "SDR transceiver", "https://www.flexradio.com/software/", ""),
    ("CHIRP", "radio programming", "https://chirpmyradio.com/", ""),
    ("RT Systems programming", "radio programming", "https://www.rtsystemsinc.com/", ""),
    ("Meshtastic firmware/apps", "mesh", "https://meshtastic.org/", "Meshtastic"),
    ("MeshCore firmware/apps", "mesh", "https://meshcore.co.uk/", ""),
    ("Pi-Star", "hotspot", "https://www.pistar.uk/", "D-STAR;DMR;P25;NXDN"),
    ("Gpredict", "satellite tracking", "https://gpredict.oz9aec.net/", ""),
    ("EZNEC", "antenna modeling", "https://www.eznec.com/", ""),
    ("4nec2", "antenna modeling", "https://www.qsl.net/4nec2/", ""),
    ("MMANA-GAL", "antenna modeling", "https://hamsoft.ca/pages/mmana-gal.php", ""),
    ("xnec2c", "antenna modeling", "https://www.xnec2c.org/", ""),
    ("EchoLink", "VoIP", "https://www.echolink.org/", ""),
    ("AllStarLink", "VoIP", "https://www.allstarlink.org/", ""),
    ("QSSTV", "SSTV", "https://users.telenet.be/on4qz/qsstv/", "SSTV"),
    ("MMSSTV", "SSTV", "https://hamsoft.ca/pages/mmsstv.php", "SSTV"),
    ("CW Skimmer", "CW decoding", "https://www.dxatlas.com/cwskimmer/", ""),
    ("SCRIBE viewer", "graphics", "https://github.com/mattdrum/Scribe", "SCRIBE"),
]


# ---------------------------------------------------------------- Meshtastic / LoRa nodes and RTL-SDR (names from vendor/project pages)
MESH_URL = "https://meshtastic.org/docs/hardware/devices/"
# make, model, note. Bands depend on the LoRa region setting; no radio specs are recorded unless the page gives them.
MESHTASTIC = [
    ("RAK Wireless", "RAK4631 (WisBlock core)", "MCU nRF52840, radio SX1262 (Meshtastic hardware table)"),
    ("RAK Wireless", "RAK11310 (WisBlock core)", "MCU RP2040, radio SX1262 (Meshtastic hardware table)"),
    ("RAK Wireless", "RAK3312 (WisBlock core)", "MCU ESP32-S3, radio SX1262 (Meshtastic hardware table)"),
    ("Heltec", "WiFi LoRa 32 V3", ""), ("Heltec", "WiFi LoRa 32 V4", ""), ("Heltec", "Wireless Stick Lite V3", ""),
    ("Heltec", "Wireless Tracker", ""), ("Heltec", "Mesh Node T114", ""), ("Heltec", "Wireless Paper", ""),
    ("LILYGO", "T-Beam Supreme", ""), ("LILYGO", "T-Beam 1W", ""), ("LILYGO", "T-Echo", ""), ("LILYGO", "T-Echo Plus", ""),
    ("LILYGO", "T-Deck", ""), ("LILYGO", "T-Deck Pro", ""), ("LILYGO", "T-LoRa Pager", ""), ("LILYGO", "T-Watch S3", ""),
    ("LILYGO", "LoRa T3-S3", "Listed by Meshtastic as a community favourite"),
    ("B&Q Consulting", "Station Edition G2", "Listed by Meshtastic as a community favourite"),
    ("B&Q Consulting", "Nano Edition G2 Ultra", "Listed by Meshtastic as a community favourite"),
    ("Seeed Studio", "SenseCAP Card Tracker T1000-E", "Listed by Meshtastic as a community favourite"),
    ("Seeed Studio", "Wio Tracker L1", "Listed by Meshtastic as a community favourite"),
    ("Elecrow", "ThinkNode M1", ""), ("Elecrow", "ThinkNode M2", ""), ("Elecrow", "ThinkNode M3", ""),
    ("muzi works", "Muzi Base Uno", ""), ("muzi works", "Muzi Base Duo", ""),
]
for _mk, _md, _nt in MESHTASTIC:
    EXTRA_RIGS.append((_mk, _md, "LoRa node", "", "LoRa (Meshtastic)", "", "", MESH_URL, _nt))
EXTRA_RIGS.append(("RTL-SDR Blog", "RTL-SDR Blog V4", "SDR receiver", "", "", "", "", "https://www.rtl-sdr.com/v4/",
                   "RTL2832U-based dongle with HF direct-sampling path (page: no need to activate direct sampling mode for HF)"))
EXTRA_RIGS.append(("RTL-SDR Blog", "RTL-SDR Blog V3", "SDR receiver", "", "", "", "", "https://www.rtl-sdr.com/buy-rtl-sdr-dvb-t-dongles/",
                   "RTL2832U-based dongle, software-switchable bias tee"))
