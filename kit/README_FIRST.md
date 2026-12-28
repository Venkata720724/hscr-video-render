# HSCR video kit: what you do

This kit makes the HSCR videos in Google Colab, mostly unattended. Claude Opus built the engine and wrote the Release 1 shot files. The free Claude only writes the remaining shot files: one short JSON per video, one video per chat.

## Common and plant-specific videos

| Kind | Videos | Filmed in | Folder |
|---|---|---|---|
| **Common** (reused by every plant package, now and later) | P1–P3, C1, PH1–PH8, F1–F8, X1–X4, X6 (25) | A neutral generic process unit (C-1, V-1, P-1A ...); no NMP words | `videos/common/` |
| **Plant-specific: NMP** | C2, E1–E4, F9, F10, X5 (8) | The NMP recovery plant (route C, all equipment of the pack) | `videos/nmp/` |

When you add a new plant package later, you make only its plant-specific videos. The common ones are reused as they are.

To keep the common videos neutral, I reworded two phase-opener narrations: PH1 now says "how much product, which process route", and PH7 says "the first process fluid".

**Release 1: 16 shot files, already written and checked:**
- Common: P1, P2, C1, PH1–PH8, F1, F3, F5, X1.
- NMP: C2.

**Release 2: 17 left.** The free Claude writes these from `docs/VIDEO_CARDS.md`.

## One-time setup (about 20 minutes)

1. In Google Drive, make a folder `MyDrive/HSCR_videos`.
2. Upload the folder `hscr_video_kit` (this folder) into it and rename it **`kit`** → `MyDrive/HSCR_videos/kit`.
3. Make `MyDrive/HSCR_videos/_assets` and upload into it, keeping the folder names, the contents of `D:\Rohith Bandari\Simulators\3D models`:
   - `Characters`, `Animatons`, `HDR`, `textures`, `plants`;
   - `_assets/Characters/` must contain the `.fbx`, `.glb` and `.zip` files as they are.
4. Put your logo as a transparent PNG at `_assets/logo/hscr_logo.png`. The end cards use it.
5. Optional: put real screenshots of the emulation (1600×900 PNG) at:
   - `_assets/screens/generic/emulation.png` and `pid.png` for common videos;
   - `_assets/screens/nmp/emulation.png` and `pid.png` for NMP videos.

   Until then, the laptop and monitor show drawn stand-ins.

## Making the videos

1. Open `kit/HSCR_video_production.ipynb` in Colab (double-click it in Drive → Open with Google Colaboratory).
2. Runtime → Change runtime type → **T4 GPU**. Runtime → **Run all**.
3. The notebook makes **previews** (half size, quick) of every video in `kit/videos/queue.txt`, in order. They appear in `MyDrive/HSCR_videos/output` with `_PREVIEW` in the name. Watch them.
4. When the previews are right, set `MODE` = `final` in cell 2 and **Run all** again. Each final MP4 comes with:
   - an `.srt` caption file;
   - for P1 and P2, a `_MUSIC_CREDIT.txt` line to paste into the YouTube or Instagram description.

**If Colab disconnects** (the free tier does), reconnect and Run all. It continues where it stopped. Finished narration, frames and videos are never redone.

**To make one video only,** type it in `ONLY` in cell 2 (for example `common/F5`).

## Getting the remaining shot files from the free Claude

For each Release 2 video:

1. Open a **new** free Claude chat.
2. Attach `AI_BRIEF.md`, `docs/TAGS.md` and `docs/VIDEO_CARDS.md`.
3. Type: *"Write the shot file for F2."*
4. It replies with one JSON block and a file name. Save it into Drive at `kit/videos/common/F2.json` (or `kit/videos/nmp/...`).
5. Add the line `common/F2` to `kit/videos/queue.txt`, then run the notebook.

One video per chat keeps each chat short, so the free plan's limits are not reached.

**If something fails,** open `MyDrive/HSCR_videos/work/STATE.md`. Paste it into a free Claude chat with `AI_BRIEF.md`. It answers with the corrected JSON, or the exact edit (file, current lines, replacement lines). Apply it and Run all again.

## About "auto-restart"

A claude.ai chat cannot restart itself when its messages run out, on any plan. So the kit is built so that no chat has to keep running:
- The long work (voice, rendering, assembly) runs in the notebook and resumes by itself after any stop.
- The free Claude's part is one short JSON per video, in a fresh chat each time.
- `STATE.md` in Drive always says what is done and what failed. Any new chat can pick up from it.

## Music

P1 and P2 use **"Inspired"** by Kevin MacLeod (incompetech.com). It is free to use under the Creative Commons Attribution 4.0 licence, with the credit line in the description. The notebook downloads it in Colab. If the download fails, it uses a soft music pad that it generates itself, which needs no credit.

Teaching videos have no music. They have only a low plant ambience under the voice.

## What it cannot show yet

The engine does not yet show:
- crane lifts, welding, a concrete pour, a laboratory;
- moving handwheels or needles;
- liquid, steam, smoke, cutaways inside equipment.

Shots on the cards that need these are filmed with the nearest available view plus the card's label. For example, the PH5 crane lift becomes the column base and the pipe rack.

Tell me which of these matter most, and I'll add them to the engine.

## What is in this folder

| File | What it is |
|---|---|
| `HSCR_video_production.ipynb` | The Colab notebook |
| `AI_BRIEF.md` | The brief for the free Claude |
| `docs/VIDEO_CARDS.md` | All 33 cards with scope and status |
| `docs/TAGS.md` | Every named point the shot files may use |
| `docs/PRODUCTION_PACK.md` | The full production pack (style, plant reference) |
| `videos/` | Shot files (`common/`, `nmp/`) and `queue.txt` |
| `hscr_lib.py` | Equipment, materials, characters and camera library |
| `sets.py` | Common indoor sets, site plot, shared plant builders |
| `plants/generic/world.py` | Generic unit, for common videos |
| `plants/nmp/world.py` | NMP plant, for NMP videos |
| `render_shot.py` | Renders one shot |
| `produce.py` | Makes one video end to end (voice, timing, render, overlay, music, MP4, STATE.md) |
| `validate.py` | Checks a shot file before rendering |
| `gen_tags.py` | Rebuilds the tag list after changing a plant |
| `make_docs.py` | Draws every document and DCS screen of the generic plant from `plant_data.py` |
| `make_screens.py` | Stand-in screens for plant packages that have no real pages yet (NMP) |
| `assets_kit/screens/` | Stand-in screen images (generic and nmp) |
| `tags.json` | Machine-readable tag list, used by `validate.py` |
