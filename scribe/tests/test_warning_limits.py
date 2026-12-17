from scribe import notice, textlayout


def test_skipped_op_warning_retains_only_a_small_sample():
    skipped = notice.SkippedOps()
    for code in range(20):
        skipped.append(code)
    assert len(skipped.sample) == 12
    assert "Skipped 20 unknown op(s)" in skipped.message()
    assert "and 8 more" in skipped.message()


def test_wrap_measures_each_word_instead_of_rebuilding_prefixes():
    seen = []
    charged = []
    words = "one two three four"
    rows = notice.wrap_banner([words], 8, width=lambda s: seen.append(s) or len(s), charge=charged.append)
    assert rows == ["one two", "three", "four"]
    assert seen == [" ", "one", "two", "three", "four"]
    assert charged == [len(words) + 1, 1, 1, 1, 1]
    retained = notice.bounded_messages([str(i) + "x" * 400 for i in range(20)])
    assert len(retained) == notice.MAX_MESSAGES
    assert max(map(len, retained)) <= notice.MAX_MESSAGE_CHARS
    assert retained[-1] == notice.OMITTED


def test_svg_truncated_warning_banner_does_not_keep_sender_text():
    from scribe import format as F
    from scribe.render import Interpreter, LIMIT_NOTE
    from scribe.svgio import SvgBackend

    doc = F.Doc()
    doc.append(F.Chunk("H", w=160, h=80))
    doc.warnings = ("A regular notice about a missing optional component.",)
    be = SvgBackend()
    interp = Interpreter(be)
    interp.budget.fuel = F.ReceiveFuel(10)
    interp.run(doc)
    assert interp.notices == [LIMIT_NOTE]
    assert "missing optional component" not in be.svg()


def test_form_layout_reuses_measurements_for_height_and_output():
    measured, charged = [], []
    words = textlayout.Words("hello world\n\nreports now", lambda s: measured.append(s) or len(s),
                            charged.append, literal_spaces=True)
    assert words.line_count(8) == 5
    assert words.line_count(40) == 3
    assert words.measured_lines(8, limit=2) == [("hello", 5), ("world", 5)]
    assert measured == [" ", "hello", "world", "", "reports", "now"]
    assert charged[0] == len("hello world\n\nreports now") + 1


def test_layout_refuses_before_reading_font_metrics():
    import pytest
    from scribe import format as F

    def unexpected_measurement(s):
        pytest.fail("did not debit work before measuring " + s)

    with pytest.raises(F.ReceiveWorkLimit):
        textlayout.Words("one two", unexpected_measurement, F.ReceiveFuel(2).charge)


def test_bounded_lines_reports_soft_wrap_without_remeasuring_words():
    measured = []
    text = " ".join(["status"] * 65)
    words = textlayout.Words(text, lambda s: measured.append(s) or len(s),
                            lambda _: None, literal_spaces=True)
    rows, omitted = words.bounded_lines(6)
    assert rows == [("status", 6)] * 64
    assert omitted
    assert measured == [" "] + ["status"] * 65


def test_duplicate_notice_budget_keeps_required_warning_and_signals_omission():
    required = "Required form warning"
    visited = []
    def messages():
        for i in range(100):
            visited.append(i)
            yield required if i == 0 else "repeat"
    assert notice.bounded_messages(messages()) == [required, "repeat", notice.OMITTED]
    assert len(visited) == notice.MAX_MESSAGES + 1
    assert notice.bounded_messages(["same"] * notice.MAX_MESSAGES) == ["same"]


def test_narrow_banner_fits_a_compact_omission_indicator():
    for messages in (["one"] * 12, ["one", notice.OMITTED]):
        rows = notice.wrap_banner(messages, 4, width=len, charge=lambda _: None)
        assert rows[0] == "one" and rows[-1] == "..."
        assert len(rows) <= notice.MAX_BANNER_LINES
