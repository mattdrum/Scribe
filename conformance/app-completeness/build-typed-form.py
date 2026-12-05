"""Build reconstruction fixtures for external test report F01.

The report named the ICS-213 scenario, but did not contain the separately
delivered sample ZIP. These fictional replacement fixtures exercise the same
fields and are not represented as the report's original captured bytes.
"""
import json
from pathlib import Path
from scribe import format as F, forms


def fixture(box, values, versions=((4, 1),), form=1):
    chunks = [F.Chunk("H", w=420, h=1500), forms.chunk(forms.Record(form, values, box, versions))]
    return F.encode(F.Doc(chunks)).hex()


values = {
    "incident_name": "Paper Lantern Drill",
    "to": "Pilot Finch",
    "from": "Relay Wren",
    "subject": "Fictional inventory and logistics check",
    "date": "2024-02-29",
    "time": "1742Z",
    "message": "All mock kits accounted for.\n"
               "The third yellow container contains no operational equipment.",
    "approved_name": "Marshal Heron",
    "approved_signature": "TEST APPROVAL",
    "approved_position": "Exercise controller",
    "reply": "Simulated receipt confirmed.\nNo real response requested.",
    "replied_name": "Courier Tern",
    "replied_position": "Practice station",
    "replied_signature": "TEST REPLY",
    "replied_datetime": "2024-03-01 0719L",
}
expected = [
    "1. Incident Name (Optional)", "Paper Lantern Drill",
    "2. To (Name and Position)", "Pilot Finch",
    "3. From (Name and Position)", "Relay Wren",
    "4. Subject", "Fictional inventory and logistics check",
    "5. Date", "2024-02-29", "6. Time", "1742Z",
    "7. Message", "All mock kits accounted for.",
    "The third yellow container contains no operational equipment.",
    "8. Approved by: Name", "Marshal Heron",
    "8. Approved by: Signature", "TEST APPROVAL",
    "8. Approved by: Position/Title", "Exercise controller",
    "9. Reply", "Simulated receipt confirmed.", "No real response requested.",
    "10. Replied by: Name", "Courier Tern",
    "10. Replied by: Position/Title", "Practice station",
    "10. Replied by: Signature", "TEST REPLY",
    "10. Replied by: Date/Time", "2024-03-01 0719L",
]
long_text = "\n".join(f"Practice line {i:02}" for i in range(1, 66))
cases = [
    dict(name="field-report", file_hex=fixture((12, 15, 396, 780), values), expected=expected,
         values=values),
    dict(name="field-report-long", file_hex=fixture((12, 15, 396, 1400), {"message": long_text}),
         expected=["7. Message", "Practice line 01", "Practice line 63", "More field text omitted"],
         absent=["Practice line 65"], values={"message": long_text}),
    dict(name="field-report-narrow-identifier",
         file_hex=fixture((12, 15, 175, 180), {"subject": "Practice", "message": "ITEM" * 45}),
         expected=["Practice", "7. Message"], absent=["ITEM" * 45],
         width_notice="Form text omitted: too wide to fit",
         form_right=187, values={"subject": "Practice", "message": "ITEM" * 45}),
    dict(name="field-report-future-dictionary", file_hex=fixture((12, 15, 396, 780), values, ((4, 2),)),
         expected=[], absent=["Paper Lantern Drill", "Exercise controller"], notice="install the required dictionaries"),
    dict(name="field-report-missing-dictionary", file_hex=fixture((12, 15, 396, 780), values, ((250, 1),)),
         expected=[], absent=["Paper Lantern Drill", "Exercise controller"], notice="install the required dictionaries"),
]
Path(__file__).with_name("typed-form.json").write_text(json.dumps(cases, indent=2) + "\n")
