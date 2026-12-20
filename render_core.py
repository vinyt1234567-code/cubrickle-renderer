"""Watermark-free portrait video compositor. No network or AI dependency."""
from pathlib import Path
import subprocess
import textwrap
import wave
import json

WIDTH, HEIGHT = 1080, 1920

def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def seconds(path):
    with wave.open(str(path), 'rb') as f:
        return f.getnframes() / f.getframerate()

def timestamp(sec):
    cs = round(sec * 100)
    return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"

def safe_ass(text):
    return text.replace("\\", "").replace("{", "").replace("}", "").replace("\n", r"\N")

def make_ass(path, hook, cues, duration):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,DejaVu Sans,64,&H00E9FFFF,&H00FFFFFF,&H00120C1C,&H00120C1C,-1,0,0,0,100,100,1,0,1,2,0,8,76,76,170,1
Style: Subtitle,DejaVu Sans,59,&H00FFFFFF,&H00FFFFFF,&H00120C1C,&H00120C1C,-1,0,0,0,100,100,0,0,1,3,2,5,90,90,0,1
Style: Label,DejaVu Sans,29,&H00F3AEFF,&H00FFFFFF,&H00120C1C,&H00120C1C,-1,0,0,0,100,100,3,0,1,1,0,8,90,90,115,1
Style: Credit,DejaVu Sans,20,&H00B8BACB,&H00FFFFFF,&H00120C1C,&H00120C1C,0,0,0,0,100,100,0,0,1,1,0,2,65,65,280,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    def ev(start,end,style,text):
        events.append(f"Dialogue: 0,{timestamp(start)},{timestamp(end)},{style},,0,0,0,,{text}")
    ev(0,duration,'Label','CUBRICKLE  /  SPACE')
    ev(0,duration,'Hook',safe_ass('\n'.join(textwrap.wrap(hook.upper(), 23))))
    ev(0,duration,'Credit','VISUALIZATION: NASA GODDARD / JEREMY SCHNITTMAN')
    for cue in cues:
        begin,end,line=cue[:3]
        if len(cue)>3 and cue[3]:
            ev(begin,end,'Label',r'{\pos(540,1305)}'+safe_ass(cue[3].upper()))
        words='\n'.join(textwrap.wrap(line, 24, break_long_words=False))
        ev(begin,end,'Subtitle',r'{\pos(540,1455)\fad(75,75)}'+safe_ass(words))
    path.write_text(header+'\n'.join(events)+'\n',encoding='utf-8')

def render(clips, narration, cues, hook, output, durations=None, effects=None):
    output=Path(output).absolute()
    duration=seconds(narration)
    root=output.parent
    ass=root/'captions.ass'
    make_ass(ass,hook,cues,duration)
    segs=[]
    for i,clip in enumerate(clips):
        segment=root/f'part-{i}.mp4'
        length=durations[i] if durations else duration/len(clips)
        frames=max(1,round(length*30))
        p=f"min(1,on/{frames})"
        effect=effects[i] if effects else "zoom_in"
        zoom={"zoom_in":f"1+0.13*{p}","zoom_out":f"1.13-0.13*{p}","pan_left":"1.15","pan_right":"1.15"}.get(effect,"1")
        x={"pan_left":f"(iw-iw/zoom)*(1-{p})","pan_right":f"(iw-iw/zoom)*{p}"}.get(effect,"iw/2-iw/zoom/2")
        vf=f"scale=1080:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1080:(ow-iw)/2:(oh-ih)/2:color=0x120c1c,setsar=1,fps=30,zoompan=z='{zoom}':x='{x}':y='ih/2-ih/zoom/2':d=1:s=1080x1080:fps=30"
        source_length=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(clip)]))
        offset=(i*6.5)%max(0.1,source_length)
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-stream_loop','-1','-ss',f'{offset:.3f}','-i',str(clip),'-t',f'{length:.4f}',
            '-an','-vf',vf,
            '-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(segment))
        segs.append(segment)
    concat=root/'concat.txt'
    concat.write_text(''.join(f"file '{p.name}'\n" for p in segs))
    run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),'-i',str(narration),
        '-vf',f"pad=1080:1920:0:390:color=0x120c1c,ass={ass}",
        '-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-af','loudnorm=I=-16:TP=-1.5:LRA=11',
        '-t',f'{duration:.4f}','-movflags','+faststart',str(output))
    result=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(output)]))
    video=next(s for s in result['streams'] if s['codec_type']=='video')
    if (video['width'],video['height']) != (WIDTH,HEIGHT) or not any(s['codec_type']=='audio' for s in result['streams']):
        raise RuntimeError('Render did not meet output format')
    return float(result['format']['duration'])
