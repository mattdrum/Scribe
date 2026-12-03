import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scribe import format as F
from scribe import records as R


def test_registered_url_keys_are_shorter_and_preserve_repeated_urls():
    urls = [prefix+"Example?from=user#part" for prefix in R.URL_SERVICES.values()]
    urls += ["https://www.qrz.com/db/W7MAY", "http://example.org/a%2Fb"]
    for table in [R.META, R.VCARD, R.SCHED]:
        pairs = [R.url_field(table, url) for url in urls]
        assert R.record_urls(table, pairs) == urls
        assert pairs[-2] == (107, "W7MAY")
        assert pairs[-1][0] == table[0]["URL"]
    def size(pair):
        wire = F.W()
        F.encode_ops([("META", [pair])], wire)
        return len(wire.b)
    for url in urls[:-1]:
        assert size(R.url_field(R.META, url)) < size((R.META[0]["URL"], url))
    vcard = R.vcard_text(R.kv(R.VCARD, FN="Alex") + [R.url_field(R.VCARD, url) for url in urls])
    for url in urls:
        assert "URL:"+url+"\r\n" in vcard.replace("\r\n ", "")

def test_extended_link_ids_do_not_claim_private_keys():
    wiki = "https://wiki.radioreference.com/index.php/Trunking_Basics#Types"
    system = "https://www.radioreference.com/db/sid/1"
    for table in [R.META, R.VCARD, R.SCHED]:
        assert R.url_field(table, wiki) == (191, "0:Trunking_Basics#Types")
        assert R.url_field(table, system) == (191, "1:1")
        assert R.record_urls(table, [(191,"00:bad"), (191,"1"), (191,"9000:new"),
                                     (193,"private"), (191,"1:1")]) == [system]
