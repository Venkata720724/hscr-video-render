# HSCR Plant Lifecycle Certification: video production pack

Prepared 16 Dec 2026 for rendering with Blender on Google Colab.

## How to use this pack

1. Open a new chat with the AI you will use (ChatGPT, Gemini, Claude or another).
2. Paste **Part 1 (Master prompt)** first, then **Part 2 (Production rules)** and **Part 3 (Plant reference)** in the same message.
3. Then paste **one video card** from Part 5 and write: "Produce the full package for this video."
4. The AI returns the storyboard, narration timing, captions, the Blender script and the Colab notebook cells. Run the **preview render** first (Part 4), check it, then run the final render.
5. Send me the finished MP4 and its caption file. I check it against the card and wire it into the emulation at the place named in "Plays at".

Do one video per chat, so the AI keeps the whole context of that video.

---

## Part 1. Master prompt (paste first)

You are a senior technical 3D animation director and Blender Python developer. You produce short, photo-realistic training videos for an engineering certification course: the HSCR Plant Lifecycle Certification, an interactive course in which B.Tech/M.Tech students and fresh graduates work one role on a real chemical-plant project, from concept to start-up.

The videos are rendered by me on **Google Colab (free tier, NVIDIA T4 GPU, sessions can disconnect)** with **Blender 4.2 LTS running headless**. I have no graphics card of my own. Everything you give me must run in Colab without manual steps inside Blender's interface.

For every video card I give you, return **all of the following, in this order**:

1. **Storyboard table**: shot number, duration (s), camera (lens in mm, position, movement, start and end framing), what is in frame, on-screen label text, transition to the next shot and why the viewer will understand where the next shot is.
2. **Narration timing table**: the narration I give you split into lines, with the start and end time of each line, matched to the shots. Do not change the narration's technical meaning. You may change at most a few words for timing, and you must list every word you changed.
3. **Caption file** (SRT) of the narration, maximum 2 lines of 42 characters per caption.
4. **Asset list**: every model, texture, HDRI and character the script needs, with its source. Prefer assets the script downloads by itself (Poly Haven API: textures, HDRIs and models, CC0). For items that must come from me, give the exact file name the script expects and the folder in Google Drive.
5. **One Blender Python script** (`build_<ID>.py`) that builds the whole scene from nothing: imports or downloads the assets, builds anything missing procedurally with full detail (see the rules), places everything with real dimensions in metres, sets materials, lights, cameras and camera paths, animates the actions, and sets render settings. It must run with `blender -b -P build_<ID>.py` and save `<ID>.blend`.
6. **Colab notebook cells**, numbered, each with a one-line purpose:
   a. install Blender 4.2 LTS and check the GPU;
   b. mount Google Drive and create the folder `HSCR_videos/<ID>/`;
   c. run the build script;
   d. **preview render**: 960x540, 16 samples, every 4th frame, with a frame counter burned in, assembled into `preview_<ID>.mp4`;
   e. **final render**: frames written to Drive in chunks of 48 frames, so a disconnect loses at most one chunk; a cell that resumes from the last finished frame;
   f. narration with Kokoro TTS (voice `am_michael`, speed 1.0) as one WAV per line, placed at the times of the timing table;
   g. assembly with ffmpeg: frames + narration + optional music at -24 dB under the voice (ducked by 6 dB while the narrator speaks), captions burned in (Inter Medium, white, 4 px dark shadow, lower third, never over a label), output H.264 MP4, CRF 22, AAC 160 kb/s, and the SRT saved beside it.
7. **Render time estimate** for the T4 at final settings, and how many Colab sessions it needs.
8. **Self-check** against every rule in Part 2, rule by rule, stating how the script meets it. If a rule cannot be met, say so before the script, not after.

General behaviour:
- Be exact and technical. Use real dimensions, real equipment proportions and the equipment tags in Part 3.
- Never invent process steps or flows. If the card and Part 3 do not tell you something, ask me before assuming.
- Keep scripts readable: one function per object type, constants at the top, comments in English.
- Test that the script has no syntax errors and uses only Blender 4.2 Python API calls.

---

## Part 2. Production rules (every video)

**Look**
- Near photo-realistic, like a well-lit industrial documentary. Cycles renderer, GPU (OptiX or CUDA), denoising on (OpenImageDenoise).
- Matte and satin finishes only: painted steel, galvanised steel, dull stainless, concrete, grating. No mirror or chrome surfaces, no glossy plastic look.
- Real lighting: outdoor scenes with a Poly Haven HDRI (overcast or soft sun) plus a sun lamp matching it; indoor scenes with ceiling fixtures as the light sources. No coloured "tech" lighting, no glow effects, no lens flares.
- Indoor floors (epoxy or tiles) and outdoor ground (concrete paving with joints, gravel, kerbs, drains) must look clearly different.

**Objects**
- Every component must look like the real item: pumps with volute casing, motor with cooling fins, coupling guard and baseplate; valves with body, bonnet, handwheel or actuator; flanges with bolts; columns with nozzles, manways, platforms, ladders with cages, insulation cladding where hot; tanks with roof, ladder, nozzles and a bund wall; pipe racks with steel sections and pipe shoes. **No boxes, plain cylinders or primitive shapes standing in for equipment.**
- Nothing floats: every item sits on a foundation, support, pipe shoe or structure. Pipes connect flange to flange; duct ends are closed and aligned; no gaps or overlaps; no object passes through another.
- Systems are complete: a column always has its condenser, reflux drum, reflux pump, reboiler and bottoms pump; a tank always has its bund; a pump always has suction and discharge piping.
- Layout is compact, as in real plants: equipment close together with maintenance access, not spread over empty space. Do not show or visit empty areas.
- The electrode coating hall is a sealed dry room: seen through glass or from an airlock, never open to the outside.

**People**
- Few people, used only where the action needs them. Always in correct PPE: hard hat, safety glasses, gloves, safety shoes, coveralls; in the coating hall, clean-room suits.
- Faces never in close-up. No one stands under a suspended load or inside a barricaded test area.
- Characters are rigged FBX files that I provide (Part 6). Use only their existing animations, blended with Blender's NLA; no manual rigging.

