# look_grade.py: colour pass of the rich picture over finished frames, in ffmpeg. The same chain for stills and for video.
# Bloom on highlights, more colour, a touch of contrast, darker corners, a little edge sharpening.
GRADE = ("format=gbrp,split=2[a][b];[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity=0.55,"
         "eq=saturation=1.2:contrast=1.07,vignette=angle=PI/7,unsharp=5:5:0.35")
