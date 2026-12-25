# V218 sound: src/vo.wav (user VO WindUpVoice) + NumbersBG.m4a under it (ducked by the voice),
# music x2.5 after the last word ("Wind me up.") as the closing hook, fade out at the end -> audio_in/mix.wav
import subprocess, os, json
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(H, "voice", "words.json"))); T_END = W[-1]["t1"] + 0.15; DUR = T_END + 2.85
ff = os.path.join(H, "..", "..", "mac", "bin", "ffmpeg")
fc = (f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.30,atrim=0:{DUR:.2f}[m];"
      f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=whole_dur={DUR:.2f},asplit=2[v][sc];"
      "[m][sc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[md];"
      f"[md]volume='if(gte(t,{T_END:.2f}),2.5,1)':eval=frame,afade=t=out:st={DUR - 0.9:.2f}:d=0.9[mu];"
      f"[v][mu]amix=inputs=2:duration=longest:normalize=0,atrim=0:{DUR:.2f},alimiter=limit=0.95[o]")
subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", os.path.join(H, "src", "vo.wav"), "-i", os.path.join(H, "audio_in", "NumbersBG.m4a"),
                "-filter_complex", fc, "-map", "[o]", "-ar", "44100", os.path.join(H, "audio_in", "mix.wav")], check=True)
print("mix.wav", round(DUR, 2), "s; music up at", round(T_END, 2))
