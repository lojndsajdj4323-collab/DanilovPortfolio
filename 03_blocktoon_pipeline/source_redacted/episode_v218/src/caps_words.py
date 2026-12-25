# V217: caption fixes. huss -> HUSS (accent), whisper's "hussars" -> "hussers".
import json, os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); p = os.path.join(H, "voice", "words.json")
W = json.load(open(p)); n = 0
for w in W:
    if w["w"].lower().startswith("hussar"): w["w"] = "hussers"
    c = re.sub(r"[^A-Za-z0-9$]", "", w["w"]).lower()
    if c in ("huss", "husses", "hussing"): w["w"] = w["w"].upper(); n += 1
json.dump(W, open(p, "w"), ensure_ascii=False); print("caps", n)
