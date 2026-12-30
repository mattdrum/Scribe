use super::*;

#[test]
fn unbundled_outline_uses_its_catalog_stroke_face() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    for (fid, fallback) in [
        (25, 6),
        (21, 1),
        #[cfg(not(feature = "bundled-outline-fonts"))]
        (105, 6),
        (255, 0),
    ] {
        i.cmds.clear();
        for font in [fid, fallback] {
            i.exec(&[json!(["FONT", font]), json!(["TEXT", [10, 20], "Test"])]);
        }
        let [mapped, expected] = i.cmds.as_slice() else {
            panic!("expected two text runs")
        };
        assert!(mapped.fill.is_none() && mapped.stroke.is_some());
        assert_eq!(mapped.segs, expected.segs);
        assert!(i.incomplete.is_empty());
    }
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn aligned_outline_uses_text_paint_and_restores_state() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.tsize = 1456.;
    i.st.fill = 3;
    i.st.stroke = 4;
    i.st.tcolor = 2;
    for (alignment, dx, dy) in [(0, 0., 0.), (5, -800., 728.), (10, -1600., 1456.)] {
        i.st.width = f64::from(alignment) + 2.;
        i.text_at(50., 60., "H", Some(alignment), 3.);
        let cmd = i.cmds.last().unwrap();
        assert!(matches!(cmd.fill, Some(Paint::Solid(255, 255, 255, 255))));
        assert!(cmd.stroke.is_none() && !cmd.evenodd && cmd.segs.contains(&Seg::Z));
        // First two H points from Python at the native cap height.
        assert_eq!(cmd.segs.first(), Some(&Seg::M(Pt(106. + dx, 60. + dy))));
        assert_eq!(cmd.segs.get(1), Some(&Seg::L(Pt(106. + dx, -115. + dy))));
        assert_eq!((i.st.fill, i.st.stroke, i.st.font), (3, 4, 105));
        assert_eq!(i.st.width, f64::from(alignment) + 2.);
    }
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn outline_unicode_and_per_character_stroke_fallback() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.tsize = 1456.;
    i.text_at(10., 20., "A\u{7f}é", None, 1.);
    let [filled, fallback] = i.cmds.as_slice() else {
        panic!("expected outline and stroke")
    };
    assert!(filled.fill.is_some() && filled.stroke.is_none());
    assert!(filled.segs.iter().any(|s| matches!(s, Seg::Q(..))));
    assert!(fallback.stroke.is_some() && fallback.fill.is_none());
    // The Hershey-only glyph begins after A's 1512 font units.
    assert_eq!(fallback.segs.first(), Some(&Seg::M(Pt(1522., -1436.))));
    assert!(i.incomplete.is_empty());
    assert_eq!(i.st.font, 105);
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn textpath_rotates_about_each_unkerned_advance_center() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.exec(&[
        json!(["FONT", 105]),
        json!(["TSIZE", 1456]),
        json!(["P_MOVE", [10, 0]]),
        json!(["P_LINE", [10, 4000]]),
        json!(["TEXTPATH", 1, 3, "AV"]),
    ]);
    let [cmd] = i.cmds.as_slice() else {
        panic!("expected one filled TEXTPATH")
    };
    assert!(cmd.fill.is_some() && cmd.stroke.is_none() && cmd.segs.contains(&Seg::Z));
    // Python glyph_at: A starts at (41, 0), then (41, -175). Along a vertical
    // path the 3047-unit sum of the individual advances centers at y = 2003.
    let [Seg::M(a), Seg::L(b), ..] = cmd.segs.as_slice() else {
        panic!("A contour")
    };
    assert!((a.0 - 10.).abs() < 1e-9 && (a.1 - 520.5).abs() < 1e-9);
    assert!((b.0 - 185.).abs() < 1e-9 && (b.1 - 520.5).abs() < 1e-9);
    assert!(i.incomplete.is_empty());
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn map_collision_and_label_boxes_use_kerned_width() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.tsize = 1456.;
    i.st.mapopt.collide = true;
    i.map_label(0., 0., "AV", 5., 0.);
    assert_eq!(i.labels.last().unwrap().2, 2847.);
    assert!(i.cmds.last().unwrap().fill.is_some());
    i.cmds.clear();
    let label_box = crate::lbox::LBox {
        shape: 1,
        pad: Some((0, 0)),
        ..Default::default()
    };
    i.lbox_text(10., 20., "AV", Some(label_box), false);
    let [frame, lettering] = i.cmds.as_slice() else {
        panic!("expected box and text")
    };
    assert!(frame.segs.contains(&Seg::L(Pt(2857., 20.))));
    assert!(lettering.stroke.is_none());
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn missing_textpath_glyph_uses_notdef_width_and_ignores_markers() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.tsize = 1456.;
    i.st.markers = (1, 1, 10.);
    i.text_on_path(
        &[Seg::M(Pt(10., 0.)), Seg::L(Pt(10., 4000.))],
        0,
        0.,
        "A\u{7f}V",
    );
    let [fill, stroke] = i.cmds.as_slice() else {
        panic!("filled letters and one Hershey glyph")
    };
    assert!(fill.fill.is_some() && fill.stroke.is_none());
    assert!(stroke.stroke.is_some() && stroke.fill.is_none());
    // A has a 1512-unit advance. Rotating Hershey's (0,-1456) through 90°.
    let Some(Seg::M(Pt(x, y))) = stroke.segs.first() else {
        panic!("stroke origin")
    };
    assert!((x - 1466.).abs() < 1e-9 && (y - 1512.).abs() < 1e-9);
    assert_eq!(i.st.markers, (1, 1, 10.));
    assert!(i.incomplete.is_empty());
}

