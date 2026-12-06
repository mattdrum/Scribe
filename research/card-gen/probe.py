import json
from scribe import templates, forms, equip

print("TEMPLATES:")
for t in templates.list()[:30]:
    print("  ", t)
m = templates.manifest()
t1 = [t for t in m["templates"] if t["key"] == "classic-l"][0]
print("classic-l example slots:", list(t1.get("example_slots", {}).keys()))
sota = [t for t in m["templates"] if t["key"] == "sota-l"][0]
print("sota-l example slots:", list(sota.get("example_slots", {}).keys()))

fd = json.load(open("/home/mdrummonds/Scribe/spec/forms/forms-v1.json"))
fs = fd.get("forms", fd)
if isinstance(fs, dict):
    fs = fs.get("forms", [])
for f in fs:
    print("FORM:", f.get("id"), f.get("code"), "| fields:", [x["key"] for x in f.get("fields", [])][:16])

d = equip.load()
print("EQUIP dict version:", d.version)
print("Equip attrs:", [a for a in dir(d) if not a.startswith("_")])
