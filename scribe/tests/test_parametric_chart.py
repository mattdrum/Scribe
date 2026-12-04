from scribe import format as f


def test_chart_template_and_future_field():
    w = f.W()
    f.encode_ops([("CHARTX", 16, {})], w)
    assert w.b == bytes.fromhex("6b 02 10 00")
    raw = bytes.fromhex("6b 05 10 80 80 04 ff 00")
    assert f.decode_ops(f.R(raw), len(raw), version=2)[0] == ("CHARTX", 16, {})


def test_header_versions():
    def version(ops):
        w = f.W()
        f.write_header(w, [f.Chunk("D", ops)])
        return w.b[0]
    assert version([("CHART", (0,0), 10, 10, 1, 1)]) == 1
    assert version([("REPEAT", 2, 1, 0, 0, [("CHARTX", 1, {})])]) == 2
