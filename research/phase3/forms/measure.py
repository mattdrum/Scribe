#!/usr/bin/env python3
"""Fictional form evidence. Lab encodings are NOT SCRIBE and allocate no IDs."""
import hashlib
import json
import struct
import sys
from pathlib import Path

from scribe import format as F, forms, refs
from scribe.builder import Builder

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent

# These names and positions do not name real people or incidents.
COMMON = {
    "station": (("station.id", "Station"), ("station.role", "Role")),
    "location": (("location.grid", "Fictional grid"),),
    "signoff": (("signoff.label", "Sign-off"), ("signoff.time", "Observed UTC")),
}
COMMON_VALUES = {
    "station.id": "SIM01", "station.role": "Exercise desk", "location.grid": "AA00aa",
    "signoff.label": "Operator Cedar", "signoff.time": "2025-01-02 14:03Z",
}
PRIVATE = {
    "ics213": tuple((f["key"], f["key"].replace("_", " ")) for f in
                    json.loads((ROOT / "spec/forms/forms-v1.json").read_text())["forms"][0]["fields"]),
    "damage": (("damage", "Damage"), ("homes", "Homes"), ("supplies", "Supplies")),
    "checkin": (("status", "Status"), ("traffic", "Traffic")),
    "spotter": (("hail_mm", "Hail (mm)"), ("wind_kmh", "Wind (km/h)"),
                ("wind_basis", "Measured/estimated"), ("tornado_funnel", "Tornado/funnel"),
                ("flooding", "Flooding"), ("damage", "Damage")),
}
VALUES = {
    "ics213": dict(incident_name="Exercise Juniper", to="Desk Pine", **{"from": "Desk Birch"},
                   subject="Tabletop check", date="2025-01-02", time="1403Z",
                   message="Exercise only. Request three model kits.", approved_name="Operator Cedar",
                   approved_signature="Exercise initials", approved_position="Exercise desk",
                   reply="Model kits available.", replied_name="Operator Elm",
                   replied_position="Exercise desk", replied_signature="Exercise initials",
                   replied_datetime="2025-01-02 1405Z"),
    "damage": dict(damage="minor", homes="2", supplies="yes"),
    "checkin": dict(status="available", traffic="yes"),
    "spotter": dict(hail_mm="25", wind_kmh="75", wind_basis="estimated",
                    tornado_funnel="funnel", flooding="yes", damage="roof panel"),
}
PIN_EXPECTED = {
    "ics213": "c123a6ad3852181b110a9a3480ac998fc21f7b75a7d2f54ea4aabff40edf6460",
    "damage": "c1b06fbd2867697da889eb85271a4c0da1612f46f33241d2427896685c032a09",
    "checkin": "d07fa0c699710c5f69eaa365101098a8dba62c8848cf93ffd1874b87ae84659f",
}
PINNED = {
    "ics213": json.loads((ROOT / "spec/forms/forms-v1.json").read_text())["forms"][0],
    "damage": {"edition":"draft-1","fields":[["damage","enum",["none","minor","major"]],
               ["homes","count"],["supplies","bool"],["location","position","optional"]],
               "id":"scribe.damage-assessment"},
    "checkin": {"edition":"draft-1","fields":[["station","identifier"],
                ["status","enum",["checking-in","available","leaving"]],["traffic","bool"],
                ["location","position","optional"]],"id":"scribe.net-check-in"},
}

