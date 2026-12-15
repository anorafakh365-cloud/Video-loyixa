#!/usr/bin/env python3
"""Shorts yig'uvchi: so'zma-so'z subtitr + diktor/musiqa/SFX miksi + yakuniy 1080x1920 mp4.

Bosqichlar:
  words  — diktor ovozidan har bir so'zning vaqtini olish (ElevenLabs Scribe yoki faster-whisper)
  ass    — words.json dan so'zma-so'z "pop" subtitr (.ass) yasash
  build  — video + diktor + musiqa (sidechain) + SFX + subtitr -> tayyor mp4 (-14 LUFS)
  all    — uchalasi ketma-ket

Misollar:
  python3 tools/shorts/shorts.py all --video kadrlar.mp4 --voice ovoz.mp3 --music musiqa.mp3 \
      --sfx sfx.txt --fix fix.txt --highlight "throne,son,alive" --out tayyor.mp4
  python3 tools/shorts/shorts.py words --voice ovoz.mp3 --words w.json   # keyin w.json ni qo'lda tuzatish mumkin
  python3 tools/shorts/shorts.py ass --words w.json --ass sub.ass --per-line 1
"""
import argparse, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = 1080, 1920


def run(cmd):
    print("+", " ".join(cmd) if len(" ".join(cmd)) < 300 else cmd[0] + " ...", file=sys.stderr)
    subprocess.run(cmd, check=True)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index", "-of", "csv=p=0", path], capture_output=True, text=True)
    return bool(out.stdout.strip())