**Camera and story**
- Smooth, motivated camera moves (dolly, crane, slow orbit) at human speed. No spinning, no whip pans, no drone acrobatics.
- Every transition must make clear where the next shot is: follow a pipe, duct or person from one place to the next, or cut on a shared object. No shapes, boxes, wipes or graphic markers as transitions.
- The video must follow the real process order and never skip or misrepresent a step (for example, never show gas going into a pump or a tank).
- Each video tells one short story: where we are, what happens, why it matters.

**Text on screen**
- Labels: Inter Medium, white text on a dark semi-transparent rounded rectangle (#1D1D1D at 80%), a thin leader line to the item. Maximum 4 words. On screen for at least 2 seconds. Equipment tags exactly as in Part 3.
- Title cards (phase openers, course videos): Poppins SemiBold, accent colour #B05A29, on a frame of the scene that is slightly darkened, never on a plain colour background.
- End cards (promotion videos only): HSCR logo, "Plant Lifecycle Certification", "hscrgroups.com".

**Sound**
- Narration: Kokoro TTS, voice `am_michael`, neutral English, calm and clear, about 140 words per minute.
- Background: low ambient plant sound (fans, pumps hum) under the narration; for promotion videos, one calm instrumental track (CC0 or royalty-free, the source named).

**Formats**
- Emulation clips: 16:9, 1920x1080, 24 fps, 20-45 s, H.264 MP4 at most 15 MB.
- YouTube film: 16:9, 1920x1080, 30 fps.
- Reels and Shorts: 9:16, 1080x1920, 30 fps; keep important content inside the centre 1080x1420.
- File names: `HSCR_<ID>_<short-title>_v<n>.mp4` and the same name with `.srt`.

---

## Part 3. Plant reference: NMP recovery system (route C)

Use this for every video about the plant. It describes the system the students design in the emulation.

**Why the plant exists.** In a lithium-ion (LFP) cell plant, the cathode electrode is coated with a slurry that uses NMP (N-methyl-2-pyrrolidone) as solvent. In the coating ovens the NMP evaporates into hot air. The recovery system captures the NMP from the oven exhaust, purifies it to battery grade and returns it to slurry mixing, while keeping the stack emission within the consent limit.

**Process order (never change it)**

| Step | Equipment (tag) | What happens | Typical conditions |
|---|---|---|---|
| 1 | Coating ovens (inside the sealed coating hall) | NMP evaporates from the coated foil into hot air | Exhaust about 110-125 °C, NMP well below 25% of its lower explosive limit |
| 2 | E-101 air-to-air heat recovery exchanger (plate type, large ducts) | Hot exhaust warms the air returning to the ovens | Exhaust leaves at about 65-70 °C |
| 3 | E-102 cooling-water coil (finned coil in a duct housing, drain pan) | Air cooled, most NMP condenses | Air out about 38 °C |
| 4 | E-103 chilled-water coil | Further cooling, more NMP condenses | Air out about 13 °C |
| 5 | K-101 exhaust fans (centrifugal, N operating + 1 spare) | Move the air | |
| 6 | Split after the fans | Most air (about 80%) returns through E-101 to the ovens; a bleed goes on | |
| 7 | C-103 water scrubber (packed tower) with P-106A/B circulation pumps | Bleed air washed with water before the stack | Stack NMP a few mg/Nm³ |
| 8 | Fresh make-up air | Replaces the bleed at the ovens | |
| 9 | TK-101 crude NMP tank (vertical, cone roof, nitrogen blanket, inside a bund) | Collects condensate from E-102 and E-103 and the scrubber liquid | About 80-88 wt% NMP, rest water, about 35 °C |
| 10 | P-101A/B feed pumps, E-105 feed preheater (LP steam) | Feed to C-101 | |
| 11 | C-101 dewatering column (packed, under vacuum) with E-107 condenser, V-101 reflux drum, P-102A/B reflux and distillate pumps, VP-101 vacuum package, E-108 reboiler (LP steam, thermosyphon), P-103A/B bottoms pumps | Water goes overhead; dry NMP leaves at the bottom | Top about 15 kPa(a); bottom about 140 °C |
| 12 | TK-103 waste water tank, P-108A/B | Distillate water to the effluent treatment plant | |
| 13 | C-102 NMP purification column (packed, deeper vacuum) with E-109 condenser, V-102 reflux drum, P-104A/B reflux and product pumps, VP-102 vacuum package, E-110 reboiler, P-105A/B bottoms purge pumps | Pure NMP overhead; heavies at the bottom | Top about 5 kPa(a); top about 110 °C |
| 14 | E-111 product cooler, TK-102 recovered NMP tank, P-107A/B | Product cooled to about 40 °C, stored, sent to slurry mixing | Product at least 99.9 wt% NMP, water at most 200 ppm |
| 15 | TK-104 heavies tank | Small heavies purge, sent to an authorised recycler | |

**Utilities**: cooling water (supply about 32 °C) to E-102, E-107, E-109, E-111; chilled water to E-103; LP steam at about 148 °C to E-105, E-108, E-110 with condensate return; nitrogen to the tank blankets; instrument air to every control and shut-off valve.

**Layout**: the recovery plant stands outdoors beside the cell plant building, compact. The air-side equipment (E-101, coils, fans, scrubber) is close to the building wall where the ducts leave. The two columns (about 15-20 m tall with platforms) stand side by side on a steel structure that also carries the condensers and reflux drums high up; pumps are at grade below the drums. The tank farm (TK-101 to TK-104) is inside a concrete bund, with the transfer pumps outside the bund wall. A pipe rack connects the areas. The control room is in the cell plant building, away from the hazardous area.

**Materials**: stainless steel 304L for columns, drums, NMP piping and tanks (dull, brushed); carbon steel painted for structures, utility piping and the pipe rack (grey or light green, matte); insulation with aluminium cladding on hot lines and columns.

**Safety facts to keep right**: NMP flash point 91 °C; auto-ignition about 245 °C; vapour heavier than air, so gas detectors sit low near pumps and flanges; reproductive toxicant, handled with butyl gloves and face shield; equipment in the area is certified for hazardous areas (gas group IIA, temperature class T3).

**Instruments and valves you may label**: FT-105 (feed flow), FV-105, LT-120 / LV-120 (V-101 level), FV-121 (C-101 reflux, fails open), LT-122 (independent V-101 low-low), TT-123 and XV-124 (C-101 steam trip), FV-141 (C-102 reflux, fails open), LT-151 and XV-151 (TK-102 overfill trip), PSV-101 and PSV-102 (column relief valves).

---

## Part 4. Preview first, then final

1. Run cells a-d only. Watch `preview_<ID>.mp4` and check the card's "Never show" list and Part 2.
2. Send me the preview if you want my check before the final render; it is small.
3. Run e-g for the final render. If Colab disconnects, re-run cell e: it resumes.
4. If a final clip is over 15 MB, re-encode at CRF 24.


---

## Part 5. Video cards

Paste one card at a time after Parts 1-3.

| ID | Title | Release | Length (s) |
|---|---|---|---|
| P1 | HSCR Plant Lifecycle Certification: programme film | R1 | 75-90 |
| P2 | Instagram Reel / YouTube Short | R1 | 30-40 |
| P3 | 15-second teaser | R2 | 15 |
| C1 | How the certification works | R1 | 60 |
| C2 | The plant: NMP recovery for a lithium-ion cell plant | R1 | 75-90 |
| PH1 | Phase 1: Concept and feasibility | R1 | 20-25 |
| PH2 | Phase 2: Basic engineering | R1 | 20-25 |
| PH3 | Phase 3: Detailed engineering and HAZOP | R1 | 20-25 |
| PH4 | Phase 4: Procurement and factory testing | R1 | 20-25 |
| PH5 | Phase 5: Construction | R1 | 20-25 |
| PH6 | Phase 6: Mechanical completion and pre-commissioning | R1 | 20-25 |
| PH7 | Phase 7: Commissioning | R1 | 20-25 |
| PH8 | Phase 8: Start-up and performance test | R1 | 20-25 |
| F1 | Hydrostatic test of a test pack | R1 | 25-40 |
| F2 | Water flushing with a temporary strainer | R2 | 25-40 |
| F3 | Instrument loop check | R1 | 25-40 |
| F4 | Motor insulation test and uncoupled run | R2 | 25-40 |
| F5 | Line-up and start of a centrifugal pump | R1 | 25-40 |
| F6 | Vacuum hold test on a column | R2 | 25-40 |
| F7 | Pump factory acceptance test | R2 | 25-40 |
| F8 | Column start-up at total reflux | R2 | 25-40 |
| F9 | First NMP feed and steady operation | R2 | 20-30 |
| F10 | Product sampling and laboratory analysis | R2 | 25-40 |
| X1 | Pump cavitation from low NPSH | R1 | 20-35 |
| X2 | Loss of vacuum in a column | R2 | 20-35 |
| X3 | Tank overfill stopped by an independent trip | R2 | 20-35 |
| X4 | A closed isolation valve under a relief valve | R2 | 20-35 |
| X5 | NMP leak on a hot line | R2 | 20-35 |
| X6 | Wrong fail position on a reflux valve | R2 | 20-35 |
| E1 | Air side: from the oven exhaust to the stack | R2 | 30-45 |
| E2 | C-101: removing the water | R2 | 30-45 |
| E3 | C-102: battery-grade NMP | R2 | 25-30 |
| E4 | Utilities the plant needs | R2 | 25-30 |

### P1: HSCR Plant Lifecycle Certification: programme film

- **Group**: Promotion
- **Plays at**: YouTube, website home page, pitch deck
- **Phase**: -
- **Format**: 16:9, 1920x1080, 30 fps
- **Length**: 75-90 s
- **Release**: R1
- **Purpose**: Make a final-year student or fresh graduate want the certification: show the journey from a blank site to a running plant, the roles, and what they can do after it. Generic, not tied to one plant.
- **Location**: Montage: engineering office desk (laptop with the emulation), a compact outdoor process plant (columns, pipe rack, tanks), control room, field technician at a pump, a vendor test bench, a plant at dusk with lights on.
- **Shots** (in order):
  1. Slow push-in on an empty, levelled industrial plot at dawn, survey pegs in the ground (4 s)
  2. Laptop on a desk: hands drag a pump symbol onto a P&ID; a review comment appears beside a line (6 s)
  3. Cut to the same pump, real, on its baseplate in the plant; camera rises along a pipe to a packed column with platforms (6 s)
  4. Meeting room: a HAZOP worksheet on a wall screen, four people around a table, seen from behind (5 s)
  5. Vendor shop: a pump on a test bench, gauge needle steady (4 s)
  6. Construction: a column being lifted by a crane onto its foundation, tag line held by a rigger (6 s)
  7. Field technician in full PPE checks a transmitter with a loop calibrator; DCS screen shows the same value (6 s)
  8. Control room: operator starts a pump on the DCS; cut to the pump discharge gauge rising (6 s)
  9. Plant at dusk, lights on, steady stack plume barely visible; slow drone pull-back (8 s)
  10. End card: HSCR logo, 'Plant Lifecycle Certification', hscrgroups.com (6 s)
- **Narration** (exact text):

  > Every plant starts as an empty plot of land. Between that plot and a running plant are thousands of decisions, made by engineers who work as one team. Universities teach the equations. Industry expects you to know what to deliver, to whom, and when. In the HSCR Plant Lifecycle Certification, you take one role in a real project and work it from concept to start-up. You size the equipment, draw the P&IDs, answer the review comments, defend your design in HAZOP, witness the tests, and bring the plant on line. Every number is yours, every document is downloadable, and every mistake is caught the way industry catches it: in review. Finish your role, and you walk into your first job already knowing the work. HSCR Plant Lifecycle Certification. Learn the work before you start it.

- **On-screen labels**: Short captions only: 'Concept', 'Design', 'Review', 'HAZOP', 'Procurement', 'Construction', 'Commissioning', 'Start-up'. End card text.
- **Never show**: No logos of real companies or real plants; no faces in close-up; no game-like UI, no 'level up' graphics; do not show a specific chemical name.
- **Assets**: Rigged characters in PPE (2-3), office/laptop scene, pump, column, pipe rack, crane, control room, test bench

### P2: Instagram Reel / YouTube Short

- **Group**: Promotion
- **Plays at**: Instagram, YouTube Shorts
- **Phase**: -
- **Format**: 9:16, 1080x1920, 30 fps
- **Length**: 30-40 s
- **Release**: R1
- **Purpose**: Vertical cut of P1 for social media, hook in the first 2 seconds.
- **Location**: Re-uses P1 shots, re-framed for vertical.
- **Shots** (in order):
  1. Hook: P&ID drawn on a phone-sized screen, then a hard cut to the real plant from the same angle (3 s)
  2. Four fast cuts: column lift, loop check, HAZOP table, pump start (16 s)
  3. Plant at dusk (6 s)
  4. End card with QR code area left empty for the website link (5 s)
- **Narration** (exact text):

  > This P&ID was drawn by a student. This is what it becomes. In the HSCR Plant Lifecycle Certification you take one role in a real plant project, from concept to start-up. Design it, review it, build it, start it. Learn the work before you start it.

- **On-screen labels**: Large captions, centred, 2-4 words each.
- **Never show**: Same as P1.
- **Assets**: As P1

### P3: 15-second teaser

- **Group**: Promotion
- **Plays at**: Instagram stories, ads
- **Phase**: -
- **Format**: 9:16, 1080x1920, 30 fps
- **Length**: 15 s
- **Release**: R2
- **Purpose**: Teaser for paid promotion.
- **Location**: Re-uses P1/P2 shots.
- **Shots** (in order):
  1. Empty plot to running plant, one continuous drone move (10 s)
  2. End card (5 s)
- **Narration** (exact text):

  > From an empty plot to a running plant. Take the role. HSCR Plant Lifecycle Certification.

- **On-screen labels**: One caption per sentence.
- **Never show**: Same as P1.
- **Assets**: As P1

### C1: How the certification works

- **Group**: Course
- **Plays at**: Start screen, before choosing a role
- **Phase**: -
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 60 s
- **Release**: R1
- **Purpose**: Explain the course in one minute: pick a role, other roles send you inputs, you build deliverables, reviewers comment, you revise and issue, guided run then assessed run, certificate.
- **Location**: Engineering office with a large wall screen showing the project file; laptop on a desk.
- **Shots** (in order):
  1. Desk with laptop showing the role cards (6 s)
  2. Inbox message from the project manager arrives; a deliverable opens (8 s)
  3. Student fills a calculation sheet; a row shows its source document (10 s)
  4. Issue for review; comment sheet returns with three comments (10 s)
  5. Comments answered, Rev B issued, stamp 'Approved' (10 s)
  6. Certificate on screen (8 s)
  7. End card (8 s)
- **Narration** (exact text):

  > You choose one role in the project team. The other roles work beside you and send you their documents as the project moves. Each deliverable you build uses their numbers, and yours feed theirs. When your document is ready, you issue it for review. Reviewers return comments, exactly as on a real project: what is wrong, and where. You answer each comment, revise, and issue again until it is approved. First you work the project with guidance. Then you work it again on your own, with new numbers. Complete both, and you earn the certificate for your role.

- **On-screen labels**: 'Your role', 'Inputs from other roles', 'Issue for review', 'Comments', 'Rev B', 'Approved', 'Guided run', 'Assessed run'.
- **Never show**: No real company names; screens must show the real emulation look (HSCR colours), not invented UI.
- **Assets**: Office scene, laptop; screen recordings of the emulation (I will supply)

### C2: The plant: NMP recovery for a lithium-ion cell plant

- **Group**: Course
- **Plays at**: Project brief (T000), all roles
- **Phase**: 1
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 75-90 s
- **Release**: R1
- **Purpose**: Show the whole system once, in process order, so every student knows what the plant does before any deliverable.
- **Location**: Electrode coating building (sealed), then the outdoor recovery plant beside it: air side, tanks, two columns, product tank.
- **Shots** (in order):
  1. Exterior: cell plant building with a sealed coating hall; ducts leave the roof towards the recovery plant (6 s)
  2. Inside the coating hall (through a glass wall, the hall is sealed): coater oven line, electrode foil running through the oven (8 s)
  3. Follow the exhaust duct out: E-101 heat recovery exchanger, E-102 cooling-water coil, E-103 chilled-water coil, K-101 fans (12 s)
  4. Split: most air returns to the ovens; a bleed goes to the C-103 scrubber and the stack (8 s)
  5. Condensate drains to TK-101 crude NMP tank inside its bund (6 s)
  6. P-101 feeds E-105 preheater and C-101 dewatering column; overhead condenser E-107 and reflux drum V-101 on the structure (12 s)
  7. C-102 purification column; product through E-111 cooler to TK-102 (10 s)
  8. TK-102 transfer back to slurry mixing; TK-103 waste water to effluent treatment (8 s)
  9. Wide closing shot of the compact plant (6 s)
- **Narration** (exact text):

  > In a lithium-ion cell plant, the cathode coating is a slurry made with a solvent called NMP. In the coating ovens the NMP evaporates and leaves with the hot exhaust air. NMP is expensive, and it must not reach the atmosphere, so this recovery system captures it. The hot exhaust first warms the air returning to the ovens. Then a cooling-water coil and a chilled-water coil cool it, and most of the NMP condenses. The cleaned air goes back to the ovens. A small bleed passes through a water scrubber before the stack. The condensate, NMP with some water, is collected in the crude NMP tank. Two columns under vacuum purify it. The first removes the water. The second distils battery-grade NMP, which is cooled, stored, and sent back to slurry mixing. This is the system your team will design, build and start up.

- **On-screen labels**: Equipment tags as they appear: E-101, E-102, E-103, K-101, C-103, TK-101, P-101, E-105, C-101, E-107, V-101, C-102, E-111, TK-102, TK-103.
- **Never show**: Never show gas going into pumps or tanks; never show the coating hall open to outdoors; no equipment floating; do not skip the scrubber or the heat recovery step; no shiny chrome.
- **Assets**: Coating oven line, ducts, air-to-air exchanger, finned coils, fans, packed columns with platforms, drums, pumps, tanks with bund, pipe rack

### PH1: Phase 1: Concept and feasibility

- **Group**: Phase opener
- **Plays at**: First screen of Phase 1, all roles
- **Phase**: 1
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 1 achieves.
- **Location**: Project office and the empty plot beside the cell plant
- **Shots** (in order):
  1. Slow push-in on the empty levelled plot next to the cell plant, survey pegs in the ground
  2. Cut on a matching wall map to the project office: route comparison table on a wall screen
  3. HAZID meeting seen from behind, hazard list on the screen
- **Narration** (exact text):

  > Every project starts with questions: how much NMP, which recovery route, what will it cost, and is it worth it. In this phase the team fixes the basis, compares routes, identifies the major hazards, and takes the go or no-go decision to the board.

- **On-screen labels**: Title card: 'Phase 1 - Concept and feasibility' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH2: Phase 2: Basic engineering

- **Group**: Phase opener
- **Plays at**: First screen of Phase 2, all roles
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 2 achieves.
- **Location**: Engineering office
- **Shots** (in order):
  1. Engineer at a desk, seen over the shoulder: the BFD on screen
  2. The BFD turns into the PFD, then a P&ID sheet
  3. Cut on the column symbol to the plot, where the column outline appears faintly at its real position
- **Narration** (exact text):

  > With the route chosen, the process engineer turns it into a flowsheet: block flow diagram, heat and mass balance, process flow diagram, equipment sizing, line sizing and the first P&IDs. Every other discipline starts from these numbers.

- **On-screen labels**: Title card: 'Phase 2 - Basic engineering' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH3: Phase 3: Detailed engineering and HAZOP

- **Group**: Phase opener
- **Plays at**: First screen of Phase 3, all roles
- **Phase**: 3
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 3 achieves.
- **Location**: Engineering office and HAZOP room
- **Shots** (in order):
  1. HAZOP room: P&ID on the wall screen with one node outlined
  2. Team around the table seen from behind, worksheet being filled
  3. Close view of a red-lined drawing, then the revised sheet stamped IFC
- **Narration** (exact text):

  > Now every line, instrument and trip is defined. The P&IDs go to HAZOP, where the team asks what can go wrong, node by node. Actions are closed, and only then are the drawings issued for construction.

- **On-screen labels**: Title card: 'Phase 3 - Detailed engineering and HAZOP' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH4: Phase 4: Procurement and factory testing

- **Group**: Phase opener
- **Plays at**: First screen of Phase 4, all roles
- **Phase**: 4
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 4 achieves.
- **Location**: Vendor workshop
- **Shots** (in order):
  1. Vendor shop: column shell sections on rollers
  2. Pump on a test bench with gauges and a flow meter
  3. Inspector with a clipboard at a control system cabinet under test
- **Narration** (exact text):

  > Equipment is ordered from vendors. Their drawings are reviewed, and before anything ships, the team witnesses the factory tests: pumps on the test bench, the control system on the test floor.

- **On-screen labels**: Title card: 'Phase 4 - Procurement and factory testing' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH5: Phase 5: Construction

- **Group**: Phase opener
- **Plays at**: First screen of Phase 5, all roles
- **Phase**: 5
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 5 achieves.
- **Location**: Plant site
- **Shots** (in order):
  1. Concrete pour into a column foundation with anchor bolts
  2. Crane lifts C-101 onto its foundation, rigger holds the tag line from a safe distance
  3. Welder behind a welding screen at a pipe spool
  4. Pipe rack with cable trays being filled
- **Narration** (exact text):

  > On site, foundations are poured, the columns are lifted into place, pipes are welded and tested, and cables are pulled. Quality is checked weld by weld and record by record.

- **On-screen labels**: Title card: 'Phase 5 - Construction' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH6: Phase 6: Mechanical completion and pre-commissioning

- **Group**: Phase opener
- **Plays at**: First screen of Phase 6, all roles
- **Phase**: 6
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 6 achieves.
- **Location**: Plant site
- **Shots** (in order):
  1. Barricaded hydrotest, test gauge steady
  2. Technician with a loop calibrator at a transmitter
  3. Punch list board with items being closed
- **Narration** (exact text):

  > Construction hands the plant over system by system. Lines are flushed and pressure tested, every instrument loop is checked, and the punch list is worked down until each system is mechanically complete.

- **On-screen labels**: Title card: 'Phase 6 - Mechanical completion and pre-commissioning' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH7: Phase 7: Commissioning

- **Group**: Phase opener
- **Plays at**: First screen of Phase 7, all roles
- **Phase**: 7
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 7 achieves.
- **Location**: Plant and control room
- **Shots** (in order):
  1. Control room: DCS overview with utilities in service
  2. Field: motor running uncoupled
  3. Pumps running on water
  4. Column vacuum gauge steady
- **Narration** (exact text):

  > Utilities come first: power, instrument air, nitrogen, cooling water and steam. Motors are tested, pumps run on water, and the columns are proven under vacuum. Then the first NMP is introduced.

- **On-screen labels**: Title card: 'Phase 7 - Commissioning' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### PH8: Phase 8: Start-up and performance test

- **Group**: Phase opener
- **Plays at**: First screen of Phase 8, all roles
- **Phase**: 8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-25 s
- **Release**: R1
- **Purpose**: Tell the student where they are in the project lifecycle and what Phase 8 achieves.
- **Location**: Control room, plant and laboratory
- **Shots** (in order):
  1. Control room: steady trends at design rate
  2. Laboratory analyst at a Karl Fischer titrator
  3. Plant at dusk with lights on
  4. Handover certificate signed on a table
- **Narration** (exact text):

  > The plant is brought up step by step to design rate. For three days it runs steadily while the team measures recovery, purity, steam and emissions against the guarantees. Then it is handed over.

- **On-screen labels**: Title card: 'Phase 8 - Start-up and performance test' (first 3 s).
- **Never show**: No people facing camera in close-up; no floating equipment; matte finishes.
- **Assets**: See location

### F1: Hydrostatic test of a test pack

- **Group**: Field action
- **Plays at**: PX5-TP and T104 (piping, commissioning)
- **Phase**: 5-6
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R1
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Construction area, a barricaded section of pipe rack
- **Shots** (in order):
  1. Barricade tape and 'Hydrotest in progress' sign around the test section
  2. Blind flange with a tag at the test boundary
  3. Test pump connected; calibrated gauge rising to test pressure
  4. Hold: gauge needle steady; inspector checks a flange joint for leaks
  5. Drain and dry
- **Narration** (exact text):

  > Before any process fluid enters, every line is pressure tested. The test pack defines the boundary with blinds, and equipment that cannot take the test pressure is removed or isolated. Water is pumped in to the test pressure, held, and every joint is inspected. Then the line is drained and dried, and every temporary blind is listed so none is left behind.

- **On-screen labels**: 'Test boundary', 'Blind', 'Test pressure', 'Hold'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F2: Water flushing with a temporary strainer

- **Group**: Field action
- **Plays at**: T104 (commissioning)
- **Phase**: 6
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Pump bay of P-104
- **Shots** (in order):
  1. Temporary cone strainer fitted at the pump suction
  2. Control valve removed, spool piece fitted
  3. Water flushes through to an open drain at velocity
  4. Strainer opened: weld slag and debris inside
- **Narration** (exact text):

  > Flushing removes the weld slag and debris that construction leaves in the pipes. The flow must be fast enough to carry it out, so a temporary pump is often needed. Control valves are removed and temporary strainers protect the pumps until the water runs clean.

- **On-screen labels**: 'Temporary strainer', 'Spool piece', 'Debris'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F3: Instrument loop check

- **Group**: Field action
- **Plays at**: T105 (instrumentation and control)
- **Phase**: 6
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R1
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Field transmitter on the C-101 bottoms line, then the control room
- **Shots** (in order):
  1. Technician in PPE connects a loop calibrator to transmitter FT-105
  2. Calibrator injects 12 mA
  3. Control room: DCS faceplate shows 50% of range
  4. Technician injects 16 mA; DCS shows 75%; check sheet signed
- **Narration** (exact text):

  > Every instrument loop is checked from the field to the control room. The technician injects known signals, and the control room confirms the reading at each point. A loop passes only if every point is within the acceptance limit. Then the check sheet is signed.

- **On-screen labels**: '4-20 mA', '12 mA = 50%', 'Within limit'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F4: Motor insulation test and uncoupled run

- **Group**: Field action
- **Plays at**: T116 (electrical)
- **Phase**: 7
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Motor of P-103A, coupling guard removed
- **Shots** (in order):
  1. Lock-out tag on the switch
  2. Insulation tester connected to the motor terminals, reading in megohms
  3. Coupling disconnected
  4. Motor bumped: rotation checked against the arrow on the pump casing
  5. Motor runs uncoupled; current checked
- **Narration** (exact text):

  > Before a motor runs, its winding insulation is tested, and the motor is run with the coupling removed. If the rotation is wrong, the pump and its seal are not damaged. Only after the motor runs correctly is the pump coupled and aligned.

- **On-screen labels**: 'Insulation test', 'Uncoupled', 'Rotation'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F5: Line-up and start of a centrifugal pump

- **Group**: Field action
- **Plays at**: PX7-LU (operator)
- **Phase**: 7-8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R1
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Pump bay under V-102
- **Shots** (in order):
  1. Operator opens the suction valve fully
  2. Casing vent opened until liquid comes, then closed (vent to closed drain)
  3. Discharge valve cracked open
  4. Control room starts the pump; discharge gauge rises
  5. Operator opens the discharge valve slowly; standby pump stays lined up
- **Narration** (exact text):

  > A centrifugal pump must never run dry. The suction is opened fully and the casing is vented until it is full of liquid. The discharge is only cracked open, so the motor starts at low power. After start, the discharge is opened slowly while the pressure is watched.

- **On-screen labels**: 'Suction open', 'Vent', 'Discharge cracked', 'Standby in auto'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F6: Vacuum hold test on a column

- **Group**: Field action
- **Plays at**: T122 (process)
- **Phase**: 7
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: C-101 and its vacuum package
- **Shots** (in order):
  1. Vacuum package VP-101 running; column pressure falling on the gauge
  2. Vacuum package isolated
  3. Gauge watched over time; small rise
  4. Engineer calculates the air leak rate on a tablet
- **Narration** (exact text):

  > A vacuum column must be tight. The system is pulled down, isolated, and the pressure rise is watched. From the rise and the system volume the air leak rate is calculated. If it is above the limit, the leaks are found and fixed before any solvent enters.

- **On-screen labels**: 'Isolated', 'Pressure rise', 'Leak rate'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F7: Pump factory acceptance test

- **Group**: Field action
- **Plays at**: PX4-PFAT (mechanical)
- **Phase**: 4
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Vendor test bench
- **Shots** (in order):
  1. Pump on the test bench with suction tank and flow meter
  2. Flow set to the rated point
  3. Discharge gauge and flow meter read
  4. Inspector compares head with the data sheet
  5. Inspector signs or holds the release
- **Narration** (exact text):

  > Before a pump leaves the vendor, its performance is tested at the works. At the rated flow, the measured head must be within the tolerance on the data sheet. A pump outside the tolerance is corrected and tested again. It is far cheaper to fix it here than at site.

- **On-screen labels**: 'Rated flow', 'Measured head', 'Tolerance'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F8: Column start-up at total reflux

- **Group**: Field action
- **Plays at**: T130 (operator)
- **Phase**: 8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: C-101 structure and the control room
- **Shots** (in order):
  1. Cooling water to the condenser; vacuum established
  2. LP steam slowly opened to the reboiler
  3. Reflux drum level rises; reflux pump starts
  4. Top temperature trend settles; no product drawn yet
  5. Draw-off started
- **Narration** (exact text):

  > A column is started at total reflux. Cooling and vacuum come first, then steam to the reboiler. All the condensed liquid returns to the column until the top temperature is steady. Only then is product drawn off, so off-specification product is not made.

- **On-screen labels**: 'Vacuum', 'Steam', 'Total reflux', 'Draw-off'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F9: First NMP feed and steady operation

- **Group**: Field action
- **Plays at**: T131 (operator), T132 (process)
- **Phase**: 8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-30 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Control room, then field
- **Shots** (in order):
  1. DCS overview: feed rate raised in steps
  2. Trends steady
  3. Field operator reads the TK-102 level gauge
  4. Shift log filled
- **Narration** (exact text):

  > The first NMP feed is raised in steps, with stable readings between each step. Operators compare field and control room readings, and every shift records production and key readings in the log.

- **On-screen labels**: 'Feed in steps', 'Steady', 'Shift log'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### F10: Product sampling and laboratory analysis

- **Group**: Field action
- **Plays at**: T119, T137 (commissioning, process)
- **Phase**: 8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-40 s
- **Release**: R2
- **Purpose**: Show the real field activity behind the deliverable, before the student fills it.
- **Location**: Closed sampling point on the product line, then the laboratory
- **Shots** (in order):
  1. Operator with butyl gloves and face shield takes a sample at a closed sampling point
  2. Laboratory: Karl Fischer titrator measures water
  3. Gas chromatograph for purity
  4. Certificate of analysis
- **Narration** (exact text):

  > Product quality is proven by analysis. Samples are taken at a closed sampling point with the right protective equipment. The laboratory measures water by Karl Fischer titration and purity by gas chromatography, and the results are compared with the guarantee.

- **On-screen labels**: 'Closed sampling', 'Water (ppm)', 'Purity (wt%)'
- **Never show**: Correct PPE always (hard hat, glasses, gloves, safety shoes); no one inside a barricaded test area; no one standing under a load; matte finishes.
- **Assets**: Characters in PPE with simple actions (turn valve, read gauge, use calibrator)

### X1: Pump cavitation from low NPSH

- **Group**: Consequence
- **Plays at**: PX2-PH (process)
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R1
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: Reflux drum on a low structure, pump below it
- **Shots** (in order):
  1. Reflux drum mounted too low
  2. Pump running; discharge gauge needle fluctuating
  3. Cutaway of the impeller eye: vapour bubbles forming and collapsing
  4. Noise and vibration; flow drops
  5. Same pump with the drum raised: steady
- **Narration** (exact text):

  > A reflux drum holds liquid at its boiling point, so only the height of liquid above the pump gives it suction head. If the drum is too low, the liquid flashes at the impeller, the bubbles collapse, and the pump cavitates: noise, vibration and falling flow. Raising the drum gives the margin the pump needs.

- **On-screen labels**: 'NPSH available', 'NPSH required', 'Cavitation'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### X2: Loss of vacuum in a column

- **Group**: Consequence
- **Plays at**: T053 (process), T060 (instrumentation and control)
- **Phase**: 3
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R2
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: C-101 and control room
- **Shots** (in order):
  1. Vacuum package trips
  2. Column pressure trend rises
  3. Bottom temperature follows
  4. High-temperature trip cuts the steam
  5. Column safe; alarm acknowledged
- **Narration** (exact text):

  > NMP is distilled under vacuum to keep the temperature low. If the vacuum is lost, the pressure rises, and the bottom temperature rises with it. The high-temperature trip cuts the steam before the liquid becomes too hot.

- **On-screen labels**: 'Pressure rising', 'Temperature rising', 'Trip: steam closed'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### X3: Tank overfill stopped by an independent trip

- **Group**: Consequence
- **Plays at**: T060, T062 (instrumentation and control)
- **Phase**: 3
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R2
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: TK-102 in its bund
- **Shots** (in order):
  1. Level control transmitter stuck
  2. Tank level rises
  3. Independent safety level transmitter reaches high-high
  4. Shut-off valve on the inlet closes; level stops
  5. Without the trip: overflow into the bund (shown greyed)
- **Narration** (exact text):

  > A trip must not depend on the instrument that failed. Here the control transmitter sticks and the tank keeps filling. An independent safety transmitter closes the inlet valve at the high-high level. The bund is the last layer, not the plan.

- **On-screen labels**: 'Control transmitter: stuck', 'Safety transmitter', 'Inlet closed'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### X4: A closed isolation valve under a relief valve

- **Group**: Consequence
- **Plays at**: T114 (process safety chair), T121 (operator)
- **Phase**: 6-7
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R2
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: Top of the C-102 system
- **Shots** (in order):
  1. Relief valve PSV-102 on the overhead
  2. Its isolation valve found closed, no car seal
  3. Inspector stops and tags it
  4. Valve opened and car-sealed open, recorded in the register
- **Narration** (exact text):

  > A relief valve protects only if its path is open. An isolation valve under a relief valve must be locked or car-sealed open, and recorded. Finding one closed means the system has lost its overpressure protection. Start-up stops until it is corrected.

- **On-screen labels**: 'PSV-102', 'Must be car-sealed open'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### X5: NMP leak on a hot line

- **Group**: Consequence
- **Plays at**: T135 (HSE), PX3-FG (HSE)
- **Phase**: 8
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R2
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: Pump bay
- **Shots** (in order):
  1. Small drip from a flange onto an insulated steam line
  2. Gas detector at low level alarms (vapour is heavier than air)
  3. Operator stops the activity and isolates from the control room
  4. Flange re-made with the correct gasket
- **Narration** (exact text):

  > Hot NMP above its flash point gives off flammable vapour, and the vapour is heavier than air, so detectors are mounted low. Any leak near a hot surface stops the work: isolate, make safe, then repair with the correct gasket.

- **On-screen labels**: 'Flash point 91 °C', 'Detector at low level', 'Isolate'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### X6: Wrong fail position on a reflux valve

- **Group**: Consequence
- **Plays at**: T042 (process), PX2-CP (process)
- **Phase**: 3
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 20-35 s
- **Release**: R2
- **Purpose**: Show what happens when this decision is wrong, so the student understands why the rule exists.
- **Location**: C-102 reflux line and control room
- **Shots** (in order):
  1. Instrument air lost
  2. Reflux valve closes (wrong fail position)
  3. Column top temperature rises; product goes off specification
  4. Same event with the valve failing open: full reflux, column stays stable
- **Narration** (exact text):

  > Every automated valve goes to a safe position when air is lost. For a reflux valve, the safe position is open: full reflux keeps the column cool and the product clean. If it fails closed, the column loses its reflux and the product goes off specification.

- **On-screen labels**: 'Air lost', 'Fail closed: wrong', 'Fail open: right'
- **Never show**: No injuries, fire or explosion shown; consequences shown through gauges, trends and equipment behaviour; no floating parts.
- **Assets**: Equipment of the location; cutaway for X1

### E1: Air side: from the oven exhaust to the stack

- **Group**: System explainer
- **Plays at**: PX2-BFD, PX2-PFD (process)
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 30-45 s
- **Release**: R2
- **Purpose**: Explain one part of the plant before the student designs it.
- **Location**: Air side of the recovery plant
- **Shots** (in order):
  1. Exhaust duct from the coating building
  2. E-101 heat recovery exchanger: hot and cold air paths shown with flow arrows
  3. E-102 and E-103 coils with condensate drains
  4. K-101 fans
  5. Split to the ovens and to C-103
  6. C-103 scrubber with P-106 circulation, stack
- **Narration** (exact text):

  > The air side does two jobs: it recovers heat and it recovers NMP. The hot exhaust warms the returning air in E-101. The two coils cool it until most of the NMP condenses. The fans return most of the air to the ovens, and the bleed is scrubbed with water before the stack.

- **On-screen labels**: Tags and flow arrows
- **Never show**: Never show gas flowing into a pump or a tank; complete systems only (condenser, drum, pumps, reboiler all present); matte finishes.
- **Assets**: Equipment of the location; cutaway of packing for E2

### E2: C-101: removing the water

- **Group**: System explainer
- **Plays at**: T023, PX2-PH (process)
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 30-45 s
- **Release**: R2
- **Purpose**: Explain one part of the plant before the student designs it.
- **Location**: C-101 structure
- **Shots** (in order):
  1. Feed from P-101 through preheater E-105
  2. Packed column: liquid down, vapour up (cutaway)
  3. Overhead to condenser E-107 and reflux drum V-101 on the structure
  4. Vacuum package VP-101
  5. Reboiler E-108 at the bottom; bottoms pump P-103
- **Narration** (exact text):

  > The dewatering column separates water from NMP under vacuum. Water, the more volatile component, goes overhead, is condensed and partly returned as reflux. Dry NMP leaves at the bottom. The reflux drum sits high on the structure so the pump below it has enough suction head.

- **On-screen labels**: Tags; 'Water up', 'NMP down'
- **Never show**: Never show gas flowing into a pump or a tank; complete systems only (condenser, drum, pumps, reboiler all present); matte finishes.
- **Assets**: Equipment of the location; cutaway of packing for E2

### E3: C-102: battery-grade NMP

- **Group**: System explainer
- **Plays at**: T023, PX2-PFD (process)
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-30 s
- **Release**: R2
- **Purpose**: Explain one part of the plant before the student designs it.
- **Location**: C-102 structure and tanks
- **Shots** (in order):
  1. Feed from P-103
  2. Pure NMP overhead to E-109 and V-102
  3. Product pump P-104 through cooler E-111 to TK-102
  4. Heavies purged from the bottom by P-105 to TK-104
- **Narration** (exact text):

  > The purification column takes pure NMP overhead under a deeper vacuum. The product is cooled and stored for the slurry mixing area. Heavy impurities collect at the bottom and are purged to the heavies tank.

- **On-screen labels**: Tags
- **Never show**: Never show gas flowing into a pump or a tank; complete systems only (condenser, drum, pumps, reboiler all present); matte finishes.
- **Assets**: Equipment of the location; cutaway of packing for E2

### E4: Utilities the plant needs

- **Group**: System explainer
- **Plays at**: PX2-UT, PX2-UFD (process)
- **Phase**: 2
- **Format**: 16:9, 1920x1080, 24 fps
- **Length**: 25-30 s
- **Release**: R2
- **Purpose**: Explain one part of the plant before the student designs it.
- **Location**: Utility headers on the pipe rack
- **Shots** (in order):
  1. Cooling water supply and return headers
  2. Chilled water to E-103
  3. LP steam to the reboilers and preheater, condensate return
  4. Nitrogen to the tank blankets
  5. Instrument air to the valves
- **Narration** (exact text):

  > The recovery plant runs on utilities. Cooling water and chilled water condense the NMP, low-pressure steam heats the reboilers, nitrogen blankets the tanks, and instrument air moves every control valve.

- **On-screen labels**: Header names, colours per utility
- **Never show**: Never show gas flowing into a pump or a tank; complete systems only (condenser, drum, pumps, reboiler all present); matte finishes.
- **Assets**: Equipment of the location; cutaway of packing for E2

---

## Part 6. What I need from you (Rohith)

**Decisions**
1. Confirm the video list and the release split: **R1** (16 videos: P1, P2, C1, C2, the 8 phase openers, F1, F3, F5, X1) and **R2** (the other 17).
2. Which AI you will paste this into. The pack works with any of them, but tell me, so I can adjust the format if it struggles with long Blender scripts.
3. Music for P1 and P2: send a track you like (CC0 or royalty-free), or let the AI pick one and name its source.

**Files to put in Google Drive, folder `HSCR_videos/_assets/`**
1. **Characters**: 3 rigged FBX characters (Mixamo characters are already rigged, so no rigging is needed): an engineer in office clothes, a field technician in PPE, an operator in coveralls. Each with these Mixamo animations downloaded "with skin": Idle, Walking, Typing, Pointing, Turning a valve (or "Opening" / "Pulling lever"), Looking at clipboard, Talking. File names: `char_engineer.fbx`, `char_technician.fbx`, `char_operator.fbx`, and `anim_<name>.fbx` for the animations.
2. **Equipment models you already have** from the hscrgroups.com 3D models (pump, column, exchanger, tank, valves): export each as GLB in metres, named by type, e.g. `eq_pump_centrifugal.glb`. Tell me which you have; the AI will build the rest procedurally in full detail and download textures and HDRIs from Poly Haven by itself, so you do not need to download those.
3. **Brand**: HSCR logo as a transparent PNG (at least 1000 px wide) and, if you have one, SVG: `hscr_logo.png`.
4. **Screen recordings** for C1 and P1: I will produce these from the emulation and send them to you (`screen_*.mp4`).

**Accounts and space**
- Google Drive with about 15 GB free (frames are stored there during rendering).
- Colab free tier is enough; a final 30 s clip takes several hours on a T4, so one clip per session is realistic. Colab Pro would cut waiting a lot but is not required.

**Your checks per video**
- Watch the preview (small file) against the card's "Never show" list and the Part 2 rules.
- After the final render, send me the MP4 and SRT. I check the technical content against the card and Part 3, then wire it into the emulation and tell you where it plays.

**Hosting**
- The emulation clips (at most 15 MB each) will be served from the website's storage (Cloudflare/Supabase), not from the claude.ai artifact, which has a per-file size limit. P1, P2 and P3 go to YouTube and Instagram from your accounts.
