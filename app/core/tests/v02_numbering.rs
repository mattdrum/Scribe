use scribe_core::encode::{chunk_account, command_sizes, command_sizes_for_grammar};
use scribe_core::read::{crc16, with_receive_scope, R};
use scribe_core::{decode, encode_doc, DecErr, Policy};
use serde_json::{json, Value};

#[allow(dead_code)]
#[path = "../src/v02_tables.rs"]
mod v02_tables;

use v02_tables::{ALPHA_OF_V02, V02_OF_ALPHA};

const CROSSREF: &str = include_str!("../../../spec/v02/opcode-crossref-alpha-to-0.2.csv");
const V02_HEADER: &[u8] = &[0x02, 0x00];
const ALPHA_HEADER: &[u8] = &[0x01, 0x00, 0x01];

fn drawing(grammar: u8, ops: &Value) -> Vec<u8> {
    encode_doc(&json!({
        "grammar": grammar, "form": "stream", "libset": 1,
        "chunks": [{"type": "D", "pass": 0, "ops": ops}]
    }))
    .unwrap_or_else(|err| panic!("grammar {grammar}, {ops}: {err}"))
}

fn frame(header: &[u8], payload: &[u8]) -> Vec<u8> {
    let mut wire = header.to_vec();
    let start = wire.len();
    wire.extend([b'D', u8::try_from(payload.len()).unwrap()]);
    wire.extend(payload);
    wire.extend(crc16(&wire[start..]).to_be_bytes());
    wire
}

fn drawing_payload<'a>(wire: &'a [u8], header: &[u8]) -> &'a [u8] {
    with_receive_scope(|| {
        let mut r = R::new(wire.strip_prefix(header).unwrap());
        assert_eq!(r.u8().unwrap(), b'D');
        let size = r.size().unwrap();
        r.raw(size).unwrap()
    })
}

fn decoded_ops(wire: &[u8]) -> Value {
    decode(wire, Policy::BestEffort).unwrap().value["chunks"][0]["ops"].clone()
}