# ---------------------------------------------------------------- 1. so'z vaqtlari
def words_elevenlabs(voice, lang):
    import requests
    data = {"model_id": "scribe_v1", "timestamps_granularity": "word", "tag_audio_events": "false"}
    if lang:
        data["language_code"] = lang
    with open(voice, "rb") as f:
        r = requests.post("https://api.elevenlabs.io/v1/speech-to-text",
                          headers={"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "proxy")},
                          data=data, files={"file": f}, timeout=600)
    r.raise_for_status()
    return [{"w": x["text"], "s": round(x["start"], 3), "e": round(x["end"], 3)}
            for x in r.json()["words"] if x.get("type") == "word"]


def words_whisper(voice, lang, model):
    from faster_whisper import WhisperModel  # pip install faster-whisper
    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(voice, language=lang or None, word_timestamps=True, vad_filter=True)
    return [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
            for s in segs for w in s.words if w.word.strip()]


def load_fixes(path):
    """fix.txt: har qatorda  noto'g'ri=to'g'ri  (masalan: Asdif=AZDIF)."""
    fixes = {}
    if path:
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                a, b = line.rstrip("\n").split("=", 1)
                fixes[a.strip().lower()] = b.strip()
    return fixes


def cmd_words(a):
    if a.engine == "whisper":
        words = words_whisper(a.voice, a.lang, a.whisper_model)
    else:
        words = words_elevenlabs(a.voice, a.lang)
    fixes = load_fixes(a.fix)
    for w in words:
        core = re.sub(r"^[\W_]+|[\W_]+$", "", w["w"])
        if core.lower() in fixes:
            w["w"] = w["w"].replace(core, fixes[core.lower()])
    json.dump(words, open(a.words, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"{len(words)} ta so'z -> {a.words}", file=sys.stderr)


# ---------------------------------------------------------------- 2. ASS subtitr
def ts(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass_color(hexrgb):  # "#FFD400" -> &H0000D4FF
    h = hexrgb.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def clean(word, upper):
    w = re.sub(r"[,.;:\"“”«»()…]+", "", word).strip()
    w = w.replace("\\", "")
    return w.upper() if upper else w


def cmd_ass(a):
    words = json.load(open(a.words, encoding="utf-8"))
    hl = {x.strip().lower() for x in (a.highlight or "").split(",") if x.strip()}
    col, hcol = ass_color(a.color), ass_color(a.hl_color)
    y = int(H * a.y)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: W,{a.font},{a.size},{col},{col},&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,{a.outline},{a.shadow},5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pop = r"\fscx72\fscy72\t(0,70,\fscx112\fscy112)\t(70,140,\fscx100\fscy100)"
    lines = []
    # so'zlarni guruhlash (per_line ta so'zdan, uzun pauzada yangi guruh)
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= a.per_line or w["s"] - cur[-1]["e"] > a.gap):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    flat = [w for g in groups for w in g]
    nxt = {id(w): (flat[i + 1]["s"] if i + 1 < len(flat) else w["e"] + 0.5) for i, w in enumerate(flat)}

    def end_of(w):  # keyingi so'zgacha ko'rinib tursin, lekin uzun pauzada yo'qolsin
        n = nxt[id(w)]
        e = n if n - w["e"] <= a.gap else w["e"] + 0.25
        return max(e, w["s"] + a.min_dur)

    for g in groups:
        texts = [clean(w["w"], a.upper) for w in g]
        for i, w in enumerate(g):
            if not texts[i]:
                continue
            s, e = w["s"] + a.offset, end_of(w) + a.offset
            parts = []
            for j, t in enumerate(texts):
                if not t:
                    continue
                isk = t.lower().strip("!?") in hl
                if j == i:
                    c = hcol if (isk or a.per_line > 1) else col
                    parts.append(f"{{\\c{c}}}{t}" if c != col else t)
                else:
                    parts.append(f"{{\\c{col}\\alpha&H30&}}{t}{{\\alpha&H00&}}")
            anim = pop if (a.per_line == 1 or i == 0) else ""
            lines.append(f"Dialogue: 0,{ts(s)},{ts(e)},W,,0,0,0,,{{\\pos({W // 2},{y}){anim}}}" + " ".join(parts))
    open(a.ass, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    print(f"{len(lines)} ta subtitr -> {a.ass}", file=sys.stderr)


# ---------------------------------------------------------------- 3. yig'ish
def read_sfx(path):
    """sfx.txt: har qatorda  vaqt(soniya)  fayl  [ovoz_balandligi]  masalan:  12.4 sfx/whoosh.wav 0.8"""
    out = []
    if path:
        base = os.path.dirname(os.path.abspath(path))
        for line in open(path, encoding="utf-8"):
            p = line.split("#")[0].split()
            if len(p) >= 2:
                f = p[1] if os.path.isabs(p[1]) else os.path.join(base, p[1])
                out.append((float(p[0]), f, float(p[2]) if len(p) > 2 else 1.0))
    return out


def cmd_build(a):
    dur = duration(a.video)
    ins = ["-i", a.video]
    fc, mixin = [], []
    n = 1
    if a.voice:
        ins += ["-i", a.voice]; vi = n; n += 1
        fc.append(f"[{vi}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(a.voice_delay*1000)}:all=1,"
                  "highpass=f=70,equalizer=f=3000:t=q:w=1:g=2,"
                  "acompressor=threshold=-22dB:ratio=3:attack=5:release=120,asplit=2[vo][key]")
        mixin.append("[vo]")
    if a.music:
        ins += ["-stream_loop", "-1", "-i", a.music]; mi = n; n += 1
        fc.append(f"[{mi}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{dur:.3f},"
                  f"afade=t=out:st={max(0, dur-2):.3f}:d=2,volume={a.music_vol}[mu0]")
        if a.voice:
            fc.append("[mu0][key]sidechaincompress=threshold=0.025:ratio=6:attack=30:release=400[mu]")
        else:
            fc.append("[mu0]anull[mu]")
        mixin.append("[mu]")
    elif a.voice:
        fc.append("[key]anullsink")
    if a.keep_video_audio and has_audio(a.video):
        fc.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume={a.keep_video_audio}[va]")
        mixin.append("[va]")
    for k, (t, f, vol) in enumerate(read_sfx(a.sfx)):
        ins += ["-i", f]
        fc.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},"
                  f"adelay={int(t*1000)}:all=1[s{k}]")
        mixin.append(f"[s{k}]"); n += 1
    if mixin:
        fc.append("".join(mixin) + f"amix=inputs={len(mixin)}:normalize=0:duration=longest,"
                  f"apad,atrim=0:{dur:.3f},loudnorm=I={a.lufs}:TP=-1.5:LRA=11,aresample=48000[aout]")

    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1")
    if a.ass:
        ass = os.path.abspath(a.ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vf += f",ass='{ass}':fontsdir='{FONTS}'"
    fc.append(vf + ",format=yuv420p[vout]")

    cmd = ["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fc),
           "-map", "[vout]"]
    if mixin:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf), "-profile:v", "high",
            "-r", str(a.fps), "-movflags", "+faststart", "-t", f"{dur:.3f}", a.out]
    run(cmd)
    print(f"tayyor -> {a.out}", file=sys.stderr)


