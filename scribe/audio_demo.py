"""Christmas-tree + Jingle Bells demo: WAV, MP4, .mid and audio-size comparison.
Updates results.json['audio']."""
import json
import subprocess
import shutil
from pathlib import Path

import numpy as np
import zstandard as zstd
from PIL import Image

import samples_gen as S
from scribe import format as F
from scribe.format import encode, decode, frame_chunk, Chunk
from scribe.audio import render_audio, write_wav, SR
from scribe.midi import export_mid, import_mid
from scribe.render import render_png, surface_to_pil

OUT = Path(__file__).parent
SAMP = OUT / "samples"


def zs(b):
    return zstd.ZstdCompressor(level=19, write_checksum=False, write_content_size=False).compress(b)


def main():
    b = S.xmas()
    doc = b.build()
    raw = encode(doc)
    doc = decode(raw)
    (SAMP / "xmas.sbrd").write_bytes(F.as_file(raw))
    u = [c for c in doc if c.type == "u"][0]
    u_bytes = len(frame_chunk(u))
    y = render_audio(doc)
    dur = len(y) / SR
    write_wav(SAMP / "xmas.wav", y)
    # MIDI export / import
    mid = export_mid(u.ops)
    (SAMP / "xmas_notes.mid").write_bytes(mid)
    back = import_mid(mid)
    note_ops = [o for o in u.ops if o[0] == "NOTES"]
    assert [o for o in back if o[0] == "NOTES"] == note_ops, "MIDI round trip mismatch"
    u_from_mid = len(frame_chunk(Chunk("u", ops=back)))
    # frames
    fps = 20
    frames_dir = OUT / "samples" / "xmas_frames_tmp"
    frames_dir.mkdir(exist_ok=True)
    nfr = int(dur * fps)
    strip = Image.new("RGB", (320 * 6, 256))
    proc = None
    have_ff = shutil.which("ffmpeg") is not None
    if have_ff:
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", "640x512", "-r", str(fps), "-i", "-", "-i", str(SAMP / "xmas.wav"),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", "-c:a", "aac", "-b:a", "96k",
             "-shortest", str(SAMP / "xmas.mp4")], stdin=subprocess.PIPE)
    picks = {int(t * fps): i for i, t in enumerate((0.0, 1.0, 4.0, 8.0, 13.6, 16.0))}
    for k in range(nfr):
        im = surface_to_pil(render_png(doc, size=(640, 512), t=k / fps))
        if proc:
            proc.stdin.write(im.tobytes())
        if k in picks:
            strip.paste(im.resize((320, 256)), (320 * picks[k], 0))
    if proc:
        proc.stdin.close(); proc.wait()
    strip.save(SAMP / "xmas_frames.png")
    shutil.rmtree(frames_dir, ignore_errors=True)
    surface_to_pil(render_png(doc, size=(640, 512), t=13.6)).save(SAMP / "xmas.png")

    # ------------------------------------------------------------ codecs
    res = {"duration_s": round(dur, 2), "scribe_U_chunk": u_bytes, "scribe_U_zstd": len(zs(frame_chunk(u))),
           "scribe_whole_demo": len(raw), "scribe_whole_demo_zstd": len(zs(raw)),
           "scribe_U_from_mid_import": u_from_mid,
           "mid_notes_only": len(mid), "mid_zstd": len(zs(mid)),
           "wav_pcm16_22k": (SAMP / "xmas.wav").stat().st_size,
           "mp4_video": (SAMP / "xmas.mp4").stat().st_size if have_ff else None}
    tmp = Path("/tmp/scribe_audio"); tmp.mkdir(exist_ok=True)
    for kb in (6, 12, 24):
        o = tmp / f"o{kb}.opus"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(SAMP / "xmas.wav"), "-ac", "1",
                        "-c:a", "libopus", "-b:a", f"{kb}k", "-application", "audio", str(o)], check=True)
        res[f"opus_{kb}k_ogg"] = o.stat().st_size
        res[f"opus_{kb}k_payload_est"] = round(kb * 1000 * dur / 8)
    raw8 = tmp / "a8k.raw"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(SAMP / "xmas.wav"), "-ar", "8000",
                    "-ac", "1", "-f", "s16le", str(raw8)], check=True)
    if shutil.which("c2enc"):
        for mode in ("700C", "1200", "3200"):
            o = tmp / f"c2_{mode}.c2"
            subprocess.run(["c2enc", mode, str(raw8), str(o)], check=True, capture_output=True)
            res[f"codec2_{mode}"] = o.stat().st_size
        # keep a decoded Codec2 700C sample so the quality can be heard
        subprocess.run(["c2dec", "700C", str(tmp / "c2_700C.c2"), str(tmp / "c2dec.raw")], check=True,
                       capture_output=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "8000", "-ac", "1",
                        "-i", str(tmp / "c2dec.raw"), str(SAMP / "xmas_codec2_700C_decoded.wav")], check=True)
    shutil.copy(tmp / "o6.opus", SAMP / "xmas_opus_6k.opus")
    R = json.load(open(OUT / "results.json"))
    R["audio"] = res
    json.dump(R, open(OUT / "results.json", "w"), indent=1)
    print(res)


if __name__ == "__main__":
    main()
