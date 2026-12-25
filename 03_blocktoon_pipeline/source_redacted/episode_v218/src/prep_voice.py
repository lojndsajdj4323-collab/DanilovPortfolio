# V218: timings from src/vo.wav = the user VO (WindUpVoice.MP3) as is.
import json, subprocess, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = os.path.join(H, "voice")
d = json.load(open(os.path.join(H, "src", "transcript.json")))
ws = []
for w in (w for s in d["segs"] for w in s["words"]):
    t = w["w"].strip()
    if ws and (t.startswith("-") or (t[:1] in ",." and t[1:2].isdigit())): ws[-1]["w"] += t; ws[-1]["t1"] = w["e"]; continue
    ws.append({"w": t, "t0": round(w["s"], 3), "t1": round(w["e"], 3)})
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", os.path.join(H, "src", "vo.wav"), "-ac", "1", "-ar", "44100", os.path.join(V, "narration.wav")], check=True)
json.dump(ws, open(os.path.join(V, "words.json"), "w"), ensure_ascii=False)
with open(os.path.join(V, "words_index.txt"), "w") as fh:
    for i, x in enumerate(ws): fh.write(f"{i}\t{x['t0']:.2f}\t{x['w']}\n")
print("narration", len(ws), "words, ends", ws[-1]["t1"])
