#[test]
fn ordinary_feature_card_keeps_its_avif_image_in_the_browser_svg() {
    let data = include_bytes!("../../../scribe/samples/p2/features.sbrd");
    let view = scribe_core::render_doc(data, 0.0, 0);
    assert!(view.svg.contains("href=\"data:image/avif;base64,"));
    assert!(!view.notices.iter().any(|notice| notice.starts_with("raster omitted")));
}
