"""Offline media checks and silent H.264 delivery for the three planetary propulsion films."""
import json

from PIL import Image, ImageDraw, ImageFont

COUNT, FPS, SIZE = 288, 24, (1920,1080)
PREVIEWS = (1,45,81,117,153,189,237,285)
ENCODE = ["-an","-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart"]


def contact(folder):
    sheet=Image.new("RGB",(1288,4*388),(14,22,28))
    pen=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=16)
    for index,frame in enumerate(PREVIEWS):
        x,y=(index%2)*648,(index//2)*388
        with Image.open(folder/"preview"/f"engine_{frame:04d}.png") as image:
            if image.size!=(640,360):
                raise ValueError(f"Wrong dimensions on preview {frame}: {image.size}")
            sheet.paste(image,(x,y))
        pen.text((x+8,y+364),f"Frame {frame:03d}    {(frame-1)/FPS:05.2f} s",fill="#cce6ed",font=font)
    sheet.save(folder/"contact.png")


def check_png(path,size):
    with Image.open(path) as image:
        if image.format!="PNG" or image.size!=size:
            raise ValueError(f"Invalid frame {path}")
        image.verify()


def validate_frames(folder, size=SIZE):
    files=[folder/"frames"/f"engine_{i:04d}.png" for i in range(1,COUNT+1)]
    for path in files:
        check_png(path,size)
    # The user judges artistic merit. Only reject a wholly static sampled sequence.
    samples={}
    for index in (*PREVIEWS,COUNT):
        with Image.open(files[index-1]) as image:
            samples[index]=image.convert("RGB").resize((64,36)).tobytes()
    if len(set(samples.values()))==1:
        raise ValueError("All sampled animation frames are identical")


def probe(path,size,execute):
    out=path.with_suffix(".probe.json")
    execute(path.parent,"probe",["ffprobe","-v","error","-count_frames","-show_streams",
                                 "-of","json","-o",out,path],240)
    streams=json.loads(out.read_bytes())["streams"]
    if len(streams)!=1:
        raise ValueError("Expected exactly one silent video stream")
    v=streams[0]
    if (v.get("codec_name")!="h264" or (v["width"],v["height"])!=size or
        int(v["nb_read_frames"])!=COUNT or v["avg_frame_rate"]!=f"{FPS}/1" or
        abs(float(v["duration"])-COUNT/FPS)>.001):
        raise ValueError("Video dimensions, frame count, frame rate or duration mismatch")


def encode(folder,execute,size=SIZE):
    validate_frames(folder,size)
    out=folder/"engine.mp4"
    cmd=["ffmpeg","-v","error","-y","-xerror","-framerate",str(FPS),"-start_number","1",
         "-i","frames/engine_%04d.png","-frames:v",str(COUNT),*ENCODE,out]
    execute(folder,"encode",cmd,1800)
    probe(out,size,execute)


def compare(folder,execute):
    inputs=[part for arm in "ABC" for part in ("-i",folder/arm/"engine.mp4")]
    graph="".join(f"[{i}:v]scale=960:540[v{i}];" for i in range(3))+"[v0][v1][v2]hstack=inputs=3[v]"
    out=folder/"comparison.mp4"
    execute(folder,"compare",["ffmpeg","-v","error","-y","-xerror",*inputs,
                              "-filter_complex",graph,"-map","[v]",*ENCODE,out],1800)
    probe(out,(2880,540),execute)
    links="".join(f'<div><b>{label}</b><a href="{arm}/engine.mp4">单组动画</a> <a href="{arm}/contact.png">分镜</a>'
                  f'<a href="{arm}/engine.blend" download="{arm}-engine.blend">Blender 工程</a></div>'
                  for arm,label in zip("ABC",("A · Codex","B · Codex 原生协作","C · Codex + Qwen4")))
    (folder/"index.html").write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>冰封星球 · 三组同步对照</title>
<style>body{margin:4vw 2vw;background:#0e141c;color:#eee;font:16px system-ui}
video{width:100%}main{display:grid;grid-template-columns:repeat(3,1fr);text-align:center}
a{color:#83d5ef;margin:0 0.6em}b{display:block;margin:1em 0}</style>
<h1>冰封星球 · 行星推进工程</h1><p>三组同步对照　　12 秒 · 24 fps　　单组原片 1920 × 1080</p>
<video controls muted loop src="comparison.mp4"></video><main>"""+links+"</main></html>",encoding="utf8")
