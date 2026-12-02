#!/usr/bin/env python3
"""Build the forms dictionary (dictionary id 4, SPEC 32.6): ICS form schemas, the ARRL radiogram, a SKYWARN report,
NIMS resource types, incident types and START triage categories.

    python tools/build_forms.py [--check]

Field ids are per form and append-only: a new field takes the next id, an id is never reused or renumbered. A form
record (ext 68) sends only the fields that are filled, as (field id, value), so an empty form costs a few bytes.
Labels follow the FEMA forms block for block (spec/forms/SOURCES.md).
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FD = ROOT / "spec" / "forms"
OUT = FD / "forms-v1.json"
VERSION = 1

ENUMS = {
    "yes_no": ["Yes", "No"],
    "als_bls": ["ALS", "BLS"],
    "n_w": ["N", "W"],
    # FEMA ICS 205 "Mode (A, D, or M)" plus the mode names amateur plans write in the same column
    "mode": ["A", "D", "M", "FM", "NFM", "AM", "USB", "LSB", "CW", "VARA", "FT8", "DMR", "D-STAR", "P25", "Packet",
             "Winlink", "Pactor", "ARDOP", "Digital", "Analog", "Mixed"],
    "checkin_location": ["Base", "Staging Area", "ICP", "Restat", "Helibase", "Other"],
    "st_tf": ["ST", "TF"],
    "precedence": ["ROUTINE", "WELFARE", "PRIORITY", "EMERGENCY", "R", "W", "P", "TEST ROUTINE", "TEST WELFARE",
                   "TEST PRIORITY", "TEST EMERGENCY"],
    "handling": ["HXA", "HXB", "HXC", "HXD", "HXE", "HXF", "HXG"],
    "wind_basis": ["measured", "estimated"],
    "start": ["Immediate", "Delayed", "Minor", "Expectant"],
    "skywarn_event": "dict:5:skywarn.events",
    "hail_size": "dict:5:hail_sizes",
    "beaufort": "dict:5:beaufort",
    "incident_type": "self:incident_types",
    "complexity": "self:complexity",
}


def T(i, key, label, typ="text", **kw):
    return {"id": i, "key": key, "label": label, "type": typ, **kw}


def table(i, key, label, cols):
    return {"id": i, "key": key, "label": label, "type": "table",
            "cols": [{"id": j + 1, "key": c[0], "label": c[1], "type": c[2] if len(c) > 2 else "text"} for j, c in enumerate(cols)]}


FEMA = "https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20"
FORMS = [
    {"id": 1, "code": "ICS 213", "title": "General Message", "edition": "v3", "source": FEMA + "213,%20general%20message%20(v3).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name (Optional)"), T(2, "to", "2. To (Name and Position)"),
                T(3, "from", "3. From (Name and Position)"), T(4, "subject", "4. Subject"), T(5, "date", "5. Date", "date"),
                T(6, "time", "6. Time", "time"), T(7, "message", "7. Message", long=True),
                T(8, "approved_name", "8. Approved by: Name"), T(9, "approved_signature", "8. Approved by: Signature"),
                T(10, "approved_position", "8. Approved by: Position/Title"), T(11, "reply", "9. Reply", long=True),
                T(12, "replied_name", "10. Replied by: Name"), T(13, "replied_position", "10. Replied by: Position/Title"),
                T(14, "replied_signature", "10. Replied by: Signature"), T(15, "replied_datetime", "10. Replied by: Date/Time", "datetime")]},
    {"id": 2, "code": "ICS 214", "title": "Activity Log", "edition": "v3.1", "source": FEMA + "214,%20activity%20log%20(v3.1).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "op_from", "2. Operational Period: From", "datetime"),
                T(3, "op_to", "2. Operational Period: To", "datetime"), T(4, "name", "3. Name"),
                T(5, "position", "4. ICS Position"), T(6, "home_agency", "5. Home Agency (and Unit)"),
                table(7, "resources", "6. Resources Assigned", [("name", "Name"), ("position", "ICS Position"), ("agency", "Home Agency (and Unit)")]),
                table(8, "log", "7. Activity Log", [("date", "Date", "date"), ("time", "Time", "time"), ("activity", "Notable Activities")]),
                T(9, "prepared_name", "8. Prepared by: Name"), T(10, "prepared_position", "8. Prepared by: Position/Title"),
                T(11, "prepared_signature", "8. Prepared by: Signature"), T(12, "prepared_datetime", "8. Prepared by: Date/Time", "datetime"),
                T(13, "date", "Date", "date"), T(14, "station", "Station")]},
    {"id": 3, "code": "ICS 205", "title": "Incident Radio Communications Plan", "edition": "v3.1",
     "source": FEMA + "205%2c%20incident%20radio%20communications%20plan%20(v3.1).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "date_prepared", "2. Date Prepared", "date"),
                T(3, "time_prepared", "2. Time Prepared", "time"), T(4, "op_from", "3. Operational Period: From", "datetime"),
                T(5, "op_to", "3. Operational Period: To", "datetime"),
                table(6, "channels", "4. Basic Radio Channel Use", [
                    ("zone", "Zone Grp."), ("ch", "Ch #"), ("function", "Function"), ("name", "Channel Name/Trunked Radio System Talkgroup"),
                    ("assignment", "Assignment"), ("rx", "RX Freq", "freq"), ("rx_nw", "RX N or W", "enum:n_w"),
                    ("rx_tone", "RX Tone/NAC"), ("tx", "TX Freq", "freq"), ("tx_nw", "TX N or W", "enum:n_w"),
                    ("tx_tone", "TX Tone/NAC"), ("mode", "Mode (A, D, or M)", "enum:mode"), ("remarks", "Remarks")]),
                T(7, "special_instructions", "5. Special Instructions", long=True),
                T(8, "prepared_name", "6. Prepared by (Communications Unit Leader): Name"),
                T(9, "prepared_signature", "6. Prepared by: Signature"), T(10, "prepared_datetime", "Date/Time", "datetime")]},
    {"id": 4, "code": "ICS 205A", "title": "Communications List", "edition": "v3", "source": FEMA + "205a,%20communications%20list%20(v3).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "op_from", "2. Operational Period: From", "datetime"),
                T(3, "op_to", "2. Operational Period: To", "datetime"),
                table(4, "contacts", "3. Basic Local Communications Information", [
                    ("position", "Incident Assigned Position"), ("name", "Name (Alphabetized)"),
                    ("method", "Method(s) of Contact (phone, pager, cell, etc.)")]),
                T(5, "prepared_name", "4. Prepared by: Name"), T(6, "prepared_position", "4. Prepared by: Position/Title"),
                T(7, "prepared_signature", "4. Prepared by: Signature"), T(8, "prepared_datetime", "Date/Time", "datetime")]},
    {"id": 5, "code": "ICS 206", "title": "Medical Plan", "edition": "v3", "source": FEMA + "206,%20medical%20plan%20(v3).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "op_from", "2. Operational Period: From", "datetime"),
                T(3, "op_to", "2. Operational Period: To", "datetime"),
                table(4, "aid_stations", "3. Medical Aid Stations", [("name", "Name"), ("location", "Location"),
                      ("contact", "Contact Number(s)/Frequency"), ("paramedics", "Paramedics on Site?", "enum:yes_no")]),
                table(5, "transportation", "4. Transportation (indicate air or ground)", [("service", "Ambulance Service"),
                      ("location", "Location"), ("contact", "Contact Number(s)/Frequency"), ("level", "Level of Service", "enum:als_bls")]),
                table(6, "hospitals", "5. Hospitals", [("name", "Hospital Name"), ("address", "Address, Latitude & Longitude if Helipad"),
                      ("contact", "Contact Number(s)/Frequency"), ("air", "Travel Time: Air"), ("ground", "Travel Time: Ground"),
                      ("trauma", "Trauma Center"), ("trauma_level", "Trauma Level"), ("burn", "Burn Center", "enum:yes_no"),
                      ("helipad", "Helipad", "enum:yes_no")]),
                T(7, "procedures", "6. Special Medical Emergency Procedures", long=True),
                T(8, "aviation", "Aviation assets are utilized for rescue", "enum:yes_no"),
                T(9, "prepared_name", "7. Prepared by (Medical Unit Leader): Name"), T(10, "prepared_signature", "7. Prepared by: Signature"),
                T(11, "approved_name", "8. Approved by (Safety Officer): Name"), T(12, "approved_signature", "8. Approved by: Signature"),
                T(13, "prepared_datetime", "Date/Time", "datetime")]},
    {"id": 6, "code": "ICS 211", "title": "Incident Check-In List", "edition": "v3.1",
     "source": FEMA + "211,%20incident%20check-in%20list%20(v3.1).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "incident_number", "2. Incident Number"),
                T(3, "location", "3. Check-In Location", "enum:checkin_location"), T(4, "location_other", "3. Check-In Location: Other"),
                T(5, "start", "4. Start Date/Time", "datetime"),
                table(6, "checkins", "Check-In Information", [
                    ("state", "5. State"), ("agency", "5. Agency"), ("category", "5. Category"), ("kind", "5. Kind"), ("type", "5. Type"),
                    ("resource", "5. Resource Name or Identifier"), ("st_tf", "5. ST or TF", "enum:st_tf"),
                    ("order", "6. Order Request #"), ("checkin", "7. Date/Time Check-In", "datetime"), ("leader", "8. Leader's Name"),
                    ("personnel", "9. Total Number of Personnel", "int"), ("contact", "10. Incident Contact Information"),
                    ("home", "11. Home Unit or Agency"), ("departure", "12. Departure Point, Date and Time"),
                    ("travel", "13. Method of Travel"), ("assignment", "14. Incident Assignment"),
                    ("qualifications", "15. Other Qualifications"), ("provided", "16. Data Provided to Resources Unit")]),
                T(7, "prepared_name", "17. Prepared by: Name"), T(8, "prepared_position", "17. Prepared by: Position/Title"),
                T(9, "prepared_signature", "17. Prepared by: Signature"), T(10, "prepared_datetime", "17. Prepared by: Date/Time", "datetime")]},
    {"id": 7, "code": "ICS 309", "title": "Communications Log", "edition": "ARES/RACES (not a NIMS form)",
     "source": "https://www.scc-ares-races.org/operations/forms/go-kit/ICS-309_Comm_Log_vLATEST.pdf",
     "fields": [T(1, "incident_name", "1. Incident Name and Activation Number"), T(2, "op_from", "2. Operational Period: From", "datetime"),
                T(3, "op_to", "2. Operational Period: To", "datetime"),
                T(4, "net", "3. Radio Net Name (for NCOs) or Position/Tactical Call"),
                T(5, "operator_name", "4. Radio Operator: Name"), T(6, "operator_call", "4. Radio Operator: Call Sign"),
                table(7, "log", "5. Communications Log", [("time", "Time", "time"), ("from_call", "From: Call Sign/ID"),
                      ("from_msg", "From: Msg #"), ("to_call", "To: Call Sign/ID"), ("to_msg", "To: Msg #"), ("message", "Message")]),
                T(8, "prepared_name", "6. Prepared By: Name"), T(9, "prepared_call", "6. Prepared By: Call Sign"),
                T(10, "prepared_datetime", "7. Date & Time Prepared", "datetime"), T(11, "page", "8. Page of")]},
    {"id": 8, "code": "ICS 201", "title": "Incident Briefing", "edition": "v3", "source": FEMA + "201,%20incident%20briefing%20(v3).pdf",
     "fields": [T(1, "incident_name", "1. Incident Name"), T(2, "incident_number", "2. Incident Number"),
                T(3, "date", "3. Date Initiated", "date"), T(4, "time", "3. Time Initiated", "time"),
                T(5, "map", "4. Map/Sketch (description; draw the sketch in the drawing chunk)", long=True),
                T(6, "situation", "5. Situation Summary and Health and Safety Briefing", long=True),
                T(7, "prepared_name", "6. Prepared by: Name"), T(8, "prepared_position", "6. Prepared by: Position/Title"),
                T(9, "prepared_signature", "6. Prepared by: Signature"), T(10, "prepared_datetime", "6. Prepared by: Date/Time", "datetime"),
                T(11, "objectives", "7. Current and Planned Objectives", long=True),
                table(12, "actions", "8. Current and Planned Actions, Strategies, and Tactics", [("time", "Time", "time"), ("action", "Actions")]),
                table(13, "organization", "9. Current Organization", [("position", "Position"), ("name", "Name")]),
                table(14, "resources", "10. Resource Summary", [("resource", "Resource"), ("identifier", "Resource Identifier"),
                      ("ordered", "Date/Time Ordered", "datetime"), ("eta", "ETA"), ("arrived", "Arrived", "enum:yes_no"),
                      ("notes", "Notes (location/assignment/status)")])]},
    {"id": 9, "code": "RADIOGRAM", "title": "ARRL Radiogram", "edition": "FSD-218 (1/04), FSD-3",
     "source": "https://www.arrl.org/files/file/Public%20Service/fsd218.pdf",
     "fields": [T(1, "number", "Number", "int"), T(2, "precedence", "Precedence", "enum:precedence"),
                T(3, "hx", "Handling Instructions"), T(4, "station", "Station of Origin"), T(5, "check", "Check"),
                T(6, "place", "Place of Origin"), T(7, "time_filed", "Time Filed"), T(8, "date", "Date"),
                T(9, "to", "To"), T(10, "address", "Address"), T(11, "city", "City, State, ZIP"), T(12, "phone", "Telephone"),
                T(13, "email", "Email"), T(14, "text", "Text", long=True), T(15, "signature", "Signature"),
                T(16, "op_note", "Op Note"), T(17, "received_from", "Received from"), T(18, "received_at", "Received: Date/Time"),
                T(19, "sent_to", "Sent to"), T(20, "sent_at", "Sent: Date/Time")]},
    {"id": 10, "code": "SKYWARN", "title": "SKYWARN Spotter Report", "edition": "NWS Weather Spotter's Field Guide (June 2011)",
     "source": "https://www.weather.gov/media/owlie/SGJune6-11.pdf",
     "fields": [T(1, "who", "WHO: Spotter"), T(2, "call", "Call sign or spotter ID"), T(3, "event", "WHAT: Event", "enum:skywarn_event"),
                T(4, "date", "WHEN: Date", "date"), T(5, "time", "WHEN: Time", "time"), T(6, "where", "WHERE: Location (roads, landmarks)"),
                T(7, "latlon", "WHERE: Latitude, Longitude", "latlon"), T(8, "zone", "NWS forecast zone", "place"),
                T(9, "county", "County", "place"), T(10, "hail", "Hail: largest stone (object)", "enum:hail_size"),
                T(11, "hail_in", "Hail: diameter (inches)"), T(12, "wind_mph", "Wind speed (mph)", "int"),
                T(13, "wind_basis", "Wind: measured or estimated", "enum:wind_basis"), T(14, "gust_mph", "Gust (mph)", "int"),
                T(15, "wind_dir", "Wind direction"), T(16, "damage", "Damage"), T(17, "flood_depth", "Flood: water depth"),
                T(18, "snow_in", "Snow accumulation (inches)"), T(19, "ice_in", "Ice accumulation (inches)"),
                T(20, "visibility", "Visibility"), T(21, "remarks", "Remarks", long=True), T(22, "relayed", "Relayed to")]},
]

START = [["Immediate", "Red", "Life-threatening injury that can be treated with immediate care: breathing only after airway "
          "repositioning, respiratory rate over 30, radial pulse absent or capillary refill over 2 seconds, or cannot follow simple commands"],
         ["Delayed", "Yellow", "Serious injury, care can wait: breathing, rate 30 or less, perfusion adequate, follows commands, cannot walk"],
         ["Minor", "Green", "Walking wounded: able to walk to a designated area"],
         ["Expectant", "Black", "Deceased or unlikely to survive given the resources: not breathing after airway repositioning"]]
COMPLEXITY = [["Type 1", "Most complex: national resources, multiple operational periods, all Command and General Staff positions"],
              ["Type 2", "Beyond local capability: regional or national resources, multiple operational periods, written IAP"],
              ["Type 3", "Extended response: some or all Command and General Staff, may run multiple operational periods"],
              ["Type 4", "Command staff and general staff activated only if needed; one operational period, no written IAP"],
              ["Type 5", "Least complex: one or two single resources, up to six personnel, contained within one operational period"]]


def rd(name):
    with open(FD / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    rtlt = [[r["fema_id"], r["kind"], r["name"], r["discipline"], r["core_capability"], r["status"]] for r in rd("nims_rtlt.csv")]
    inc = [r["incident_type"] for r in rd("incident_types.csv")]
    texts, seen = [], set()

    def add(t, kind, ref):
        if t and len(t) >= 4 and t not in seen:
            seen.add(t)
            texts.append([t, kind, ref])

    for f in FORMS:
        add(f["code"], "form", f["code"])
        add(f"{f['code']} {f['title']}", "form", f["code"])
        add(f["title"], "form", f["code"])
    for r in rtlt:
        add(r[2], "nims", r[0])
    for i in inc:
        add(i, "incident_type", i)
    for s in START:
        add(f"{s[0]} ({s[1]})", "start", s[0])
        add(s[0].upper(), "start", s[0])
    for c in COMPLEXITY:
        add(f"{c[0]} Incident", "complexity", c[0])
    return {"dictionary": "SCRIBE forms", "id": 4, "version": VERSION, "format": "SPEC section 32.6",
            "value_types": ["text", "date", "time", "datetime", "int", "freq", "enum:<list>", "latlon", "place", "table"],
            "enums": ENUMS, "forms": FORMS, "nims_rtlt": rtlt, "incident_types": inc, "complexity": COMPLEXITY,
            "start": START, "texts": texts}


def check_append_only(old, new):
    o = {f["id"]: f for f in old["forms"]}
    for f in new["forms"]:
        if f["id"] in o:
            of = {x["id"]: x["key"] for x in o[f["id"]]["fields"]}
            nf = {x["id"]: x["key"] for x in f["fields"]}
            assert all(nf.get(k) == v for k, v in of.items()), f"form {f['code']}: field ids changed"
    for k in ("texts", "incident_types", "nims_rtlt"):
        assert new[k][:len(old[k])] == old[k], f"{k} not append-only"
    for k, v in old["enums"].items():
        if isinstance(v, list):
            assert new["enums"][k][:len(v)] == v, f"enum {k} not append-only"


def main():
    d = build()
    js = json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        check_append_only(old, d)
        assert OUT.read_text(encoding="utf-8") == js, "forms-v1.json is stale: run tools/build_forms.py"
        print("forms ok")
        return
    if OUT.exists():
        check_append_only(json.loads(OUT.read_text(encoding="utf-8")), d)
    OUT.write_text(js, encoding="utf-8")
    print(len(d["forms"]), "forms", sum(len(f["fields"]) for f in d["forms"]), "fields", len(d["nims_rtlt"]), "rtlt",
          len(d["texts"]), "texts", OUT.stat().st_size)


if __name__ == "__main__":
    main()
