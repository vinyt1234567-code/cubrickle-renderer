"""Render an approved scene plan on an authorized compute host."""
from pathlib import Path
import tempfile
import argparse
import json

CLIPS={
 "detail":"https://svs.gsfc.nasa.gov/vis/a010000/a013300/a013326/BH_AccretionDisk_Sim_360_Center_Square_1080.mp4",
 "wide":"https://svs.gsfc.nasa.gov/vis/a010000/a013300/a013326/BH_AccretionDisk_Sim_360_Continuous_1080.mp4",
}
EFFECTS={"zoom_in","zoom_out","pan_left","pan_right"}

def validate(job):
    if job.get("episode_id")!="black-hole-001": raise ValueError("Only approved pilot episode is available")
    if not 3<=len(str(job.get("hook","")))<=60: raise ValueError("Invalid hook")
    scenes=job.get("scenes")
    if not isinstance(scenes,list) or not 6<=len(scenes)<=10: raise ValueError("Need 6–10 scenes")
    total=0
    for scene in scenes:
        text=scene["narration"]
        if not isinstance(text,str) or not 6<=len(text.split())<=24: raise ValueError("Invalid narration")
        if not isinstance(scene.get("label",""),str) or len(scene.get("label",""))>34: raise ValueError("Invalid label")
        if scene.get("clip") not in CLIPS or scene.get("effect") not in EFFECTS: raise ValueError("Unknown clip/effect")
        total+=len(text.split())
    if not 85<=total<=135: raise ValueError("Invalid total words")

def generate(job:dict,output_path:Path):
    import requests
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline
    from render_core import render
    validate(job)
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d); downloaded={}
        for clip in sorted({s["clip"] for s in job["scenes"]}):
            target=folder/(clip+".mp4")
            with requests.get(CLIPS[clip],stream=True,timeout=(15,90)) as r:
                r.raise_for_status()
                total=0
                with target.open("wb") as out:
                    for chunk in r.iter_content(chunk_size=1024*1024):
                        total+=len(chunk)
                        if total>120*1024*1024: raise RuntimeError("Asset exceeds 120 MB")
                        out.write(chunk)
            downloaded[clip]=target
        pipe=KPipeline(lang_code="a")
        cursor=0; parts=[]; cues=[]; durations=[]; clips=[]; effects=[]
        for scene in job["scenes"]:
            # Synthesise short phrase groups for accurate caption timing.
            words=scene["narration"].split()
            start=cursor
            for j in range(0,len(words),7):
                phrase=" ".join(words[j:j+7])
                audio=np.concatenate([np.asarray(a,dtype=np.float32) for _,_,a in pipe(phrase,voice="af_heart",speed=1.05)])
                begin=cursor/24000
                cursor+=len(audio)
                cues.append((begin,cursor/24000,phrase,scene.get("label","")))
                gap=np.zeros(1200,dtype=np.float32)
                parts.extend([audio,gap]); cursor+=len(gap)
            pause=np.zeros(2400,dtype=np.float32); parts.append(pause); cursor+=len(pause)
            durations.append((cursor-start)/24000)
            clips.append(downloaded[scene["clip"]]); effects.append(scene["effect"])
        narration=folder/"voice.wav"
        sf.write(narration,np.concatenate(parts),24000,subtype="PCM_16")
        duration=cursor/24000
        if not 30<=duration<=60: raise RuntimeError(f"Narration {duration:.1f}s outside 30–60s; adjust script")
        output=folder/"short.mp4"
        render(clips,narration,cues,job["hook"],output,durations=durations,effects=effects)
        path=Path(output_path).resolve()
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(output.read_bytes())
        return {"duration":duration,"bytes":path.stat().st_size}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("job",type=Path)
    p.add_argument("output",type=Path)
    opts=p.parse_args()
    job=json.loads(opts.job.read_text())
    print(json.dumps(generate(job,opts.output)))
