"""Test the STX receive cap with only ordinary encoded strings and a small ledger."""

from scribe import format as F, textcode


def test_decoded_stx_is_metered_across_chunks_retaining_raw_sibling():
    message = "Generator fuel and cots"
    assert len(textcode.encode(message)) < len(message)
    src = F.Doc()
    for index, op in enumerate((("TEXT", (0, 0), message),
                                ("TEXT", (0, 0), message),
                                ("NOP",))):
        c = F.Chunk("D")
        c.pass_, c.ops = index, [op]
        src.append(c)
    wire = F.encode(src, file=False)
    assert len(F.decode(wire)) == 3
    fuel = F.ReceiveFuel(stx_remaining=len(message))
    result = F.decode(wire, _fuel=fuel)
    assert [c.pass_ for c in result] == [0, 2]
    assert result[0].ops == src[0].ops
    assert result.receive_stx_left == 0
    assert any(textcode.OUTPUT_ERR in note for note in result.warnings)
    assert 0 < fuel.remaining < F.MAX_RECEIVE_WORK
