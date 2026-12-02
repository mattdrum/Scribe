"""Link presets (MTU of the application payload we may put on the link) and LoRa airtime.

All numbers carry their source. MTU = the largest PARTS packet (our bytes) a link will carry end to
end. Everything is a parameter: pass an int instead of a preset name for any other link.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

# ----------------------------------------------------------------------------- MTU presets
@dataclass(frozen=True)
class Preset:
    name: str
    mtu: int                 # bytes of application payload per packet
    note: str                # how the number was derived
    source: str              # where it is documented
    armor: str = "binary"    # "binary" or "ascii85" (text-only links such as APRS messages)
    lossy_default: str = "direct"   # how NACKs are normally addressed on this link

PRESETS = {
    "meshtastic": Preset(
        "meshtastic", 225,
        "Data.payload field is capped at 233 B (DATA_PAYLOAD_LEN), but the whole encoded Data message "
        "(portnum 3 B for a port >= 128, payload tag+length 3 B, bitfield 2 B) must also fit 233 B on the "
        "stock Android client, so 233 - 8 = 225 B is what a PARTS packet may carry on a private port. "
        "The LoRa frame limit is 255 B = 16 B mesh header + 239 B Data, so 225 is also safe in the firmware.",
        "meshtastic/protobufs mesh.proto Constants.DATA_PAYLOAD_LEN = 233; firmware src/mesh/generated/"
        "meshtastic/mesh.pb.h (PB_BYTES_ARRAY_T(233)); TAKPacket-SDK WIRE_FORMAT.md (225 B plain channel, "
        "220 B with AES-CCM tag, 166 B signed)"),
    "meshcore": Preset(
        "meshcore", 165,
        "Packet payload is capped at MAX_PACKET_PAYLOAD = 184 B. A group datagram (PAYLOAD_TYPE_GRP_DATA) spends "
        "1 B channel hash + 2 B MAC and the AES-128 block padding (16 B) + 3 B (data type u16, length u8) "
        "inside the ciphertext, leaving MAX_GROUP_DATA_LENGTH = 184 - 16 - 3 = 165 B for our bytes. "
        "(RAW_CUSTOM allows up to 184 B but has no encryption or authentication defined.)",
        "MeshCore src/MeshCore.h (MAX_PACKET_PAYLOAD 184, MAX_GROUP_DATA_LENGTH, MAX_TRANS_UNIT 255); "
        "docs/payloads.md 'Group datagram'; companion_radio CMD_SEND_CHANNEL_DATA rejects payload_len > 165; "
        "docs/number_allocations.md (data-type 0xFF00-0xFFFF is the free dev range)"),
    "aprs": Preset(
        "aprs", 53,
        "APRS message text is at most 67 printable characters and may not contain | ~ {. Ascii85 "
        "(characters '!'..'u', 5 characters per 4 bytes, all legal) gives floor(67/5)*4 + 1 = 53 B per message.",
        "APRS 1.0.1 spec ch.14 (message text 67 chars max, no '|', '~', '{')", armor="ascii85"),
    "ax25-256": Preset(
        "ax25-256", 256,
        "AX.25 v2.2 default maximum information field N1 = 256 B in a UI/I frame (the FCS already protects it). "
        "A KISS/AX.25 UI frame with PID 0xF0 carries our bytes; 2 digipeater-free addresses cost 16 B outside the MTU.",
        "AX.25 Link Access Protocol v2.2 sec. 6.7.2.2 (N1 default 256 octets)"),
    "qr-v40": Preset(
        "qr-v40", 2953,
        "QR version 40, error-correction L, byte mode: 2953 B per symbol. One symbol per packet; for phone "
        "scanning prefer a smaller custom MTU such as 400 (about version 17-L) per code.",
        "ISO/IEC 18004:2015 Table 7 (version 40-L, 8-bit byte mode = 2953)"),
}
DEFAULT_PRESET = "meshtastic"

def resolve_mtu(x) -> tuple[int, str]:
    """Return (mtu, armor) for a preset name or an integer."""
    if isinstance(x, int):
        return x, "binary"
    if isinstance(x, str) and x.isdigit():
        return int(x), "binary"
    p = PRESETS[x]
    return p.mtu, p.armor

# ----------------------------------------------------------------------------- LoRa airtime
@dataclass(frozen=True)
class LoRaPreset:
    name: str
    sf: int
    bw_khz: float
    cr: int          # coding-rate denominator 5..8 (4/5 .. 4/8)
    preamble: int = 16

# Meshtastic named presets: https://meshtastic.org/docs/overview/radio-settings/ (Dec 2026)
LORA = {
    "LongFast":     LoRaPreset("LongFast", 11, 250, 5),
    "LongModerate": LoRaPreset("LongModerate", 11, 125, 8),
    "MediumFast":   LoRaPreset("MediumFast", 9, 250, 5),
    "MediumSlow":   LoRaPreset("MediumSlow", 10, 250, 5),
    "ShortFast":    LoRaPreset("ShortFast", 7, 250, 5),
    # MeshCore community presets: https://api.meshcore.nz/api/v1/config (preamble assumed 16)
    "MC-US/CA":     LoRaPreset("MC-US/CA (SF7/BW62.5/CR5)", 7, 62.5, 5),
    "MC-EU-Narrow": LoRaPreset("MC-EU/UK Narrow (SF8/BW62.5/CR8)", 8, 62.5, 8),
}

def lora_toa(payload_bytes: int, p: LoRaPreset, crc: bool = True, explicit_header: bool = True) -> float:
    """Time on air in seconds (Semtech AN1200.13 / SX127x datasheet sec. 4.1.1.7). LDRO when Tsym > 16 ms,
    exactly as the Meshtastic firmware (RadioInterface::getPacketTime) does it."""
    tsym = (2 ** p.sf) / (p.bw_khz * 1000.0)
    de = 1 if tsym > 16e-3 else 0
    ih = 0 if explicit_header else 1
    num = 8 * payload_bytes - 4 * p.sf + 28 + (16 if crc else 0) - 20 * ih
    den = 4 * (p.sf - 2 * de)
    nsym = 8 + max(math.ceil(num / den) * p.cr, 0)
    return (p.preamble + 4.25) * tsym + nsym * tsym

MESHTASTIC_HDR = 16        # LoRa mesh header (to,from,id,flags,channel hash,next hop,relay)
MESHTASTIC_DATA_FRAMING = 8  # portnum (3 B for port >= 128) + payload tag/len (3 B) + bitfield (2 B)

def phy_bytes(link: str, app_len: int, hops_path: int = 0) -> int:
    """Bytes the LoRa PHY actually carries for one packet with app_len bytes of ours."""
    if link == "meshtastic":
        return MESHTASTIC_HDR + MESHTASTIC_DATA_FRAMING + app_len
    if link == "meshcore":
        # header 1 + path_len 1 + path + [chan hash 1 + MAC 2 + AES-128 padded (data_type 2 + len 1 + blob)]
        ct = 16 * math.ceil((3 + app_len) / 16)
        return 2 + hops_path + 3 + ct
    return app_len

# Regulatory duty cycles (fraction of time) for the unlicensed EU bands Meshtastic/MeshCore use.
DUTY = {
    "EU868 868.0-868.6 MHz (h1.5)": 0.01,
    "EU868 869.4-869.65 MHz (h1.7, Meshtastic EU_868)": 0.10,
    "EU866 865.6-867.6 MHz, mobile (Meshtastic EU_866)": 0.025,
    "US 902-928 MHz (FCC 15.247 hopping/DTS, no duty cycle)": 1.0,
}
DUTY_SOURCES = ("ERC Recommendation 70-03 Annex 1 table 1 (868.0-868.6: <=1% or LBT+AFA; 869.4-869.65: <=10% or LBT+AFA); "
                "Meshtastic firmware src/airtime.h: EU_868 10%/hour, 'polite' traffic limited to 50% of that "
                "(polite_duty_cycle_percent) and to channel utilisation < 25% (polite_channel_util_percent)")
