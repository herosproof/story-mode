#!/usr/bin/env python3
"""Side branch only: accent previews of "Lumi the Witch" with ElevenLabs Voice Remixing.
Makes previews, saves no voice, and never changes the original."""
import base64, json, os, pathlib, requests
VOICE = "iIPqKwQuoACVblElW7Zo"
OUT = pathlib.Path("voice/audition/remix"); OUT.mkdir(parents=True, exist_ok=True)
TEXT = ("Water. Banana. Tomato. Car. Dance. Hot. Bird. Strawberry. "
        "Hello, Hero! Can you find my little red flower in the garden? I can't open the castle door without your help!")
A = "Give this voice a General American accent, like a native speaker from the United States. Keep everything else the same."
M = "Give this voice a Mid-Atlantic accent, halfway between American and British English. Keep everything else the same."
JOBS = [("us-low", A, .35), ("us-mid", A, .6), ("us-high", A, .8), ("mid", M, .6)]
H = {"xi-api-key": os.environ["ELEVEN_API_KEY"]}
res = []
for name, how, strength in JOBS:
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-voice/{VOICE}/remix?output_format=mp3_44100_128", headers=H, timeout=300,
                      json={"voice_description": how, "text": TEXT, "prompt_strength": strength, "model_id": "eleven_ttv_v4"})
    print(name, r.status_code, "" if r.ok else r.text[:400], {k: v for k, v in r.headers.items() if "cost" in k.lower()}, flush=True)
    if not r.ok:
        if r.status_code in (401, 403): break
        continue
    for i, p in enumerate(r.json()["previews"]):
        f = f"{name}-{i+1}.mp3"; (OUT / f).write_bytes(base64.b64decode(p["audio_base_64"]))
        res.append({"file": f, "id": p["generated_voice_id"], "set": name, "strength": strength, "secs": p.get("duration_secs")}); print(f, p["generated_voice_id"], p.get("duration_secs"), flush=True)
(OUT / "previews.json").write_text(json.dumps(res, indent=1))
