"""Shared parsing helpers for the equipment dictionary: band and mode bitmaps, power, years."""
import re

# Band bit index -> label. The same list is in scribe/equip.py (BANDS).
BANDS = ["2200 m", "630 m", "160 m", "80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m",
         "6 m", "4 m", "2 m", "1.25 m", "70 cm", "33 cm", "23 cm", "13 cm", "9 cm", "5 cm", "3 cm", "other"]
BIT = {b: i for i, b in enumerate(BANDS)}
HF_CONTEST = [160, 80, 40, 20, 15, 10]
HF_WARC = [30, 17, 12]
M_TO_BIT = {2200: "2200 m", 630: "630 m", 160: "160 m", 80: "80 m", 60: "60 m", 40: "40 m", 30: "30 m", 20: "20 m",
            17: "17 m", 15: "15 m", 12: "12 m", 10: "10 m", 6: "6 m", 4: "4 m", 2: "2 m", 1.25: "1.25 m"}
CM_TO_BIT = {70: "70 cm", 33: "33 cm", 23: "23 cm", 13: "13 cm", 9: "9 cm", 5: "5 cm", 3: "3 cm"}

MODES = ["AM", "FM", "SSB", "CW", "RTTY", "DV", "DATA", "WFM", "AMS"]


def bands_mask(raw: str) -> int:
    """Amateur bands named in a RigPix 'Band/QRG' cell. 0 when the cell is a frequency range or unknown."""
    t = raw.replace("(", " ").replace(")", " ")
    m = 0
    # HF ranges "10-160 m" (+ WARC)
    for lo, hi in re.findall(r"(\d+)\s*-\s*(\d+)\s*m\b", t):
        lo, hi = int(lo), int(hi)
        if lo > hi:
            lo, hi = hi, lo
        warc = "WARC" in t
        for b in HF_CONTEST + (HF_WARC if warc else []):
            if lo <= b <= hi:
                m |= 1 << BIT[M_TO_BIT[b]]
    t2 = re.sub(r"(\d+)\s*-\s*(\d+)\s*m\b", " ", t)
    if re.search(r"All HF ham bands", t2, re.I):
        for b in HF_CONTEST + HF_WARC:
            m |= 1 << BIT[M_TO_BIT[b]]
    # lists: numbers with the unit given at the end of the group ("20 / 30 / 40 m")
    for grp in re.finditer(r"((?:\d+(?:\.\d+)?\s*(?:[/+]|and|,)?\s*)+)\s*(cm|m)\b(?!Hz)", t2):
        unit = grp.group(2)
        for n in re.findall(r"\d+(?:\.\d+)?", grp.group(1)):
            v = float(n)
            v = int(v) if v == int(v) else v
            tab = M_TO_BIT if unit == "m" else CM_TO_BIT
            if v in tab:
                m |= 1 << BIT[tab[v]]
    if "WARC" in t2 and not re.search(r"\d+\s*-\s*\d+\s*m", t):
        pass
    return m


def modes_mask(raw: str) -> int:
    t = " " + raw.upper().replace("/", " ").replace("+", " ") + " "
    m = 0
    def has(*w):
        return any(re.search(r"[^A-Z0-9]" + re.escape(x) + r"[^A-Z0-9]", t) for x in w)
    if has("AM"): m |= 1
    if has("FM", "FMN", "NFM"): m |= 2
    if has("SSB", "USB", "LSB"): m |= 4
    if has("CW"): m |= 8
    if has("RTTY", "FSK"): m |= 16
    if has("DV", "D-STAR", "DSTAR", "DMR", "C4FM", "P25", "NXDN", "DIGITAL"): m |= 32
    if has("DATA", "PSK", "AFSK", "PACKET"): m |= 64
    if has("WFM", "WBFM"): m |= 128
    if has("AMS", "ECSS"): m |= 256
    return m


def power_w(raw: str):
    """Largest power in a Max O/P cell, in watts (None when not stated)."""
    t = raw.replace(",", ".")
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", t)]
    if not nums or "?" in t.split()[0:1]:
        return None
    if re.search(r"\bmW\b", t):
        v = max(nums) / 1000.0
    elif re.search(r"\bW\b", t) or re.search(r"\d\s*W", t):
        v = max(nums)
    else:
        return None
    return round(v, 4)


def years(manufactured: str):
    """('1997', '2005', discontinued) from a RigPix 'Manufactured' cell. Blank where it is not a full year."""
    m = re.search(r"(\d{4}|\d{3}x|\d{2}xx|xxxx)\s*-\s*(\d{4}|\d{3}x|\d{2}xx|xxxx)?", manufactured)
    a = b = ""
    if m:
        a = m.group(1) if m.group(1).isdigit() else ""
        b = m.group(2) if (m.group(2) or "").isdigit() else ""
    else:
        m = re.search(r"\b(\d{4})\b", manufactured)
        if m:
            a = m.group(1)
    return a, b, "Discontinued" in manufactured
