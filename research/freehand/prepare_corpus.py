"""Extract the fixed anonymous numeric evaluation strokes from the UW $1 XML archive."""
import hashlib
import json
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

archive = Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest() == 'c5d81282e46571d813fdcab06d67ef96c848c736922deaba5189a9658b1e43f6'
rows = []
with zipfile.ZipFile(archive) as z:
    for subject in ['s03', 's06', 's10']:
        for label in ['arrow','check','circle','rectangle','triangle','star','x','pigtail','caret','question_mark','v','delete_mark']:
            name = f'xml_logs/{subject}/medium/{label}01.xml'
            points = ET.fromstring(z.read(name)).findall('Point')
            xy = [[int(p.get('X')),int(p.get('Y'))] for p in points]
            rows.append({'sample':f'{subject}/{label}01','expected':{'question_mark':'Other','pigtail':'Other','caret':'Other','v':'Other','delete_mark':'Other','x':'X'}.get(label,label.capitalize()),'xy':xy})
# Optional second and third arguments are the first 8 KiB of the named Google
# Quick, Draw! simplified NDJSON files. Keep only anonymous stroke coordinates.
for category, filename in zip(("tent","radio"), sys.argv[2:], strict=True):
    for i,line in enumerate(Path(filename).read_text().splitlines()[:3],1):
        record=json.loads(line)
        assert record["word"]==category
        rows.append({"sample":f"quickdraw/{category}-{i}","expected":category.capitalize(),
                     "parts":[list(map(list,zip(x,y))) for x,y in record["drawing"]]})
out=Path(__file__).resolve().parents[2]/'app/web/freehand/gesture-evaluation.json'
out.write_text(json.dumps(rows,separators=(',',':'))+'\n')
