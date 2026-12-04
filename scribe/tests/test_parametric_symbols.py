import hashlib
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scribe"))
from scribe import lexicon
from scribe.parametric import stickers
from scribe.parametric.emoji import characters
from scribe.parametric.resources import registry


def test_lexicon_emoji_versions():
    assert lexicon.encode(lexicon.code_text("W1AW"))[0] == 1
    for i,text in characters().items():
        encoded=lexicon.encode(lexicon.Text([lexicon.Seg("emoji",i,True)]))
        assert encoded[0]==2
        assert lexicon.render(lexicon.decode(encoded))==" "+text


def test_packed_stickers():
    for v in registry("stickers-vectors")["vectors"]:
        if v["vector"]=="sticker_pack":
            raw=stickers.decode_id(v["id"])["sticker"]["packed"]
            assert hashlib.sha256(raw).hexdigest()==v["sha256"]
            assert stickers.pack(stickers.unpack(raw))==raw
