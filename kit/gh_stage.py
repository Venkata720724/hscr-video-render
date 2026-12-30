"""GitHub Actions stages for HSCR videos (the same steps as produce.py, split so many machines can render at once).

  python gh_stage.py prep     --queue ../render/queue.txt --work W --assets A [--chunk 72] [--max-jobs 250]
        check, narration (Kokoro), timing; writes W/<VID>/video.json, narration.wav, captions.srt, timing.json and prints the
        render matrix (one job per shot part) to $GITHUB_OUTPUT as matrix=<json>
  python gh_stage.py render   --vid F5 --shot 1 --frames 1-72 --work W --assets A --blender B
        renders those frames of one shot into W/<VID>/shots/sKK/
  python gh_stage.py assemble --vid F5 --work W --assets A --out O
        labels, titles, HSCR logo, closing card, music, encode -> O/HSCR_<id>_<slug>_v<n>.mp4 (+ .srt)
"""
import os, sys, json, glob, argparse, subprocess
KIT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, KIT)
import produce as P, validate

def video_path(vid):
    hits = glob.glob(os.path.join(KIT, "videos", "*", vid + ".json"))
    if not hits: raise SystemExit(f"no video file for {vid}")
    return hits[0]

def prep(A):
    lines = [l.split("#")[0].strip() for l in open(A.queue) if l.split("#")[0].strip()]
    mode = "check" if "mode: check" in lines else "render"            # check: one still + clash report per shot, no video
    ids, only, fr = [], {}, {}
    for l in lines:                                                   # "T1 shots=1,2,16": render only those shots (to re-do failed ones)
        if l.startswith("mode:"): continue
        vid, *rest = l.split(); ids.append(vid)
        for r in rest:
            if r.startswith("shots="): only[vid] = {int(x) for x in r[6:].split(",") if x}
            if r.startswith("frames="): fr[vid] = tuple(int(x) for x in r[7:].split("-"))   # "T1 shots=1 frames=1-48": re-do one lost part
    P.A_glob["assets"] = A.assets; jobs = []
    for vid in ids:
        video = json.load(open(video_path(vid))); wd = os.path.join(A.work, vid); os.makedirs(wd, exist_ok=True)
        errs = validate.check(video)
        if errs: raise SystemExit(f"{vid}: JSON problems:\n- " + "\n- ".join(errs))
        if any(s.get("say") for s in video["shots"]):                  # narration tied to shots: shots lengthen to fit their lines
            timing, total = P.tts_shots(video, wd); video["time_scale"] = 1.0
        else:
            timing, total = P.tts(video, wd)
            shots_s = sum(float(s["secs"]) for s in video["shots"])
            video["time_scale"] = max(0.6, min(1.8, total / shots_s)) if video.get("fit_to_voice", True) else 1.0
        json.dump(video, open(os.path.join(wd, "video.json"), "w"), indent=1)
        json.dump(timing, open(os.path.join(wd, "timing.json"), "w"))
        P.srt(timing, os.path.join(wd, "captions.srt"))
        fps = int(video.get("fps", 24))
        if mode == "check":
            for k, s in enumerate(video["shots"]):
                n = int(round(float(s["secs"]) * video["time_scale"] * fps)); jobs.append(dict(vid=vid, shot=k, frames=f"check{max(1, n // 2)}", name=f"{vid}-s{k:02d}-check"))
            print(f"[prep] {vid}: CHECK run, {len(video['shots'])} shots"); continue
        for k, s in enumerate(video["shots"]):
            if vid in only and k not in only[vid]: continue
            n = int(round(float(s["secs"]) * video["time_scale"] * fps)); a = 1; ch = int(video.get("chunk", A.chunk))
            if vid in fr: a, n = max(1, fr[vid][0]), min(n, fr[vid][1]); ch = min(ch, 24)   # smaller parts: less load per runner
            if s.get("set") == "flat": ch = n                          # 2D shots are quick: one job each   # a video can ask for smaller parts (finishes sooner)
            while a <= n:
                b = min(n, a + ch - 1)
                if n - b < ch // 3: b = n                           # no tiny last part
                jobs.append(dict(vid=vid, shot=k, frames=f"{a}-{b}", name=f"{vid}-s{k:02d}-{a:04d}")); a = b + 1
        print(f"[prep] {vid}: narration {total:.1f} s, time scale {video['time_scale']:.2f}, {len(video['shots'])} shots")
    if len(jobs) > A.max_jobs: raise SystemExit(f"{len(jobs)} render jobs: more than {A.max_jobs}; put fewer videos in the queue")
    out = os.environ.get("GITHUB_OUTPUT")
    line = "matrix=" + json.dumps(dict(include=jobs)) + "\n" + "vids=" + json.dumps(ids) + "\n" + "mode=" + ("partial" if only else mode) + "\n"
    if out: open(out, "a").write(line)
    print(f"[prep] {len(jobs)} render jobs"); print(line)

