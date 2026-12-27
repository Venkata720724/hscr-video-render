# Brief for the AI that writes HSCR video shot files

Paste this file into a new chat, with `docs/TAGS.md` and the one video card you are working on, from `docs/VIDEO_CARDS.md`.

## 1. Your job (keep it small)

The rendering engine is finished and runs by itself in Google Colab. Your job, for **one video per chat**, is to write that video's **shot file**: a short JSON file that says, shot by shot:
- which set to film in;
- where the camera is and how it moves;
- who stands where;
- which labels appear.

You do not write Python. You do not render anything. The notebook then makes the video: voice, rendering, labels, captions, music and the final MP4.

**Your reply contains:**
1. One ```json block holding the complete file.
2. The file name to save it as (`videos/common/<ID>.json` or `videos/nmp/<ID>.json`).
3. One line listing any shot you had to substitute (section 7).

Nothing else. Keep replies short: the user is on the free plan.

## 2. Common and plant-specific videos (the most important rule)

There are two kinds of video:

| | common | plant-specific |
|---|---|---|
| What | Promotion, course, phase openers, generic field actions and consequences | Videos about one plant's own process (now: the NMP recovery plant) |
| Reused | By every plant package, now and in future | Only by that plant |
| JSON | `"scope": "common", "plant": "generic"` | `"scope": "plant", "plant": "nmp"` |
| Folder | `videos/common/` | `videos/nmp/` |
| Plant set | The neutral **generic** unit (C-1, V-1, P-1A, TK-1 ...) | The NMP plant (C-101, C-102, E-101 ... K-101, TK-101 ...) |
| Words | Never "NMP" or an NMP tag in narration or labels | NMP tags and words allowed |

`docs/VIDEO_CARDS.md` gives every card's scope. When a common card names NMP equipment (for example "pump bay of P-104"), use the generic equivalent from the table in that file (P-1A).

If the card's narration names NMP equipment in a common video, rewrite only those words to be neutral, and say so in your one-line note. The checker rejects common videos that name NMP equipment.

## 3. The shot file

```json
{
 "id": "F5", "scope": "common", "plant": "generic",
 "title": "Line-up and start of a centrifugal pump", "slug": "pump-start", "version": 1,
 "fps": 24, "format": "16:9", "voice": "am_michael",
 "music": null, "max_mb": 15,
 "narration": "Full narration text from the card.",
 "shots": [
  {"secs": 4.5, "set": "plant",
   "title": "Line-up and start of a centrifugal pump", "sub": "",
   "camera": {"target": "P-1A", "from": [-60, 10, 2.2], "to": [-75, 8, 2.0], "lens": 28},
   "people": [{"char": "construction-worker-rigged.fbx", "at": "P-1A+-4,-4,0", "anim": "Walking.fbx", "walk_to": "P-1A+-1.2,-0.3,0"}],
   "labels": [{"text": "Suction open", "at": "P-1A.suction+0,0,1.25", "t0": 0.5, "t1": 4.2}]}
 ]
}
```

**Top-level fields**

| Field | Meaning |
|---|---|
| `id` | The card ID (P1, F5, E2 ...) |
| `scope`, `plant` | See section 2 |
| `title` | The card title |
| `slug` | 1–3 lowercase words joined by hyphens; used in the file name |
| `version` | Starts at 1 |
| `format` | `"16:9"` normally; `"9:16"` for Reels and Shorts (P2, P3). Captions are burned in automatically for 9:16 |
| `music` | `null` for teaching videos; `"calm_corporate"` or `"hopeful"` for promotion (P1–P3) |
| `max_mb` | 15 for clips used inside the emulation; `null` for promotion |
| `narration` | Copy the card's narration exactly (common-scope neutral rewording only) |
| `voice` | Keep `am_michael` |

Optional top-level field: `"speed": 0.95` (voice speed).

**Shot fields**

| Field | Meaning |
|---|---|
| `secs` | Shot length, 1.5–15 s. The total must roughly match the narration: about words ÷ 140 × 60 + 1.5 seconds. The notebook stretches every shot evenly to the real voice length, so close is enough |
| `set` | One of: `plant`, `site_plot`, `control_room`, `office`, `meeting_room`, `test_bench`, `card` (section 4) |
| `time` | `plant` and `site_plot` only: `"day"` (default), `"dawn"`, `"dusk"` |
| `title`, `sub` | A title shown over the shot. Use it on the first shot for the video title, or the phase name on phase openers |
| `camera` | Section 5 |
| `people` | Section 6. Optional |
| `labels` | Up to 3 per shot, each `{"text", "at", "t0", "t1"}`. 4 words or fewer, on screen for at least 2 s, `at` = a tag. Use the card's labels |
| `behind`, for `card` | The set shown darkened behind an end card (usually `plant`); the card's `title` and `sub` are drawn with the logo |

## 4. Sets and tags

| Set | What is in it |
|---|---|
| `plant` | The outdoor plant. For common videos, the generic unit: column C-1 with condenser E-1 and reflux drum V-1 on a 2-deck structure, reflux pumps P-1A/B, reboiler E-2, bottoms pumps P-2A/B, vacuum package VP-1, cooler E-3, tanks TK-1/2/3 in a bund, transfer pumps P-3A/B and P-4A/B, pipe rack, process building, control-room building. For NMP videos, the full NMP plant of the production pack |
| `site_plot` | Empty levelled gravel plot with survey pegs and string lines, a site cabin and a fence |
| `control_room` | Three operator consoles with DCS screens and a large wall screen |
| `office` | Desk, laptop showing the emulation, a monitor showing a P&ID, shelf with binders |
| `meeting_room` | Table with chairs; wall screen showing a HAZOP worksheet |
| `test_bench` | Vendor workshop: pump on a test bed, test tank, control valve, gauge, test panel with screen |

Both plants (generic and NMP) also have a **ground-level hydrotest area**: a pipe spool on stands, tagged blind flanges, a test pump and gauge, a red-white barricade and a "Hydrotest in progress" sign.
| `card` | End card: logo, title and sub over a darkened set |

A **tag** is a named point. `docs/TAGS.md` lists every tag of every set; use only tags of the shot's set (and plant). You may offset a tag in metres: `"P-1A+0,-2,0.5"` (x east, y north, z up). Useful tags:
- `<pump>.suction`, `<pump>.discharge`, `<pump>.PI` (discharge gauge);
- `<column>.top`, `<column>.base`;
- `<tank>.roof`;
- `rack.test_section`;
- `bund`, `site`.

## 5. Camera

**Indoor sets and the site plot: always use a preset.** Write `"camera": {"preset": NAME}`. Each preset is a checked camera angle with a slow push-in. If people are in the shot, they stand **only** on that preset's spots, with the yaw given:

| Preset | Set | Shows | People spots (yaw) |
|---|---|---|---|
| `ccr.wide` | `control_room` | whole control room, two people at consoles | `ccr.spot1` (yaw 160), `ccr.spot2` (yaw 200) |
| `ccr.operator` | `control_room` | one operator at a console, 3/4 view | `ccr.spot1` (yaw 150) |
| `ccr.screens` | `control_room` | close on the three DCS screens | none |
| `ccr.wallscreen` | `control_room` | the plant overview wall screen | `ccr.spot3` (yaw 200) |
| `office.desk` | `office` | engineer at the desk with laptop and monitor | `office.spot1` (yaw 120) |
| `office.screen` | `office` | close on the P&ID monitor | none |
| `office.laptop` | `office` | close on the laptop (the emulation) | none |
| `meeting.wide` | `meeting_room` | meeting table, two people, HAZOP screen behind | `meeting.spot1` (yaw 100), `meeting.spot2` (yaw 250) |
| `meeting.screen` | `meeting_room` | the HAZOP worksheet on the wall screen | none |
| `bench.wide` | `test_bench` | vendor workshop, pump on test bed, inspector | `test_bench.spot1` (yaw 130) |
| `bench.pump` | `test_bench` | the pump on the test bed, close | `test_bench.spot2` (yaw 210) |
| `bench.panel` | `test_bench` | test panel screen with the inspector | `test_bench.spot3` (yaw 143) |
| `plot.wide` | `site_plot` | the empty plot with survey pegs and the surveyors | `plot.spot1` (yaw 300) |

Example: `{"secs": 6, "set": "control_room", "camera": {"preset": "ccr.operator"}, "people": [{"char": "female-mechanic-rigged.fbx", "at": "ccr.spot1", "yaw": 150, "anim": "Pointing.fbx"}]}`

For an end card in front of an indoor set, use `"behind": "office"` (or another set) and that set's wide preset as the camera.

**Plant (outdoor) shots: free camera.**

`"camera": {"target": TAG, "from": [azimuth°, distance m, height m], "to": [...], "lens": mm, "target_end": TAG, "lens_end": mm}`

How the angles work:
- The camera sits at the given distance from the target, in the azimuth direction: 0 = east, 90 = north, 180 = west, −90 = south.
- It moves smoothly from `from` to `to` over the shot. Leave out `to` for a still camera.
- `target_end` pans to a second tag during the shot.
- Most equipment is best seen from the south side (azimuth −30 to −150). Buildings are to the north.

Distances that look right:

| Shot | Distance | Lens |
|---|---|---|
| Whole plant | 40–80 m, height 10–35 m | 24–28 |
| One column or tank | 12–30 m | 28 |
| Pump with its piping | 4–10 m, height 1.5–2.5 m | 28–32 |
| Valve, nozzle, blind detail | 2.5–4 m | 32–40 |
| Gauge close-up (target `<pump>.PI` or `test_spool.gauge`) | 0.8–1.2 m | 45–50 |

Rules the checker enforces:
- **Deck-mounted equipment** (reflux drums V-*, condensers on structures) sits 5–12 m up. Film it from at least the deck height minus 1 m, as if from the stair or the next deck. From lower down, the deck underside blocks the view.
- Do not film the pipe rack from underneath. For hydrotest, construction and pre-commissioning shots, use the ground-level test area: tags `test_spool`, `test_spool.blind`, `test_spool.gauge`, `test_spool.pump`, `test_spool.sign`.

What the engine adjusts automatically (and reports in the log):
- If equipment or a person blocks the view, it turns the camera round the target until the view is clear.
- If a person would be outside the frame, it re-aims between the person and the subject, or moves back.

Still, choose the angle well: place people 1–2 m beside the subject, on the camera's side but not between the camera and the subject.

## 6. People

| Character file | Rigged (can move) | Wears | Use |
|---|---|---|---|
| `construction-worker-rigged.fbx` | yes | Hard hat, hi-vis vest | **The only moving person allowed outdoors** in the plant (PPE rule) |
| `female-mechanic-rigged.fbx` | yes | Coveralls, no hard hat | Indoors and workshop only |
| `mechanic-rigged.fbx` | yes | Apron, no hard hat | Indoors and workshop only |
| `nuclear_report_engineer.zip` | no (stands still) | White hard hat, hi-vis | Outdoors: engineer or inspector |
| `field_technician_with_tablet.zip` | no | Hi-vis | Outdoors or indoors, holding a tablet |
| `orange_high-visibility_safety_gear.glb` | no | Orange hi-vis | Outdoors |
| `construction_worker_in_high_visibility.glb` | no | Hi-vis, hard hat | Outdoors |
| `009-male-worker-welder-00.zip` | no | Welding mask | Workshop |
| `firefighter_in_turnout_gear.glb` | no | Turnout gear | Emergency scenes |
| `on-site_architect.glb`, `young_scientist_in_a_white_lab_coat.glb`, `blue_overalls_technician.zip` | no | Office clothes, lab coat, overalls | Indoors |
| `surveyors-team.zip` | no | A group of surveyors | `site_plot` only |

**Person fields:** `{"char": file, "at": TAG, "yaw": degrees, "anim": animation, "walk_to": TAG}`. People always stand on the floor.

**Yaw is the direction the person faces:** 0 = south (towards most cameras, so you see the face), 90 = east, 180 = north (you see the back), 270 = west. In preset shots, use the preset's yaw.

**Animations** (rigged characters only; leave `anim` out for static ones):
- `Walking.fbx` (with `walk_to`, outdoors only)
- `Standing Idle.fbx`, `Pointing.fbx`, `Talking.fbx`, `Thinking.fbx`, `Head Nod Yes.fbx`, `Talking On A Cell Phone.fbx`
- `Picking Up.fbx`, `Kneeling Idle.fbx`, `Climbing Ladder.fbx`, `Shaking Hands 2.fbx`

Nobody can sit: there are no seated animations (Typing, Sitting, Writing are not allowed).

**Placement rules**
- **Outdoors:** place people 1–2 m beside the equipment, not between the camera and the target, and at least 2.2 m from the camera.
- **Indoors:** only on the preset's spots.
- At most 2 people per shot.

## 7. What the engine cannot show yet: substitute, never invent

Not available:
- cranes and lifting;
- welding sparks, concrete pours, cable pulling, punch-list boards, a laboratory;
- moving valve handwheels or gauge needles;
- liquid, steam, smoke or vapour, cutaways inside equipment;
- QR codes;
- a phone screen held by hand.

For such a shot, use the nearest available view (for example the column base and the pipe rack for "construction") with the card's label, and list the substitution in your one-line note. Never add set names, tags, characters or animations that are not in this brief or in TAGS.md: the checker rejects them.

## 8. When something fails

The notebook writes `STATE.md` in Google Drive (`HSCR_videos/work/STATE.md`). If the user pastes it:
- **"JSON problems" error:** fix the JSON and reply with the full corrected file.
- **Python error (a Traceback in `hscr_lib.py`, `render_shot.py`, `produce.py` or a plant `world.py`):** reply with the exact edit:
  - the file name;
  - the exact lines that are there now;
  - the exact lines to replace them with.

  Change as little as possible. The user applies the edit and runs the cell again. Finished frames are kept, so it resumes.

## 9. Adding a new plant package later (only when the user asks)

A new plant needs:
- `plants/<name>/world.py` with `build(Mt, time)`, built from the library functions: `H.column`, `H.drum`, `H.exchanger`, `H.tank`, `H.pump`, `H.pipe`, `H.gate_valve`, `H.control_valve`, `H.duct`, `H.fan`, `H.structure`, `H.pipe_rack`, `H.building`, and the helpers `sets.column_system`, `sets.tank_farm`, `sets.transfer_pumps`. Register tags with `tag(name, (x, y, z))`. Copy the style of `plants/nmp/world.py`.
- Screens in `make_screens.py` (add a tag set) and in the screens folder.
- Then run the notebook's "rebuild tags" cell.

Common videos never change when a plant is added.
