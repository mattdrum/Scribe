"""Common application admission for multipart receive; narrower link limits still apply."""
from .format import MAX_INPUT_BYTES

MAX_PARTS = 4096


class ReassemblyError(ValueError):
    pass


def check_count(count: int, maximum: int = MAX_PARTS) -> None:
    if type(count) is not int or not 1 <= count <= min(maximum, MAX_PARTS):
        raise ReassemblyError("part count exceeds the reassembly limit or is zero")


def check_index(index: int, count: int) -> None:
    """Validate a normalized zero-based index."""
    check_count(count)
    if type(index) is not int or not 0 <= index < count:
        raise ReassemblyError("part index is outside the declared count")


def add_bytes(used: int, incoming: int, limit: int = MAX_INPUT_BYTES) -> int:
    limit = min(limit, MAX_INPUT_BYTES)
    if (type(used) is not int or type(incoming) is not int
            or not 0 <= used <= limit or not 0 <= incoming <= limit - used):
        raise ReassemblyError("assembled message exceeds the receive limit")
    return used + incoming


def reconstruction_size(count: int, width: int, tail: int | None = None,
                        limit: int = MAX_INPUT_BYTES) -> int:
    """Check reserved output geometry, including missing spans, before allocating."""
    check_count(count)
    last = width if tail is None else tail
    if type(width) is not int or type(last) is not int or not 0 <= last <= width:
        raise ReassemblyError("invalid fragment geometry")
    return add_bytes((count - 1) * width, last, limit)
