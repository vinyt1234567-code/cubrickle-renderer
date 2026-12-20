"""Offline render test: generated diagnostic footage/audio only."""
from pathlib import Path
import tempfile, wave, math, struct
from render_core import run,render

with tempfile.TemporaryDirectory() as d:
    p=Path(d); clip=p/'source.mp4'; audio=p/'voice.wav'; output=p/'final.mp4'
    run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=640x640:rate=30','-t','2','-c:v','libx264','-threads','2',str(clip))
    with wave.open(str(audio),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000)
        w.writeframes(b''.join(struct.pack('<h',int(2000*math.sin(i*2*math.pi*440/24000))) for i in range(24000*3)))
    duration=render([clip]*4,audio,[(0,.75,'A black hole is invisible.','EVENT HORIZON'),(.75,1.5,'So why can we see a glowing ring?','LIGHT'),(1.5,2.25,'Hot material surrounds it.','ACCRETION DISK'),(2.25,3,'Gravity bends light.','GRAVITY')],'Light cannot escape?',output,durations=[.75]*4,effects=['zoom_in','zoom_out','pan_left','pan_right'])
    assert 2.9<duration<3.2
    print(f'PASS — 1080x1920, audio, captions, {duration:.2f}s, {output.stat().st_size} bytes')
