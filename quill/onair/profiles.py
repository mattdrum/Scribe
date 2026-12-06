"""Read the versioned local rig library and verify station-specific readback."""

import json
from pathlib import Path
import re
import socket

LIBRARY = Path(__file__).with_name("profiles") / "library-v1.json"
BANDS = ((7_000_000, 7_125_000), (14_000_000, 14_150_000))


def resolve(cfg):
    data = json.loads(LIBRARY.read_text())
    if data["schema_version"] != 1 or cfg.get("profile_version") != 1:
        raise ValueError("unsupported rig profile version")
    override = cfg.get("profile_override", {})
    base = data["profiles"].get(cfg["profile"])
    if base is None and not override:
        raise ValueError("missing custom rig profile")
    fields = set(next(iter(data["profiles"].values())))
    if set(override) - fields:
        raise ValueError("unknown local rig field")
    result = {**(base or {}), **override}
    if set(result) != fields:
        raise ValueError("incomplete custom rig schema")
    if override:
        # A changed station configuration cannot inherit another configuration's captures.
        result["status"] = "defaults, unqualified"
        result["capture_sha256"] = []
    if result["status"] == "measured" and (
        not result["capture_sha256"]
        or any(not re.fullmatch("[0-9a-f]{64}", v) for v in result["capture_sha256"])
    ):
        raise ValueError("measured rig requires capture hashes")
    if result["status"] not in ("measured", "defaults, unqualified"):
        raise ValueError("unknown qualification status")
    return result


def verify_fields(rig, cfg):
    required = ("rig", "firmware", "data_mode", "audio_route", "filter_hz", "stability")
    if any(not rig.get(k) for k in required) or not 0 < rig["filter_hz"] <= 2800:
        raise ValueError(
            "confirm firmware, data mode, audio path, filter and oscillator class in local profile"
        )
    if rig["stability"] not in ("digital", "standard", "cold718"):
        raise ValueError("unknown oscillator class")
    if cfg["ptt"] not in rig["ptt_methods"]:
        raise ValueError("unconfirmed PTT method for this rig")
    if cfg["ptt"] in rig["timeout_methods"] and rig["timeout_available"]:
        if (
            not rig["timeout_min_s"]
            or cfg.get("confirmed_timeout_s") != rig["timeout_min_s"]
        ):
            raise ValueError("confirm the shortest built-in timeout on this rig")
    elif not (
        isinstance(cfg.get("external_inhibit_s"), (int, float))
        and 0 < cfg["external_inhibit_s"] <= 180
    ):
        raise ValueError(
            "this keying method needs a confirmed independent timeout or inhibit"
        )
    if cfg["ptt"] == "cat" and (not rig["hamlib_model"] or not rig["hamlib_mode"]):
        raise ValueError("unconfirmed Hamlib model or data mode")


# Read IC-7300 SET/Function/Time-Out Timer via CI-V 1A 05 00 29 (no value = GET).
TIMER_QUERY = "ic7300-timer:94"


def readback(port, command, lines):
    # This path uses only GET commands. Each connection has a bounded read.
    timer = re.fullmatch(r"ic7300-timer:([0-9a-f]{2})", command)
    if timer:
        address = int(timer[1], 16)
        if not 2 <= address <= 0xDF:
            raise ValueError("invalid IC-7300 CI-V address")
        command = (
            rf"\send_raw ICOM 0xfe;0xfe;0x{address:02x};0xe0;0x1a;0x05;0x00;0x29;0xfd"
        )
    elif command not in ("f", "m", "t", r"\dump_state"):
        raise ValueError("unsupported rig readback")
    with (
        socket.create_connection(("127.0.0.1", port), timeout=0.25) as s,
        s.makefile("rb") as f,
    ):
        s.sendall((command + "\n").encode())
        values = [f.readline(200).decode().strip() for _ in range(lines)]
    if any(not v or v.startswith("RPRT") for v in values):
        raise ValueError("missing rig readback")
    return values


def confirm(rig, cfg, dial, query=readback):
    verify_fields(rig, cfg)
    if rig["hamlib_model"] is not None or cfg["ptt"] == "cat":
        port = cfg["rigctld_port"]
        # rigctld dump_state is a backend query. Its first three lines are protocol, model, ITU region.
        model = int(query(port, r"\dump_state", 2)[1])
        freq = float(query(port, "f", 1)[0])
        mode, width = query(port, "m", 2)
        if (
            model != rig["hamlib_model"]
            or freq != dial
            or mode != rig["hamlib_mode"]
            or int(width) != rig["filter_hz"]
            or query(port, "t", 1) != ["0"]
        ):
            raise ValueError(
                "model, frequency, mode, passband or RX state disagrees with the local profile"
            )
    elif cfg.get("panel_readback") != [dial, rig["data_mode"], rig["filter_hz"]]:
        raise ValueError(
            "confirm current panel frequency, data mode and filter on this CAT-less rig"
        )

    if rig["hamlib_model"] == 3073 and cfg["ptt"] == "cat":
        address = int((rig.get("cat_defaults") or {}).get("address", "0x94"), 0)
        if not 2 <= address <= 0xDF:
            raise ValueError("invalid IC-7300 CI-V address")
        fields = query(cfg["rigctld_port"], f"ic7300-timer:{address:02x}", 1)[0].split()
        response = bytes(int(v, 16) for v in fields)
        if response != bytes.fromhex(f"fe fe e0 {address:02x} 1a 05 00 29 01 fd"):
            raise ValueError("IC-7300 CI-V timeout readback must be three minutes")


def drift_profile(rig, path):
    """Map the local stability class to the paired oscillator models in the G simulator."""
    model = {"digital": "digital", "cold718": "cold718"}.get(rig["stability"])
    if not model:
        raise ValueError("standard or unknown stability needs paired measured curves")
    return model + ("_path" if path else "")
