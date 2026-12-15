# Shorts yig'uvchi (`shorts.py`)

Tayyor kadrlarga (Blender/Roblox render, 9:16) bitta buyruq bilan qo'shadi:
**so'zma-so'z "pop" subtitr**, **diktor + musiqa (sidechain) + SFX miksi**, **-14 LUFS**, 1080×1920 mp4.

Kerak: `python3`, `ffmpeg` (libass bilan), `pip install requests`.
So'z vaqtlari ElevenLabs Scribe orqali olinadi (`ELEVENLABS_API_KEY`).
Offlayn variant: `pip install faster-whisper` va `--engine whisper`.

## Bitta buyruq
```bash
python3 tools/shorts/shorts.py all \
  --video render.mp4 --voice diktor.mp3 --music musiqa.mp3 \
  --sfx tools/shorts/sfx.example.txt --fix tools/shorts/fix.example.txt \
  --highlight "throne,son,alive" --lang en --out tayyor.mp4
```
Natijada `tayyor.mp4`, `tayyor_words.json` (so'z vaqtlari) va `tayyor.ass` (subtitr) chiqadi.

## Qo'lda tuzatish tsikli
1. `tayyor_words.json` da noto'g'ri yozilgan so'zni tuzating (yoki `fix.txt` ga `xato=to'g'ri` yozing).
2. Qayta yig'ing, transkripsiya qayta qilinmaydi:
   `python3 tools/shorts/shorts.py all ... --reuse`

## Foydali sozlamalar
| Parametr | Standart | Nima qiladi |
|---|---|---|
| `--per-line` | 1 | 1 = so'zma-so'z; 3 = uch so'z, faol so'z sariq |
| `--highlight` | — | shu so'zlar sariq (`--hl-color`) |
| `--upper` | yo'q | KATTA HARFLAR |
| `--y` | 0.66 | subtitr balandligi (0 tepa, 1 past) |
| `--size` | 104 | shrift o'lchami (Montserrat Black, `assets/fonts`) |
| `--offset` | 0 | subtitrni surish (s) |
| `--voice-delay` | 0 | diktorni kechiktirish (subtitr ham birga suriladi) |
| `--music-vol` | 0.35 | musiqa balandligi (diktor gapirganda yana pasayadi) |
| `--keep-video-audio` | 0 | render ichidagi ovoz (masalan 0.5) |
| `--lufs` | -14 | Shorts/TikTok/Reels uchun -14 |

## Fayl formatlari
- `sfx.txt`: `vaqt fayl [ovoz]`, masalan `12.4 sfx/whoosh.wav 0.8`. Yo'l sfx.txt ga nisbatan olinadi.
- `fix.txt`: `noto'g'ri=to'g'ri`, masalan `Asdif=AZDIF`.