def check(A):
    """One still at the middle of the shot and the clash report (people, camera, static), without stopping on clashes."""
    wd = os.path.join(A.work, A.vid); vjson = os.path.join(wd, "video.json"); mid = A.frames[5:]
    env = dict(os.environ, HSCR_CLASH_STRICT="0")
    cmd = [A.blender, "-b", "--factory-startup", "-P", os.path.join(KIT, "render_shot.py"), "--", "--video", vjson, "--shot", str(A.shot),
           "--out", os.path.join(wd, "shots"), "--assets", A.assets, "--mode", "preview", "--cpu", "--stills", mid]
    r = subprocess.run(cmd, env=env, text=True, capture_output=True); log = (r.stdout or "") + (r.stderr or "")
    sd = os.path.join(wd, "shots", f"s{A.shot:02d}"); od = os.path.join(A.out, "checks"); os.makedirs(od, exist_ok=True)
    base = os.path.join(od, f"{A.vid}_s{A.shot:02d}")
    open(base + ".log", "w").write("\n".join(l for l in log.splitlines() if "[hscr]" in l or "Error" in l or "Traceback" in l or l.startswith("  File"))[-20000:])
    st = glob.glob(os.path.join(sd, "still_*.jpg"))
    if st: import shutil; shutil.copy(st[0], base + ".jpg")
    if os.path.exists(os.path.join(sd, "clash.json")): import shutil; shutil.copy(os.path.join(sd, "clash.json"), base + "_clash.json")
    print(open(base + ".log").read()[-4000:]); print("[check] done", base, "still" if st else "NO STILL", "rc", r.returncode)

def fetch_clips(video, clips):
    """Download the frames of the earlier renders that flat shots reuse (artifacts frames-<VID>-sKK-*, kept 5 days)."""
    import flat
    runs = video.get("clip_runs", {})
    for vid, shots in flat.clip_sources(video).items():
        run = runs.get(vid)
        if not run: raise SystemExit(f"clip_runs has no run id for {vid}")
        names = subprocess.run(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}/artifacts?per_page=100", "--jq", ".artifacts[].name"],
                               text=True, capture_output=True, check=True).stdout.split()
        for sk in sorted(shots):
            for nm in [n for n in names if n.startswith(f"frames-{vid}-{sk}-")]:
                import tempfile, shutil                                   # each artifact into its own folder, then merged
                tmp = tempfile.mkdtemp(prefix="clip_")
                r = subprocess.run(["gh", "run", "download", str(run), "-n", nm, "-D", tmp], text=True, capture_output=True)
                if r.returncode != 0:
                    print("::error::clip download failed for " + nm + ": " + (r.stderr or r.stdout or "")[-600:].replace("\n", " | ")); r.check_returncode()
                shutil.copytree(tmp, os.path.join(clips, vid), dirs_exist_ok=True); shutil.rmtree(tmp, ignore_errors=True)
            print(f"[clips] {vid}/{sk}: {len(glob.glob(os.path.join(clips, vid, sk, 'f_*.jpg')))} frames")

