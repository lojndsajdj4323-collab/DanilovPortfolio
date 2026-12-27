"""Build a 20-cue, original procedural SFX stem for V218 Wind-Up Key."""
import math, random, wave, struct, csv, os
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'audio_in')
os.makedirs(OUT, exist_ok=True)
SR, DURATION = 22050, 131.38
N = round(SR * DURATION)
mix = array('f', [0.0]) * N
rng = random.Random(218)

# 20 authored cues, times follow the current V218 shotlist and voice timeline.
cues = [
 (0.18, 'wind_up_key', 'Close brass key winding, three tactile ratchet turns'),
 (5.88, 'freeze_burger', 'Quick comedic freeze zap and soft burger splat'),
 (7.34, 'restart_crank', 'Key crank followed by a springy restart pop'),
 (8.98, 'pillow_hit', 'Pillow whoosh and muffled face thump'),
 (11.16, 'reach_gag', 'Short dizzy spin whoosh with squeaky stop'),
 (12.86, 'school_bus', 'Distant school bus air-brake hiss and friendly honk'),
 (15.27, 'three_cranks', 'Three crisp matching key crank clicks'),
 (16.54, 'zoom_gnome', 'Fast toy-like zip past and tiny puzzled plink'),
 (19.70, 'whistle_halftime', 'Coach whistle chirp, stadium hush, orange-slice plop'),
 (21.78, 'ball_freeze', 'Running shoe taps, ball roll, sudden soft stop'),
 (24.82, 'dad_freeze', 'Jogging footsteps, mechanical slowdown, tiny bird chirp'),
 (31.75, 'tag_taps', 'Three playful shoulder-tag pats'),
 (36.92, 'slide_sleep', 'Slide swoosh into soft stop and sleepy sparkle'),
 (40.80, 'mom_wind', 'Two-handed heavy wind-up crank, warm activation chime'),
 (43.40, 'gold_truck', 'Truck arrival rumble, bright golden sparkle flourish'),
 (52.66, 'mayor_flip', 'Comedic backflip whoosh and light landing bounce'),
 (60.25, 'town_freeze', 'Four descending clockwork clicks with magical freeze shimmer'),
 (64.90, 'reverse_key', 'Golden key unwinds backwards with creak and airy reverse fizz'),
 (68.95, 'keys_river', 'Brass keys clatter into a broad watery splash'),
 (81.68, 'chase_climax', 'Hero leap, hood fabric tug, near-miss sting'),
 (85.92, 'money_bag', 'Money bag grab, cloth rustle and coins jingle'),
 (89.24, 'fountain_chase', 'Quick footsteps and fountain-side rushing pass'),
 (98.22, 'villain_wheeze', 'Exhausted villain pant and comic jacket toss'),
 (103.82, 'freeze_climax', 'Final leap whoosh cut to a crisp magical freeze'),
 (106.28, 'chain_key', 'Brass chain and key lift with bright success chime'),
 (108.12, 'restart_crank', 'Chief winds up; donut lands with a soft plop'),
 (109.92, 'town_restart', 'Rapid warm clockwork clicks bloom into a town-wide shimmer'),
 (113.12, 'magnet_keys', 'Magnet hum, keys snap together and rise'),
 (119.62, 'night_mom', 'Quiet bedroom settle, gentle fabric and warm chime'),
 (127.82, 'final_wind', 'Tender final key turn and soft sparkle tail'),
]

def add_tone(buf, freq, amp, decay, phase=0, sweep=0):
    for i in range(len(buf)):
        t=i/SR; env=math.exp(-t/decay)
        f=max(30, freq + sweep*t)
        buf[i] += amp*env*math.sin(2*math.pi*(f*t + phase))

def add_noise(buf, amp, decay, lowpass=0.0):
    lp=0.0
    for i in range(len(buf)):
        x=rng.uniform(-1,1)
        lp=lp*(1-lowpass)+x*lowpass if lowpass else x
        buf[i] += amp*math.exp(-(i/SR)/decay)*lp

