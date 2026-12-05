from scribe import hershey


def test_unsupported_font_ids_share_the_cached_default():
    hershey._font.cache_clear()
    hershey._cached_layout.cache_clear()
    fallback = hershey.font(0)
    expected = hershey.text_layout(0, "N0SIM")
    for fid in (-1, len(hershey.FONTS), len(hershey.FONTS) + 1):
        assert hershey.font(fid) is fallback
        assert hershey.text_layout(fid, "N0SIM") is expected
    assert hershey._font.cache_info().currsize == 1
    assert hershey._cached_layout.cache_info().currsize == 1


def test_long_text_does_not_stay_in_the_layout_cache():
    before = hershey._cached_layout.cache_info().currsize
    hershey.text_layout(0, "x" * 129)
    assert hershey._cached_layout.cache_info().currsize == before
