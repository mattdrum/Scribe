"""Receiver-owned attribution for exported pages, never encoder input."""
CREDITS = {
    "osm": ("© OpenStreetMap contributors · ODbL", "https://www.openstreetmap.org/copyright"),
    "opentopomap": (
        "© OpenStreetMap (ODbL) · SRTM/Sonny · © OpenTopoMap (CC BY-SA 3.0)",
        "https://opentopomap.org/about — https://creativecommons.org/licenses/by-sa/3.0/; https://www.openstreetmap.org/copyright",
    ),
}
FONT = 12
MARGIN = 8
FOOTER = 28


def lines(sources):
    credits = [(label, url) for name, (label, url) in CREDITS.items() if name in sources]
    return " | ".join(label for label, _ in credits), "\n".join(f"{label} — {url}" for label, url in credits)