#[test]
fn every_alpha_opcode_uses_the_cross_reference_number() {
    // One valid, canonical JSON operation per row of the cross-reference.
    let cases: Vec<Value> = serde_json::from_str(
        r##"[
            ["NOP"],
            ["END"],
            ["REQLIB",1,1,{"$hex":"01020304"}],
            ["LAYER",1,1,"test"],
            ["XOP",1,{"$hex":"010203"}],
            ["XOPM",1,{"$hex":"010203"}],
            ["FILL",1],
            ["STROKE",1],
            ["WIDTH",1],
            ["FONT",1],
            ["TSIZE",1],
            ["TALIGN",1],
            ["TCOLOR",1],
            ["CAPJOIN",1],
            ["DASH",[2,3]],
            ["SHIFT",1],
            ["ALPHA",1],
            ["MARKERS",1,1,1],
            ["DASHOFF",1],
            ["COLOR",1,1,1,1],
            ["COLORA",1,1,1,1,1],
            ["LINGRAD",1,1,1,1,1,[[0,1],[255,2]]],
            ["RADGRAD",1,1,1,1,[[0,1],[255,2]]],
            ["HATCH",1,1,1,1,1,1],
            ["PATTERN",1,1,1,[["TSIZE",2],["USE",300,[1,2],0]]],
            ["MOVE",[3,4]],
            ["LINE",[3,4]],
            ["POLYLINE",[[1,2],[3,4]]],
            ["POLYGON",[[1,2],[3,4]]],
            ["RECT",[3,4],1,1],
            ["RRECT",[3,4],1,1,1],
            ["CIRCLE",[3,4],1],
            ["ELLIPSE",[3,4],1,1],
            ["ARC",[3,4],1,1,1],
            ["PIE",[3,4],1,1,1],
            ["CLIP",1],
            ["CLIPRECT",[3,4],1,1],
            ["P_MOVE",[3,4]],
            ["P_LINE",[3,4]],
            ["P_LINES",[[1,2],[3,4]]],
            ["P_CUBIC",[[1,2],[3,4],[5,6]]],
            ["P_CUBICS",[[[1,2],[3,4],[5,6]]]],
            ["P_SCUBIC",[[1,2],[3,4]]],
            ["P_SCUBICS",[[[1,2],[3,4]]]],
            ["P_QUAD",[[1,2],[3,4]]],
            ["P_QUADS",[[[1,2],[3,4]]]],
            ["P_TQUAD",[3,4]],
            ["P_TQUADS",[[1,2],[3,4]]],
            ["P_CATMULL",[[1,2],[3,4]]],
            ["P_CATMULL_CL",[[1,2],[3,4]]],
            ["P_BSPLINE",[[1,2],[3,4]]],
            ["P_BSPLINE_CL",[[1,2],[3,4]]],
            ["P_CLOSE"],
            ["P_END",1],
            ["TEXT",[3,4],"test"],
            ["FIELD",[3,4],1],
            ["TABLE",[3,4],[0,[5],2,[["cell"]]]],
            ["TEXTPATH",1,1,"test"],
            ["QR",[3,4],1,1,"test"],
            ["CHART",[3,4],1,1,1,1],
            ["MAPVIEW",[3,4],1,1,1,1,1,1,1,1],
            ["GEOPATH",1,[0,[[1,2],[3,4]]]],
            ["GEOMARK",1,1,1,"test"],
            ["GROUNDTRACK",1,1,1,1],
            ["SCHEM",{"$hex":"00000100000000"}],
            ["PUSH"],
            ["POP"],
            ["TRANSLATE",1,1],
            ["SCALE",1,1],
            ["ROTATE",1],
            ["MATRIX",1,1,1,1,1,1],
            ["SYMDEF",1,[["TSIZE",2],["USE",300,[1,2],0]]],
            ["USE",1,[3,4],1],
            ["REPEAT",1,1,1,1,[["TSIZE",2],["USE",300,[1,2],0]]],
            ["OBJ",1,[3,4]],
            ["OBJ_END"],
            ["TIMELINE",1,1,1],
            ["TRACK",1,1,1,[[1,2]]],
            ["MORPH",1,1,[[1,2,3,4]]],
            ["PMORPH",1,0,[2,3]],
            ["TEMPO",1],
            ["TPQ",1],
            ["PROGRAM",1,1],
            ["NOTES",1,[[0,60,100,1]]],
            ["CW",1,1,1,1,"test"],
            ["TONE",1,1,1,1,1],
            ["CHIRP",1,1,1,1,1],
            ["WAIT",1],
            ["START",1],
            ["START_KEY",1,1,1],
            ["VOLUME",1],
            ["PATDEF",1,1,[[0,60,100,1]]],
            ["PLAY",1,1,1,1],
            ["META",[[1,"test"],[2,-1]]],
            ["GEO",1,1,1,[[1,"test"],[2,-1]]],
            ["GRID",1,1],
            ["APRS",1,1,1,1,[[1,"test"],[2,-1]]],
            ["VCARD",[[1,"test"],[2,-1]]],
            ["QSO",[[1,"test"],[2,-1]]],
            ["SCHED",1,1,[[[1,"row"]]]],
            ["DATASET",1,[[1,"test"],[2,-1]],[["series",[1,2]]]],
            ["ORBIT",1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,"test","test"],
            ["HASH",1,1,{"$hex":"010203"}],
            ["SIG",1,"test",{"$hex":"010203"},{"$hex":"010203"}],
            ["WPT",1,2,3,null,null,4,"wpt",""],
            ["ROUTE",1,"route",0,[]],
            ["GTRACK",1,"track",0,[]],
            ["AREA",1,"area",0,[]],
            ["MOPT",0,1,0],
            ["MWPT",1,1,1],
            ["MROUTE",1,1],
            ["MTRACK",1,1],
            ["MAREA",1,1,1,1],
            ["MRINGS",3,4,1,1,1,1],
            ["MLINE",3,4,1,1,1,"test"],
            ["MRAY",3,4,1,1,1,1,"test"],
            ["MGRID",1,1,1],
            ["MSCALE",1,1],
            ["MNORTH",1,1],
            ["MLEGEND",0,[[1,2,"legend"]]],
            ["MCOORD",3,4,1,1,"test"],
            ["MTEXT",3,4,1,"test"],
            ["MDECL",0,1,0],
            ["MLAYER",0,0,1],
            ["M3_LATHE",1,1,1,1,[[1,2],[3,4]]],
            ["M3_EXTRUDE",1,1,1,1,[[1,2],[3,4]]],
            ["M3_MESH",1,1,[[0,0,0],[1,0,0],[0,1,0]],[[0,1,2]]],
            ["M3_WIRE",1,1,1,[[[1,2,3]]]],
            ["M3_PLACE",1,1,1,1,1,1,1,1,1,1,1],
            ["M3_REPEAT",1,1,1,1,1,1,1,1,1,1],
            ["M3_CAMERA",1,1,1,1],
            ["M3_LIGHT",1,1,1],
            ["M3_DRAW",1,[3,4],1,1],
            ["LINK",[3,4],1,1,1,"test"],
            ["IMAGE",[3,4],1,1,1,{"$hex":"010203"}],
            ["PRIV_F0",{"$hex":"010203"}],
            ["PRIV_F1",{"$hex":"010203"}],
            ["PRIV_F2",{"$hex":"010203"}],
            ["PRIV_F3",{"$hex":"010203"}],
            ["PRIV_F4",{"$hex":"010203"}],
            ["PRIV_F5",{"$hex":"010203"}],
            ["PRIV_F6",{"$hex":"010203"}],
            ["PRIV_F7",{"$hex":"010203"}],
            ["PRIV_F8",{"$hex":"010203"}],
            ["PRIV_F9",{"$hex":"010203"}],
            ["PRIV_FA",{"$hex":"010203"}],
            ["PRIV_FB",{"$hex":"010203"}],
            ["PRIV_FC",{"$hex":"010203"}],
            ["PRIV_FD",{"$hex":"010203"}],
            ["PRIV_FE",{"$hex":"010203"}],
            ["PRIV_FF",{"$hex":"010203"}]
    ]"##,
    )
    .unwrap();
    let rows: Vec<_> = CROSSREF.lines().skip(1).collect();
    assert_eq!(rows.len(), 151);
    assert_eq!(cases.len(), rows.len());
    for (op, row) in cases.into_iter().zip(rows) {
        let mut columns = row.split(',');
        let alpha_code = u8::from_str_radix(&columns.next().unwrap()[2..], 16).unwrap();
        let name = columns.next().unwrap();
        let v02_code = u8::from_str_radix(&columns.next().unwrap()[2..], 16).unwrap();
        assert_eq!(op[0], name);
        let ops = json!([op]);
        let alpha = drawing(1, &ops);
        assert_eq!(
            drawing_payload(&alpha, ALPHA_HEADER)[1],
            alpha_code,
            "{name}"
        );
        let wire = drawing(2, &ops);
        assert_eq!(drawing_payload(&wire, V02_HEADER)[0], v02_code, "{name}");
        let doc = decode(&wire, Policy::BestEffort).unwrap();
        assert_eq!(doc.value["chunks"][0]["ops"], ops, "{name}");
        assert_eq!(encode_doc(&doc.value).unwrap(), wire, "{name}");
    }
}

