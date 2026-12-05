use serde_json::Value;

#[test]
fn decoded_schematic_spice_export_keeps_electrical_topology() {
    let fixtures: Value = serde_json::from_str(include_str!("../../../conformance/app-completeness/spice.json")).unwrap();
    for row in fixtures.as_array().unwrap() {
        let hex = row["hex"].as_str().unwrap();
        let (pairs, rest) = hex.as_bytes().as_chunks::<2>();
        assert!(rest.is_empty());
        let bytes: Vec<_> = pairs.iter().map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap()).collect();
        let result = scribe_core::view::render_with_opts(&bytes, &[], 0.0, 0, Default::default());
        let name = row["name"].as_str().unwrap();
        if let Some(expected) = row["rows"].as_array() {
            let lines: Vec<_> = result.spice.lines().collect();
            assert_eq!(lines.last(), Some(&".end"), "{name}: {:?} {}", result.notices, result.spice);
            let parts: Vec<_> = lines.iter().filter(|x| !x.starts_with(['*', '.'])).collect();
            assert_eq!(parts.len(), expected.len(), "{name}");
            for (&line, want) in parts.iter().zip(expected) {
                let tokens: Vec<_> = line.split_ascii_whitespace().collect();
                assert_eq!(tokens.len(), 4, "{line}");
                assert_eq!(tokens[0], want[0].as_str().unwrap());
                assert_eq!(tokens[1], want[1].as_str().unwrap());
                if let Some(expected_node) = want[2].as_str() {
                    assert_eq!(tokens[2], expected_node);
                } else {
                    assert!(tokens[2].starts_with("__scribe_open_"));
                }
                let value: f64 = tokens[3].parse().unwrap();
                let expected_value = want[3].as_f64().unwrap();
                assert!((value / expected_value - 1.0).abs() < 1e-12);
            }
            let mut damaged = bytes;
            *damaged.last_mut().unwrap() ^= 1;
            assert!(scribe_core::view::render_with_opts(&damaged, &[], 0.0, 0, Default::default()).spice.is_empty());
        } else {
            if let Some(paths) = row["rendered_paths"].as_array() {
                for path in paths {
                    assert!(result.svg.contains(&format!(r#"d="{}""#, path.as_str().unwrap())), "{name}: missing schematic path");
                }
            }
            assert!(result.spice.is_empty(), "{name}: {}", result.spice);
        }
    }
}