def synth(name):
    dur={'school_bus':1.25,'town_freeze':1.3,'gold_truck':1.5,'keys_river':1.25,'chase_climax':1.5}.get(name,0.8)
    b=array('f',[0.0])*round(SR*dur)
    if name in ('wind_up_key','three_cranks','restart_crank','mom_wind'):
        turns=3 if name in ('three_cranks','mom_wind') else 2
        for k in range(turns):
            start=round((k*0.18)*SR)
            sub=array('f',[0.0])*max(0,len(b)-start)
            add_tone(sub, 950, .16, .035); add_tone(sub, 1550,.07,.025)
            add_noise(sub,.10,.045,.25)
            for i,x in enumerate(sub): b[start+i]+=x
        add_tone(b, 420, .10,.22, sweep=260)
    elif name in ('freeze_burger','ball_freeze','dad_freeze','town_freeze'):
        add_noise(b,.20,.12,.15); add_tone(b, 720,.16,.20,sweep=-460); add_tone(b,1100,.06,.35)
        if name=='freeze_burger': add_noise(b,.23,.08,.45)
        if name=='dad_freeze': add_tone(b,2100,.07,.18)
    elif name in ('pillow_hit','tag_taps'):
        for k in range(3 if name=='tag_taps' else 1):
            st=round(k*.20*SR); sub=array('f',[0.0])*max(0,len(b)-st)
            add_noise(sub,.22,.055,.35); add_tone(sub,110,.18,.08)
            for i,x in enumerate(sub): b[st+i]+=x
    elif name in ('reach_gag','zoom_gnome','mayor_flip','slide_sleep','chase_climax'):
        add_noise(b,.18,.22,.08); add_tone(b,500,.13,.24,sweep=900)
        add_tone(b,880,.08,.25,sweep=-420)
        if name=='chase_climax': add_tone(b,170,.14,.25); add_tone(b,1250,.07,.5)
    elif name=='school_bus':
        add_noise(b,.08,.55,.03); add_tone(b,280,.18,.6); add_tone(b,350,.15,.58); add_noise(b,.08,.28,.2)
    elif name=='whistle_halftime':
        add_tone(b,1900,.18,.20); add_tone(b,2400,.15,.15); add_noise(b,.07,.35,.2)
    elif name=='mom_wind':
        add_tone(b,630,.08,.5); add_tone(b,1040,.08,.65); add_noise(b,.06,.4,.2)
    elif name=='gold_truck':
        add_noise(b,.14,.7,.04); add_tone(b,90,.15,.55); add_tone(b,1350,.10,.7); add_tone(b,1850,.08,.5)
    elif name=='reverse_key':
        add_tone(b,780,.17,.55,sweep=-900); add_noise(b,.12,.45,.12); add_tone(b,240,.10,.5,sweep=180)
    elif name=='keys_river':
        for f in (1250,1650,2050,2450): add_tone(b,f,.07,.3,rng.random(),sweep=-f*.4)
        add_noise(b,.27,.45,.08); add_tone(b,100,.12,.35)
    return b

for t,name,_ in cues:
    s=synth(name); start=round(t*SR)
    for i,x in enumerate(s):
        j=start+i
        if j<N: mix[j]+=x
# Gentle normalization; retain headroom for VO and music.
peak=max(abs(x) for x in mix) or 1
scale=.55/peak
with wave.open(os.path.join(OUT,'sfx.wav'),'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    chunk=bytearray()
    for x in mix:
        v=max(-1,min(1,x*scale)); chunk.extend(struct.pack('<h',round(v*32767)))
    w.writeframes(chunk)
with open(os.path.join(OUT,'sfx_cues.csv'),'w',newline='') as f:
    wr=csv.writer(f); wr.writerow(['time_seconds','cue','description']); wr.writerows(cues)
print('Created audio_in/sfx.wav and sfx_cues.csv:',len(cues),'cues,',DURATION,'seconds')