#[test]
fn grammar_two_distinguishes_skippable_reserved_and_reassigned_codes() {
    let wire = frame(V02_HEADER, &[0xd2, 2, 0x06, 0x6a, 0x01]);
    let doc = decode(&wire, Policy::Reject).unwrap();
    assert_eq!(doc.value["chunks"][0]["ops"], json!([["END"]]));
    assert_eq!(
        doc.value["warnings"],
        json!(["Skipped 1 unknown op(s) (0xd2) from a newer core version."])
    );

    let reserved = frame(V02_HEADER, &[0x06, 0]);
    for policy in [Policy::Reject, Policy::BestEffort] {
        let Err(DecErr::Reject(reason)) = decode(&reserved, policy) else {
            panic!("grammar 2 accepted reserved opcode 0x06");
        };
        assert_eq!(
            reason,
            "unknown opcode 0x06 at 0 (reserved; stream invalid)"
        );
    }

    let qr = frame(V02_HEADER, &[0x6a, 0, 0, 10, 0, 0]);
    assert_eq!(decoded_ops(&qr), json!([["QR", [0, 0], 10, 0, ""]]));

    let future = frame(&[3, 0, 1], &[0, 0x06, 2, 0x00, 0x01, 0x14, 5]);
    let future = decode(&future, Policy::Reject).unwrap();
    assert_eq!(future.value["chunks"][0]["ops"], json!([["TSIZE", 5]]));
    assert!(future.value["warnings"][1]
        .as_str()
        .unwrap()
        .contains("Skipped 1 unknown op"));
}

#[test]
fn use_ids_map_in_both_directions() {
    for (id, global) in [
        (128, 5120),
        (300, 16684),
        (5, 5),
        (700, 700),
        (u64::MAX, u64::MAX),
    ] {
        let ops = json!([["USE", id, [0, 0], 1]]);
        let wire = drawing(2, &ops);
        with_receive_scope(|| {
            let mut r = R::new(drawing_payload(&wire, V02_HEADER));
            assert_eq!(r.u8().unwrap(), 0x59);
            assert_eq!(r.u().unwrap(), global);
        });
        assert_eq!(decoded_ops(&wire), ops);
    }
}

#[test]
fn nested_op_bodies_and_size_accounting_follow_the_grammar() {
    let body = json!([["USE", 300, [0, 0], 1]]);
    let ops = json!([
        ["SYMDEF", 5, body],
        ["REPEAT", 1, 0, 0, 0, body],
        ["PATTERN", 2, 3, 4, body],
    ]);
    let wire = drawing(2, &ops);
    let payload = drawing_payload(&wire, V02_HEADER);
    let v02_use = [0x59, 0xac, 0x82, 0x01, 0, 0, 1];
    assert_eq!(
        payload
            .windows(v02_use.len())
            .filter(|p| *p == v02_use)
            .count(),
        3
    );
    assert_eq!(decoded_ops(&wire), ops);

    let alpha = drawing(1, &ops);
    assert_eq!(decoded_ops(&alpha), ops);
    assert_eq!(command_sizes(&ops).unwrap(), [9, 12, 11]);
    assert_eq!(command_sizes_for_grammar(&ops, 2).unwrap(), [10, 13, 12]);
    assert_eq!(
        chunk_account(&alpha),
        [('D', alpha.len() - ALPHA_HEADER.len())]
    );
    assert_eq!(chunk_account(&wire), [('D', wire.len() - V02_HEADER.len())]);
}

#[test]
fn generated_opcode_tables_are_inverses() {
    for (from, to) in [
        (&ALPHA_OF_V02, &V02_OF_ALPHA),
        (&V02_OF_ALPHA, &ALPHA_OF_V02),
    ] {
        let mut mapped = 0;
        for (source, &target) in from.iter().enumerate() {
            if target == 0x100 {
                continue;
            }
            assert_eq!(usize::from(to[usize::from(target)]), source);
            mapped += 1;
        }
        assert_eq!(mapped, 151);
    }
}
