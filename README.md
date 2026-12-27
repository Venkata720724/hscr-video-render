# HSCR video render

Renders the HSCR Plant Lifecycle Certification videos on free GitHub runners. Nothing has to stay open on your side.

- **Start a render:** add video ids to `render/queue.txt` (one per line) and commit. You can also go to Actions > Render videos > Run workflow.
- **Finished videos:** the `renders` branch, folder `videos/`. Each run also keeps them for 30 days under Actions > the run > Artifacts.
- **Logs:** the `logs` branch, one folder per run.
- **Licensed animation files** are stored encrypted (`assets_enc/`). They are unlocked with the repository secret `ASSETS_KEY`.

Contents: `kit/` holds the scene builders, the people (MPFB bodies with HSCR work clothes), the shot files (`kit/videos/`) and the assembly. `assets/` holds the free Poly Haven sky and textures (CC0).
