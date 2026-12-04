use scribe_core::{
    decode::{decode, Policy},
    encode::encode_doc,
    render_doc,
};
use std::{fs, path::Path};

#[test]
fn parametric_streams_round_trip_and_render() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../spec/parametric/streams");
    let files = fs::read_dir(root)
        .unwrap()
        .collect::<Result<Vec<_>, _>>()
        .unwrap();
    assert_eq!(files.len(), 8);
    for file in files {
        let bytes = fs::read(file.path()).unwrap();
        let decoded = decode(&bytes, Policy::Reject).unwrap();
        assert_eq!(
            encode_doc(&decoded.value).unwrap(),
            bytes,
            "{:?}",
            file.file_name()
        );
        let view = render_doc(&bytes, 0., 0);
        assert!(view.svg.contains("<svg"), "{:?}", file.file_name());
        if file.file_name() == "alt.sbrd" {
            assert!(view.svg.contains("<desc>W1AW bulletin</desc>"));
        }
    }
}