def render(A):
    if A.frames.startswith("check"): return check(A)
    wd = os.path.join(A.work, A.vid); vjson = os.path.join(wd, "video.json")
    video = json.load(open(vjson))
    if video["shots"][A.shot].get("set") == "flat":
        import flat, traceback
        try:
            clips = os.environ.get("HSCR_CLIPS", "/tmp/clips"); fetch_clips(dict(video, shots=[video["shots"][A.shot]]), clips)
            flat.render(video, A.shot, os.path.join(wd, "shots"), A.assets, clips, A.frames); return
        except BaseException as e:
            print("::error::flat shot failed: " + (traceback.format_exc()[-900:]).replace("\n", " | ")); raise
        clips = os.environ.get("HSCR_CLIPS", "/tmp/clips"); fetch_clips(dict(video, shots=[video["shots"][A.shot]]), clips)
        flat.render(video, A.shot, os.path.join(wd, "shots"), A.assets, clips, A.frames); return
    env = dict(os.environ, HSCR_FRAMES=A.frames)
    cmd = [A.blender, "-b", "--factory-startup", "-P", os.path.join(KIT, "render_shot.py"), "--", "--video", vjson, "--shot", str(A.shot),
           "--out", os.path.join(wd, "shots"), "--assets", A.assets, "--mode", "final", "--cpu"] + (["--samples", A.samples] if A.samples else [])
    r = subprocess.run(cmd, env=env, text=True, capture_output=True)
    log = (r.stdout or "") + (r.stderr or ""); open(os.path.join(wd, f"render_s{A.shot:02d}_{A.frames}.log"), "w").write(log)
    for l in log.splitlines():
        if "[hscr]" in l or "Error" in l or "Traceback" in l or l.startswith("  File"): print(l)
    a, b = [int(x) for x in A.frames.split("-")]; sd = os.path.join(wd, "shots", f"s{A.shot:02d}")
    missing = [f for f in range(a, b + 1) if not os.path.exists(os.path.join(sd, f"f_{f:04d}.jpg")) or os.path.getsize(os.path.join(sd, f"f_{f:04d}.jpg")) == 0]
    if r.returncode != 0 or missing:
        tail = [l for l in log.splitlines() if l.strip()][-12:]
        print("::error::render failed (" + str(len(missing)) + " frames missing): " + " | ".join(tail)[-900:])
        raise SystemExit(f"render failed: {len(missing)} frames missing\n" + log[-3000:])
    for f in glob.glob(os.path.join(sd, "*.blend")): os.remove(f)      # keep the artifact small

def assemble(A):
    wd = os.path.join(A.work, A.vid); video = json.load(open(os.path.join(wd, "video.json")))
    timing = [tuple(t) for t in json.load(open(os.path.join(wd, "timing.json")))]
    if os.environ.get("HSCR_REVOICE") and any(s.get("say") for s in video["shots"]):   # new narration on the same frames (pronunciation fixes)
        import shutil; shutil.rmtree(os.path.join(wd, "audio_shots"), ignore_errors=True)
        timing, _ = P.tts_shots(video, wd, keep_secs=True); print("[assemble] narration re-voiced")
    P.A_glob["assets"] = A.assets
    class O: pass
    o = O(); o.mode = "final"; o.assets = A.assets
    n = P.composite(video, wd, timing, o); mp4 = P.encode(video, wd, n, o, A.out); print("[assemble] DONE", mp4)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage"); ap.add_argument("--queue"); ap.add_argument("--work", required=True)
    ap.add_argument("--assets", required=True); ap.add_argument("--vid"); ap.add_argument("--shot", type=int); ap.add_argument("--frames")
    ap.add_argument("--blender", default="blender"); ap.add_argument("--samples"); ap.add_argument("--out", default="out")
    ap.add_argument("--chunk", type=int, default=72); ap.add_argument("--max-jobs", dest="max_jobs", type=int, default=250)
    A = ap.parse_args(); dict(prep=prep, render=render, assemble=assemble)[A.stage](A)
