import io

import pytest
from scribe import receive_io


def test_ordinary_file_and_stream_honor_exact_tiny_limit(tmp_path):
    path = tmp_path / "short.bin"
    path.write_bytes(b"abc")
    assert receive_io.read_file(path, 3) == b"abc"
    assert receive_io.read_bounded(io.BytesIO(b"abc"), 3) == b"abc"
    with pytest.raises(receive_io.InputLimit):
        receive_io.read_file(path, 2)
    with pytest.raises(receive_io.InputLimit):
        receive_io.read_bounded(io.BytesIO(b"abc"), 2)
