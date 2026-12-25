#!/usr/bin/env python3
"""Hero's Proof - Story Mode scene voices.

Reads scene_voice_script.json, records each line with ElevenLabs v3, and joins
the lines into assets/audio/Stage N Scene N.mp3 (the names index.html looks for).
Single lines are kept in voice/scenes/. A line is only recorded again when its
text or voice changes, so re-running is safe and doesn't spend credits twice.

    python gen_scene_voice.py [--only "Stage 1"] [--check] [--dry-run]
"""
import argparse, hashlib, json, os, pathlib, re, subprocess, sys, time

API = "https://api.elevenlabs.io/v1"
MODEL, STABILITY = "eleven_v3", 0.5
LINES, OUT = pathlib.Path("voice/scenes"), pathlib.Path("assets/audio")
GAP = 0.55            # default pause between lines, in seconds
LOUDNESS = -14        # matches the Stage 0 recordings


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def line_path(slug, i, voice_id, text):
    h = hashlib.sha1(f"{MODEL}|{STABILITY}|{voice_id}|{text}".encode()).hexdigest()[:8]
    return LINES / f"{slug}_{i:02d}_{h}.mp3"


def record(path, voice_id, text):
    import requests
    for attempt in range(4):
        r = requests.post(f"{API}/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                          headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]},
                          json={"text": text, "model_id": MODEL, "voice_settings": {"stability": STABILITY}},
                          timeout=120)
        if r.status_code == 200:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(r.content)
            return
        if r.status_code not in (429, 500, 502, 503):
            break
        time.sleep(6 * (attempt + 1))
    sys.exit(f"Could not record {path.name}: {r.status_code} {r.text[:300]}")


def check(path, text):
    """Listen back with speech-to-text and print any line that sounds different."""
    import requests
    with open(path, "rb") as f:
        r = requests.post(f"{API}/speech-to-text", headers={"xi-api-key": os.environ["ELEVEN_API_KEY"]},
                          data={"model_id": "scribe_v1", "language_code": "en", "tag_audio_events": "false"},
                          files={"file": f}, timeout=120)
    if r.status_code != 200:
        print(f"  CHECK unavailable: {r.status_code} {r.text[:160]}")
        return
    norm = lambda s: re.sub(r"[^a-z0-9' ]+", " ", re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", s).lower().replace("’", "'")).split()
    heard = r.json().get("text", "")
    print(f"  CHECK {'ok  ' if norm(heard) == norm(text) else 'DIFF'} {path.name}: {heard}")


def build(scene, rows):
    """Trim the silence around each line, add pauses, join and level the loudness."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB"
    inputs, graph, labels, k = [], [], "", 0
    for n, (paths, gap) in enumerate(rows):
        parts = ""
        for p in paths:
            inputs += ["-i", p]
            graph.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=mono,{trim},areverse,{trim},areverse,"
                         f"loudnorm=I=-16:TP=-2,aresample=44100[p{k}]")
            parts += f"[p{k}]"
            k += 1
        mix = f"amix=inputs={len(paths)}:duration=longest:normalize=0,volume=0.75," if len(paths) > 1 else ""
        graph.append(f"{parts}{mix}apad=pad_dur={gap}[l{n}]")
        labels += f"[l{n}]"
    graph.append(f"{labels}concat=n={len(rows)}:v=0:a=1,loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11,aresample=44100[out]")
    OUT.mkdir(parents=True, exist_ok=True)
    ffmpeg(*inputs, "-filter_complex", ";".join(graph), "-map", "[out]", "-ac", 1, "-b:a", "96k", OUT / f"{scene}.mp3")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help='for example "Stage 1"')
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = json.load(open("scene_voice_script.json", encoding="utf-8"))
    voices, chars = data["voices"], 0
    for scene, lines in data["scenes"].items():
        if a.only and not (scene + " ").startswith(a.only.strip() + " "):
            continue
        slug = "s" + "-".join(re.findall(r"\d+", scene))
        rows, keep = [], set()
        for i, (who, text, *gap) in enumerate(lines, 1):
            paths = []
            for w in voices[who].get("mix", [who]):
                vid = voices[w]["id"]
                p = line_path(slug, i, vid, text)
                paths.append(p)
                keep.add(p.name)
                if not p.exists():
                    chars += len(text)
                    if not a.dry_run:
                        record(p, vid, text)
                        if a.check:
                            check(p, text)
            rows.append((paths, gap[0] if gap else GAP))
        if a.dry_run:
            continue
        for old in LINES.glob(f"{slug}_*.mp3"):
            if old.name not in keep:
                old.unlink()
        build(scene, rows)
        print(f"{scene}: {len(rows)} lines joined")
    print(f"{chars} characters {'to record' if a.dry_run else 'recorded'}")


if __name__ == "__main__":
    main()
