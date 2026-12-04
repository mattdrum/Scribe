"""SCRIBE: compact vector-drawing bytecode for amateur-radio image exchange."""
from .format import encode, decode, Chunk, crc16  # noqa
from .builder import Builder  # noqa
from . import parametric