#[test]
fn receiver_unicode_is_clipped_painted_and_xml_escaped() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 25; // Catalog fallback has no CJK glyph.
    i.st.m = [1., 0., 0., 1., 3., 4.];
    i.push_clip(&rrect_segs(0., 0., 120., 80., 0.), false);
    let parent = i.st.clips.clone().unwrap();
    i.text_at(20., 40., "<中&", Some(5), 1.);
    let [cmd] = i.cmds.as_slice() else {
        panic!("one receiver text command")
    };
    assert!(cmd.fill.is_some() && cmd.stroke.is_none());
    // Headerless drawings acquire the default canvas after their D chunk.
    assert!(cmd.segs.contains(&Seg::L(Pt(DEFAULT_CANVAS.0, DEFAULT_CANVAS.1))));
    assert!(Arc::ptr_eq(i.st.clips.as_ref().unwrap(), &parent));
    assert!(Arc::ptr_eq(
        cmd.clips.as_ref().unwrap().parent.as_ref().unwrap(),
        &parent
    ));
    let (svg, notice) = to_svg(200, 120, &i.cmds, &i.patterns, &i.rasters, &i.tags);
    assert!(notice.is_none() && i.incomplete.is_empty());
    assert!(svg.contains("matrix(1 0 0 1 3 4)") && svg.contains("text-anchor=\"middle\""));
    assert!(svg.contains("x=\"20\" y=\"50\"") && svg.contains("&lt;中&amp;</text>"));
    assert_eq!(i.notices.len(), 1);
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn mixed_fallback_uses_reference_paint_order_and_stroke_width() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    (i.w, i.h) = (200., 120.);
    i.st.font = 105;
    i.st.tsize = 14.56;
    i.text_at(10., 20., "H中\u{7f}", Some(0), 3.);
    let [outline, stroke, native] = i.cmds.as_slice() else {
        panic!("three text paints")
    };
    assert!(outline.fill.is_some() && outline.clips.is_none());
    assert!(stroke.stroke.is_some() && stroke.width == 1.);
    let ClipGeometry::ReceiverText { origin, text, .. } = &native.clips.as_ref().unwrap().geometry
    else {
        panic!("receiver glyph")
    };
    assert_eq!((*origin, text.as_str()), (Pt(26., 20.), "中"));
    assert!(i.incomplete.is_empty() && i.st.clips.is_none());
}

#[cfg(feature = "bundled-outline-fonts")]
#[test]
fn dimension_table_frame_matches_outline_title_and_centers_cap_height() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.dim_view = Some(i.scene.annotation_view((0., 0., 0.), Pt(0., 0.), 1.));
    crate::dimdraw::draw(
        &mut i,
        &[crate::dims::Item::Param {
            title: Some("AV".into()),
            x: 10,
            y: 20,
            right: false,
            rows: vec![],
        }],
    );
    let [frame, title, _rule] = i.cmds.as_slice() else {
        panic!("dimension table")
    };
    let size = 7. * 0.9;
    let width = 2847. * (size / 1456.) + size;
    let Some(Seg::L(Pt(right, _))) = frame.segs.get(1) else {
        panic!("right edge")
    };
    assert!((right - (10. + width)).abs() < 1e-9);
    let Some(Seg::M(origin)) = title.segs.first() else {
        panic!("A")
    };
    let baseline = 20. + size * (0.1 + 0.8 + 0.5);
    assert!((origin.1 - baseline).abs() < 1e-9 && title.stroke.is_none());
    assert_eq!(i.st.tsize, 20.);
}

#[test]
fn boxed_text_prepays_measurement_and_hidden_textpath_spends_nothing() {
    let _fuel = fuel::Scope::enter();
    let mut i = Interp::new(0.);
    i.st.font = 105;
    i.st.hidden = true;
    let before = fuel::remaining();
    i.text_on_path(&[Seg::M(Pt(0., 0.)), Seg::L(Pt(50., 0.))], 0, 0., "hidden");
    assert_eq!(fuel::remaining(), before);
    i.st.hidden = false;
    assert!(fuel::charge(fuel::remaining().saturating_sub(2)));
    let b = crate::lbox::LBox {
        shape: 1,
        once: Some(1),
        ..Default::default()
    };
    i.lbox_start_group(
        &[json!(["NOP"]), json!(["TEXT", [10, 20], "large label"])],
        0,
        0,
        b,
    );
    assert!(fuel::denied() && i.lbox_group.is_none() && i.cmds.is_empty());
}
