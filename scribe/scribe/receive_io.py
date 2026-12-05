"""Byte admission for local files and network responses before materialization."""

import os

MAX_FILE_BYTES = 4 * 1024 * 1024


class InputLimit(ValueError):
    pass


def read_bounded(source, limit=MAX_FILE_BYTES):
    if limit < 0:
        raise ValueError("invalid input limit")
    data = source.read(limit + 1)
    if len(data) > limit:
        raise InputLimit("input exceeds the SCRIBE receive limit")
    return data


def read_file(path, limit=MAX_FILE_BYTES):
    with open(path, "rb") as source:
        if os.fstat(source.fileno()).st_size > limit:
            raise InputLimit("input exceeds the SCRIBE receive limit")
        return read_bounded(source, limit)