def cmd_all(a):
    stem = os.path.splitext(a.out)[0]
    a.words = a.words or stem + "_words.json"
    a.ass = a.ass or stem + ".ass"
    if a.voice and not (a.reuse and os.path.exists(a.words)):
        cmd_words(a)
    if os.path.exists(a.words):
        a.offset += a.voice_delay  # diktor kechiksa, subtitr ham birga suriladi
        cmd_ass(a)
    else:
        a.ass = None
    cmd_build(a)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_words(s):
        s.add_argument("--voice", help="diktor ovozi (mp3/wav)")
        s.add_argument("--engine", choices=["elevenlabs", "whisper"], default="elevenlabs")
        s.add_argument("--lang", default="", help="til kodi: uz, en, ru (bo'sh = avtomatik)")
        s.add_argument("--whisper-model", default="large-v3")
        s.add_argument("--fix", help="tuzatishlar fayli: noto'g'ri=to'g'ri")

    def add_ass(s):
        s.add_argument("--per-line", type=int, default=1, help="ekranda bir vaqtda nechta so'z (1 = so'zma-so'z)")
        s.add_argument("--font", default="Montserrat Black")
        s.add_argument("--size", type=int, default=104)
        s.add_argument("--outline", type=float, default=7)
        s.add_argument("--shadow", type=float, default=5)
        s.add_argument("--color", default="#FFFFFF")
        s.add_argument("--hl-color", default="#FFD400", help="kalit so'z / faol so'z rangi")
        s.add_argument("--highlight", help="vergul bilan kalit so'zlar: throne,son")
        s.add_argument("--y", type=float, default=0.66, help="subtitr balandligi (0=tepa, 1=past)")
        s.add_argument("--upper", action="store_true", help="KATTA HARFLAR")
        s.add_argument("--gap", type=float, default=0.45, help="shundan uzun pauzada subtitr yo'qoladi (s)")
        s.add_argument("--min-dur", type=float, default=0.14)
        s.add_argument("--offset", type=float, default=0.0, help="subtitrni surish (s); diktor kechiksa ham shu")

    def add_build(s):
        s.add_argument("--video", required=True)
        s.add_argument("--music")
        s.add_argument("--music-vol", type=float, default=0.35)
        s.add_argument("--sfx", help="sfx.txt: vaqt fayl [ovoz]")
        s.add_argument("--keep-video-audio", type=float, default=0, help="videoning o'z ovozi (0..1)")
        s.add_argument("--voice-delay", type=float, default=0.0, help="diktorni necha soniya kechiktirish")
        s.add_argument("--lufs", type=float, default=-14)
        s.add_argument("--crf", type=int, default=18)
        s.add_argument("--preset", default="slow")
        s.add_argument("--fps", type=int, default=30)
        s.add_argument("--out", required=True)

    s = sub.add_parser("words"); add_words(s); s.add_argument("--words", required=True); s.set_defaults(f=cmd_words)
    s = sub.add_parser("ass"); add_ass(s); s.add_argument("--words", required=True)
    s.add_argument("--ass", required=True); s.set_defaults(f=cmd_ass)
    s = sub.add_parser("build"); add_build(s); s.add_argument("--voice"); s.add_argument("--ass")
    s.set_defaults(f=cmd_build)
    s = sub.add_parser("all"); add_words(s); add_ass(s); add_build(s)
    s.add_argument("--words"); s.add_argument("--ass")
    s.add_argument("--reuse", action="store_true", help="words.json bor bo'lsa qayta transkripsiya qilmaslik")
    s.set_defaults(f=cmd_all)

    a = p.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg topilmadi")
    a.f(a)


if __name__ == "__main__":
    main()
