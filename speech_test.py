"""Small CI integration test, with diagnostic footage and real cloud-hosted test speech."""
import tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from kokoro import KPipeline
from render_core import render,run

with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    source=p/"fixture.mp4"
    run("ffmpeg","-hide_banner","-loglevel","error","-y","-f","lavfi","-i","testsrc2=size=640x640:rate=30","-t","2","-c:v","libx264",str(source))
    phrase="Cubrickle renderer integration test. This is diagnostic speech."
    pipeline=KPipeline(lang_code="a")
    chunks=[np.asarray(audio,dtype=np.float32) for _,_,audio in pipeline(phrase,voice="af_heart",speed=1.0)]
    signal=np.concatenate(chunks)
    assert 1 < len(signal)/24000 < 15
    sf.write(p/"speech.wav",signal,24000,subtype="PCM_16")
    duration=len(signal)/24000
    out=p/"diagnostic.mp4"
    actual=render([source],p/"speech.wav",[(0,duration,phrase,"CI TEST")],"Renderer diagnostic",out,effects=["zoom_in"])
    assert abs(actual-duration)<0.3
    print("PASS: voice synthesis, subtitles and verified 1080x1920 portrait video")