def j(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")

def sh(x):
    return hashlib.sha256(x).hexdigest()

def framed(chunks, **kwargs):
    return F.encode(F.Doc(chunks), file=False, **kwargs)

def layout(rows, name, values):
    b = Builder(480, 60 + 20 * len(rows), bg="white")
    tid = 1 + list(PRIVATE).index(name)
    t = b.template(tid)
    t.text(8, 22, "Exercise: " + name.upper(), size=16)
    for fid, (key, label) in enumerate(rows):
        y = 44 + 20 * fid
        t.text(8, y, label + ":", size=10)
        t.field(210, y, fid, size=10)
    vals = [values.get(key, "") for key, _ in rows]
    return b.template_chunk(tid), b.fields_chunk(tid, vals), vals

def expand(order, store, *, max_blocks=4, max_depth=2):
    """Lab-only exact-pin expansion, no guessing or external I/O."""
    visits = 0
    notices = []
    seen_paths = set()
    def walk(items, stack, path):
        nonlocal visits
        out = []
        for selector, expected in items:
            visits += 1
            key = (*path, selector)
            if visits > max_blocks:
                notices.append((key, "expansion-budget"))
                break
            if selector in stack:
                notices.append((key, "cycle"))
                continue
            if len(stack) >= max_depth:
                notices.append((key, "depth"))
                continue
            block = store.get(selector)
            if block is None or sh(j(block)) != expected:
                notices.append((key, "unavailable-block"))
                continue
            if isinstance(block, dict):
                out.extend(walk(block["refs"], (*stack, selector), key))
                continue
            for field, label in block:
                # Fully qualified paths are unique within one form edition.
                if field in seen_paths:
                    notices.append((key, "duplicate-slot-path"))
                    continue
                seen_paths.add(field)
                out.append((field, label))
        return out
    return walk(order, (), ()), notices

def shape_bytes(name, rows):
    return j({"form": name, "rows": rows})

def check_forms():
    pins = {k: {"bytes": len(j(v)), "sha256": sh(j(v))} for k,v in PINNED.items()}
    assert {k: v["sha256"] for k,v in pins.items()} == PIN_EXPECTED
    store = COMMON | PRIVATE
    cold_blocks = {k: j(v) for k,v in store.items()}
    global_ids = {n: idx+1 for idx,n in enumerate(store)}
    # An out-of-band lab pack has binary [selector, full SHA-256] rows,
    # plus a one-byte entry count. Acquisition/container/envelope are separate.
    pack = bytes([len(store)]) + b"".join(bytes([global_ids[k]]) +
               hashlib.sha256(cold_blocks[k]).digest() for k in store)
    forms_result = {}
    vectors = {}
    for k, rows in PRIVATE.items():
        lab_order = ["station", "location", k, "signoff"]
        flat = tuple(t for n in lab_order for t in store[n])
        refs_and_pins = [(n, sh(cold_blocks[n])) for n in lab_order]
        lab_body = bytes([len(lab_order), *(global_ids[n] for n in lab_order)])
        expanded, notices = expand(refs_and_pins, store)
        assert tuple(expanded) == flat and not notices
        t,f,values = layout(flat,k,COMMON_VALUES | VALUES[k])
        recomposed_t,recomposed_f,_ = layout(expanded,k,COMMON_VALUES | VALUES[k])
        raw = framed([t,f])
        assert raw == framed([recomposed_t,recomposed_f])
        doc = F.decode(raw)
        assert [x.type for x in doc] == ["T","F"] and doc[-1].values == values
        assert doc[-1].tcrc == F.template_crc(doc[0])
        empty = layout(flat,k,VALUES[k])[1]
        empty_decoded = F.decode(framed([t,empty]))[-1].values
        assert empty_decoded[2] == ""  # index 2: omitted grid, not guessed from station.
        missing_rows, missing_notes = expand(refs_and_pins, {n:v for n,v in store.items() if n!="location"})
        assert missing_rows == [r for r in flat if r[0]!="location.grid"]
        assert missing_notes == [(("location",),"unavailable-block")]
        wrong = store | {"location": (("location.grid","Wrong edition"),)}
        assert expand(refs_and_pins, wrong) == (missing_rows,missing_notes)
        robust = framed([t,f], compress="robust")
        robust_decoded = F.decode(robust)
        assert [x.type for x in robust_decoded] == ["T","F"] and robust_decoded[-1].values == values
        assert F.template_crc(robust_decoded[0]) == doc[-1].tcrc
        assert F.encode(robust_decoded,file=False) == robust
        forms_result[k] = {"flat_SCRIBE_stream_bytes": len(raw),
                           "flat_SCRIBE_file_bytes": len(raw)+len(F.FILE_MAGIC),
                           "flat_SCRIBE_robust_stream_bytes":len(robust),
                           "cold_existing_T_frame_bytes":len(F.frame_chunk(t)),
                           "existing_F_frame_bytes":len(F.frame_chunk(f)),
                           "SCRIBE_T_only_stream_bytes": len(framed([t])),
                           "warm_SCRIBE_F_only_stream_bytes": len(framed([f])),
                           "flat_lab_descriptor_bytes": len(shape_bytes(k,flat)),
                           "lab_root_selector_bytes": len(lab_body),
                           "lab_root_if_inline_full_pin_bytes": len(lab_body)+32*len(lab_order)}
        vectors[k] = {"flat_SCRIBE": raw.hex(), "flat_SCRIBE_sha256": sh(raw),
                      "warm_SCRIBE_F": framed([f]).hex(), "lab_root": lab_body.hex(),
                      "flat_robust_SCRIBE": robust.hex(),
                      "content_paths": [key for key,_ in flat],
                      "missing_or_wrong_child": {"notice": "unavailable-block",
                                                    "omitted": ["location.grid"]}}
    # A circular dependency still can't be authenticated under a redefined pin.
    # Check logical active-path handling using two descriptors and an inbound self edge:
    self_block = {"refs": [("self","00"*32)]}
    self_ref = [("self",sh(j(self_block)))]
    assert expand(self_ref, {"self":self_block})[1] == [(("self","self"),"cycle")]
    assert expand(self_ref, {"self":self_block},max_depth=1)[1] == [(("self","self"),"cycle")]
    chain = {"refs": [("station",sh(j(COMMON["station"])))]}
    assert expand([("root",sh(j(chain)))], store | {"root":chain},max_depth=1)[1] == [
               (("root","station"),"depth")]
    assert expand([("root",sh(j(chain)))], store | {"root":chain},max_blocks=1)[1] == [
               (("root","station"),"expansion-budget")]
    refs_duplicate = [("station",sh(j(COMMON["station"])))] * 2
    assert len(expand(refs_duplicate, store)[1]) == 2
    assert not expand(refs_duplicate[:1], store)[1]  # same block is valid in every independent root.
    lab_flat = sum(x["flat_lab_descriptor_bytes"] for x in forms_result.values())
    lab_blocks = sum(map(len,cold_blocks.values()))
    lab_roots = sum(x["lab_root_selector_bytes"] for x in forms_result.values())
    legacy = {}
    actual_legacy = {"ics213": forms.Record(1, VALUES["ics213"]),
                     "spotter": forms.Record(10, {"who":"Operator Elm","call":"SIM01",
                          "event":"funnel cloud","date":"2025-01-02","time":"1403Z",
                          "where":"Exercise site AA00aa","hail_in":"0.98",
                          "wind_mph":"47","wind_basis":"estimated","damage":"Roof panel",
                          "remarks":"Exercise only; flooding observed."})}
    for k, rec in actual_legacy.items():
        c = forms.chunk(rec)
        wire = framed([c])
        decoded = forms.from_chunk(F.decode(wire)[0])
        assert decoded is not None and decoded.form == rec.form
        assert forms.encode(decoded) == c.data
        legacy[k] = {"app_body_bytes":len(c.data),"wire_bytes":len(wire),"file_bytes":len(wire)+8,
                     "decoded_field_values":decoded.values}
        assert decoded.values == rec.values
        vectors[k]["existing_ext68"] = wire.hex()
    return pins, forms_result, legacy, vectors, {
        "lab_flat_rows_only_bytes":lab_flat,"lab_dedup_blocks_bytes":lab_blocks,
        "lab_root_selector_bytes":lab_roots,"lab_pack_pin_manifest_bytes":len(pack),
        "lab_dedup_total_including_pack_pins":lab_blocks+lab_roots+len(pack),
        "lab_manifest_hex":pack.hex(), "lab_unique_blocks":len(store),
        "lab_caveat":"Descriptor rows, not visual assets or wire; top-level identity, outer framing, indexes and cold fetch not included.",
    }

# LAB layout only: tag, u16 scoped handle, u16 revision, u8 presence mask,
# one octet per small populated value in increasing field order. No production tag.
LAB = struct.Struct(">BHHB")

def lab_reply(handle, revision, answers):
    if not 1 <= handle <= 65535 or not 1 <= revision <= 65535:
        raise ValueError("session rebind required; no rollover")
    if not answers or any(not 0 <= i < 8 or not 0 <= v < 256 for i,v in answers.items()):
        raise ValueError("requires a longer typed variant or text")
    return LAB.pack(0x53,handle,revision,sum(1<<i for i in answers)) + bytes(answers[i] for i in sorted(answers))

def decode_lab(raw, bindings, by_hash):
    if len(raw) < LAB.size:
        raise ValueError("short reply")
    tag,handle,revision,mask = LAB.unpack_from(raw)
    if tag != 0x53 or not revision or not mask or len(raw) != LAB.size + mask.bit_count():
        raise ValueError("unrecognized or invalid reply")
    matching = bindings.get(handle, set())
    if len(matching) != 1 or next(iter(matching)) not in by_hash:
        raise ValueError("no unique known pin")
    fp = next(iter(matching))
    slots = dict(zip((i for i in range(8) if (mask>>i)&1),raw[LAB.size:], strict=True))
    if not set(slots) <= by_hash[fp]:
        raise ValueError("field not declared")
    return fp, revision, slots

def update_view(view, history, scope, revision, values):
    record = (revision, tuple(sorted(values.items())))
    prev = view.get(scope)
    history.add((scope, record))
    if prev and revision == prev[0] and prev[1] != record[1]:
        view[scope] = (revision,None)  # unresolved, doesn't mutate either original
    elif prev is None or revision > prev[0]:
        view[scope] = record

def invalid(f, label, vectors):
    try: f()
    except ValueError as e:
        vectors[label] = str(e)
    else: raise AssertionError(label)

def check_replies(fv):
    form_wire = bytes.fromhex(fv["spotter"]["flat_SCRIBE"])
    parent = refs.full_digest(form_wire)
    pin = parent.hex()
    by_hash = {pin: set(range(6))}
    scope = (pin,"fictional-session","SIM01")
    bind = {7:{pin}}
    results = {}
    reply_records, outputs = [], {}
    # Comparison is real T/F wire, not a new feature. The template is counted
    # once; F carries its legacy template-ID/hash16 and strings.
    reply_card = Builder(350,82,bg="white")
    slot = reply_card.template(12)
    for index, label in enumerate(("Hail mm:", "Wind km/h:", "Wind basis:")):
        y = 16+18*index
        slot.text(8,y,label,size=9)
        slot.field(120,y,index,size=9)
    reply_t = reply_card.template_chunk(12)
    legacy_slot_payload = len(framed([reply_t]))
    framed_opaque_lab_total = 0
    view, history = {}, set()
    for i in range(1,21):
        values = {0:i,1:(20+3*i),2:i%2}
        wire = lab_reply(7, i, values)
        fp, rev, v = decode_lab(wire,bind,by_hash)
        assert fp==pin and rev==i and v==values
        reply_records.append(wire)
        # Legacy comparison is actual SCRIBE: exact same human-readable values and an
        # 8-byte legacy navigation prefix. It is not a compact binding or auth proof.
        b = Builder(400,52,bg="white")
        b.text(8,25,f"Hail mm {v[0]}; wind km/h {v[1]}; {'estimated' if v[2] else 'measured'}", size=11)
        doc = refs.with_refs(b.build(),[refs.make_ref(form_wire,0,n=8)])
        text_wire = F.encode(doc,file=False)
        assert [c.type for c in F.decode(text_wire)] == ["H","p","D"]
        outputs[str(i)] = {"lab_hex":wire.hex(),"real_text_ref_hex":text_wire.hex(),
                           "real_text_ref_bytes":len(text_wire),"lab_revision":i}
        f = reply_card.fields_chunk(12,[str(v[0]),str(v[1]),"estimated" if v[2] else "measured"])
        legacy_slot = framed([f])
        assert F.decode(legacy_slot)[0].values == f.values
        legacy_slot_payload += len(legacy_slot)
        outputs[str(i)]["real_F_hex"] = legacy_slot.hex()
        # Price current outer SCRIBE framing; the public local/experimental ID
        # is not a candidate allocation and this experimental frame is not
        # generated for deployment or on-air. It stays opaque to the decoder.
        opaque = framed([F.Chunk("x",ext_id=4096,data=wire)])
        assert F.decode(opaque)[0].data == wire and len(opaque) == len(wire)+9
        framed_opaque_lab_total += len(opaque)
        update_view(view,history,scope,rev,v)
    assert max(map(len,reply_records)) == 9 and all(len(x)==9 for x in reply_records)
    update_view(view,history,scope,1,{0:1,1:23,2:1})
    assert view[scope][0]==20
    update_view(view,history,scope,20,{0:99,1:86,2:0})
    assert view[scope]==(20,None) and len(history)==21
    update_view(view,history,scope,21,{0:0,1:12,2:1})
    assert view[scope]==(21,((0,0),(1,12),(2,1)))
    invalid(lambda: decode_lab(reply_records[0],{7:{pin,"11"*32}},by_hash),"collision",results)
    invalid(lambda: decode_lab(reply_records[0],{},by_hash),"missing_binding",results)
    invalid(lambda: decode_lab(reply_records[0],{7:{"11"*32}},by_hash),"wrong_pin",results)
    invalid(lambda: decode_lab(reply_records[0][:-1],bind,by_hash),"truncated",results)
    invalid(lambda: decode_lab(reply_records[0]+b"\0",bind,by_hash),"extra_bytes",results)
    invalid(lambda: decode_lab(lab_reply(7,1,{7:1}),bind,by_hash),"undeclared_field",results)
    invalid(lambda: lab_reply(7,65536,{1:1}),"revision_overflow",results)
    invalid(lambda: lab_reply(7,1,{1:256}),"large_value_needs_fallback",results)
    binding_raw = struct.pack(">H",7) + parent
    return {"warm_lab_app_each":9,"warm_lab_20":sum(map(len,reply_records)),
            "cold_lab_min_handle_pin_bytes":len(binding_raw),
            "cold_lab_handle_pin_hex":binding_raw.hex(),
            "lab_parent_is_full_SCRIBE_ID1":pin,
            "lab_priced_in_existing_experimental_x_framing_20":framed_opaque_lab_total,
            "actual_legacy_T_plus_20_independent_F_streams_bytes":legacy_slot_payload,
            "legacy_T_hex":framed([reply_t]).hex(),
            "warm_text_ref_20_real_SCRIBE":
            sum(v["real_text_ref_bytes"] for v in outputs.values()),
            "text_ref_comparison":"values + legacy navigation only, not semantic binding or revision; don't claim measured deployed wire savings",
            "cases":results,"sequence_vectors":outputs,
            "lab_missing_costs":"scope handshake, authenticated peer/station if used, retries, all transport/CRC, reply authorization, locations and longer typed alternatives"}

def check_interactive():
    # Real static object drawing; separate viewer-only tests skip unknown/missing
    # modifiers without regenerating these bytes. Not an implementation of modifiers.
    b = Builder(400,180,bg="white")
    for i, label in enumerate(("Check box", "Choice", "Slider", "Text", "Confirm",
                               "Cancel", "Progress", "Map toggle", "Timeline")):
        y = 16 + 17*i
        if label in ("Slider", "Progress", "Timeline"):
            b.line(8,y-4,58,y-4)
            b.rect(30,y-8,8,9,fill="lightgray")
        elif label in ("Confirm","Cancel","Text"):
            b.rect(8,y-9,55,11,fill="lightgray" if label=="Confirm" else None)
        else:
            b.rect(8,y-8,12,9)
        b.text(71,y,label,size=9)
    raw = F.encode(b.build(),file=False)
    assert F.encode(F.decode(raw),file=False)==raw
    def hit(x, y, shapes):
        # Later draw order wins. Bound clipping to the known static card.
        if not 0 <= x < 400 or not 0 <= y < 180:
            return None
        return next((name for name,x0,y0,x1,y1 in reversed(shapes)
                     if x0 <= x < x1 and y0 <= y < y1),None)
    overlaps = [("first",1,1,10,10),("last",6,6,12,12)]
    assert hit(6,6,overlaps)=="last" and hit(5,5,overlaps)=="first"
    assert hit(12,12,overlaps) is None and hit(-1,6,overlaps) is None
    state = {"pending":None,"steps":0,"ticks":0,"closed":False,"traffic":False}
    def snapshot(location=None):
        return j({"traffic":"yes" if state["traffic"] else "no"} |
                 ({"location":location} if location else {}))
    def action(event, location=None):
        # Deterministic one-step local viewer probe, not a production interpreter.
        if state["closed"] or state["steps"] >= 8:
            return "inactive"
        state["steps"]+=1
        if event=="toggle":
            state["traffic"]=not state["traffic"]
            state["pending"]=None
        elif event=="preview":
            state["pending"]=snapshot(location)
        elif event=="confirm":
            if state["pending"] != snapshot(location):
                state["pending"]=None
                return "confirmation-required"
            state["pending"]=None
            return "confirmed-local-only"
        elif event=="advance":
            state["ticks"]=min(100,state["ticks"]+40)
        elif event=="exit":
            state.update(pending=None,ticks=0,closed=True)
        else:
            return "unsupported-static"
        return "ok"
    assert action("toggle")=="ok"
    assert action("preview")=="ok" and b"location" not in state["pending"]
    assert action("preview","AA00aa")=="ok" and b"AA00aa" in state["pending"]
    assert action("confirm","AA01bb")=="confirmation-required" and state["pending"] is None
    assert action("preview","AA00aa")=="ok"
    assert action("confirm")=="confirmation-required"
    assert action("advance")=="ok" and state["ticks"]==40
    assert action("exit")=="ok" and action("advance")=="inactive"
    assert (state["steps"],state["ticks"],state["pending"])==(8,0,None)
    reopened = {"pending":None,"steps":0,"ticks":0,"closed":False,"traffic":False}
    assert reopened["ticks"]==0 and reopened["pending"] is None
    return {"static_nine_behavior_labels_wire_bytes":len(raw),"static_scribe":raw.hex(),
            "static_zero_extra_fallback":True, "lab_event_cap":8, "lab_timeline_tick_cap":100,
            "cases":["unchanged static fallback","topmost hit and clip","omitted location absent",
                     "exact location preview","changed/omitted location invalidates confirmation",
                     "monotone timeline step","close cancels pending and timeline","reopen has no inherited state"],
            "scope":"Static base uses the existing encoder. Policy traces are lab-only, not production modifiers or latency qualification."}


def spotter_tally():
    records = [{"station":f"SIM{i+1:02d}","revision":1,"hail_mm":25 if i%4 else 0,
                "wind_kmh": 40+i, "wind_basis":"measured" if i%2==0 else "estimated",
                "tornado_funnel":("tornado","funnel","none","none")[i%4],
                "flooding":i%2==0,"damage":i%4!=0,"time":1000+i,
                **({"grid":("AA00aa","AA01aa","AA10aa")[i%3]} if i not in {2,17} else {})}
               for i in range(20)]
    def count(latest):
        return {"hail":sum(r["hail_mm"]>0 for r in latest),
                "measured":sum(r["wind_basis"]=="measured" for r in latest),
                "estimated":sum(r["wind_basis"]=="estimated" for r in latest),
                "funnel":sum(r["tornado_funnel"]=="funnel" for r in latest),
                "tornado":sum(r["tornado_funnel"]=="tornado" for r in latest),
                "flooding":sum(r["flooding"] for r in latest), "damage":sum(r["damage"] for r in latest),
                "map_groups":{g:[r["station"] for r in latest if r.get("grid")==g]
                              for g in sorted({r["grid"] for r in latest if "grid" in r})}}
    first = count(records)
    revised = records[0] | {"revision": 2, "hail_mm":25,"tornado_funnel":"none","flooding":False}
    revised.pop("grid")
    after = count([revised,*records[1:]])
    assert (first["hail"], first["funnel"], first["tornado"], first["flooding"], first["damage"]) == (15,5,5,10,15)
    assert sum(map(len,first["map_groups"].values()))==18
    assert sum(map(len,after["map_groups"].values()))==17
    assert after["hail"]==16 and after["flooding"]==9 and after["tornado"]==4
    def map_wire(tally):
        b = Builder(400,160,bg="white")
        b.text(8,14,"Fictional spotter tally - exercise only",size=9)
        b.text(8,27,f"Hail {tally['hail']}; measured {tally['measured']}; estimated {tally['estimated']}",size=8)
        b.text(8,40,f"Funnel {tally['funnel']}; tornado {tally['tornado']}; flood {tally['flooding']}; damage {tally['damage']}",size=8)
        points = {"AA00aa": (10,55), "AA01aa": (126,55), "AA10aa": (10,103)}
        for grid,ids in sorted(tally["map_groups"].items()):
            x,y = points[grid]
            b.rect(x,y,112,44); b.text(x+3,y+12,f"{grid}  {len(ids)} reports",size=9)
        raw = F.encode(b.build(),file=False)
        assert raw == F.encode(F.decode(raw),file=False)
        return {"stream_bytes":len(raw),"hex":raw.hex()}
    return {"fictional_records":records,"latest_confirmed_revision":revised,"original_tally":first,
            "revised_tally":after,"actual_original_map":map_wire(first),"actual_revised_map":map_wire(after),
            "map_note":"Coarse fictional grid cells only. This is an existing SCRIBE drawing of the viewer projection, not a new network report."}

def main():
    pins, forms_result, legacy, fv, lab = check_forms()
    r = {"basename":"SCRIBE forms Phase 3","repository_baseline":"8f76abf",
         "form_pins":pins,"flat_wire":forms_result,"installed_legacy_records":legacy,
         "composition_lab":lab,"form_vectors":fv,"reply_vectors":check_replies(fv),
         "interactive_vectors":check_interactive(),"fictional_spotter":spotter_tally()}
    output = json.dumps(r,indent=2,sort_keys=True)+"\n"
    if len(sys.argv)>1 and sys.argv[1]=="--check":
        assert (OUT/"results.json").read_text() == output, "result changed"
        print("form vectors and measurements match exactly")
    else:
        print(output,end="")

if __name__ == "__main__": main()
