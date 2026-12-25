# voice_stub.py — голос-заглушка для проверки конвейера: без сети и без трат кредитов.
# Пишет те же файлы, что и настоящая озвучка: voice/narration.wav + words.json, voice/hook.wav + hook_words.json.
# Вместо речи — тихий шум по словам, чтобы работали липсинк и сведение. В готовый ролик заглушка идти не должна.
#   python -X utf8 tools/voice_stub.py <ep_dir> "текст истории" ["текст хука"] [слов_в_секунду=4]
import json, os, sys, wave
import numpy as np

SR = 44100


def write(path_wav, path_json, text, wps):
    words = text.split(); step = 1.0 / wps; rng = np.random.default_rng(7)
    audio = np.zeros(int((len(words) * step + 0.3) * SR), np.float32); out = []
    for i, w in enumerate(words):
        t0 = i * step; t1 = t0 + step * 0.85; a = int(t0 * SR); n = int((t1 - t0) * SR)
        audio[a:a + n] = rng.normal(0, 0.12, n) * np.hanning(n)
        out.append({"w": w, "t0": round(t0, 3), "t1": round(t1, 3)})
    with wave.open(path_wav, "wb") as fh:
        fh.setnchannels(1); fh.setsampwidth(2); fh.setframerate(SR)
        fh.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    json.dump(out, open(path_json, "w", encoding="utf8"), ensure_ascii=False)
    return len(words), out[-1]["t1"]


if __name__ == "__main__":
    ep, story = os.path.abspath(sys.argv[1]), sys.argv[2]
    hook = sys.argv[3] if len(sys.argv) > 3 else " ".join(story.split()[:3])
    wps = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    v = os.path.join(ep, "voice"); os.makedirs(v, exist_ok=True)
    n, d = write(os.path.join(v, "narration.wav"), os.path.join(v, "words.json"), story, wps)
    hn, hd = write(os.path.join(v, "hook.wav"), os.path.join(v, "hook_words.json"), hook, wps)
    print(f"STUB narration {n} words {d:.1f}s; hook {hn} words {hd:.1f}s")
