import random, subprocess, pathlib, argparse
from PIL import Image, ImageDraw, ImageFont

p=argparse.ArgumentParser()
p.add_argument('--formato',choices=['short','largo'],default='short')
p.add_argument('--semilla',default='demo')
a=p.parse_args()
r=random.Random(a.semilla)
out=pathlib.Path('salida'); out.mkdir(exist_ok=True)
w,h=(720,1280) if a.formato=='short' else (1280,720)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',54)
def wrap(s,limit=24):
    words=s.split(); lines=['']
    for word in words:
        if len(lines[-1]+' '+word)>limit: lines.append(word)
        else: lines[-1]+=(' ' if lines[-1] else '')+word
    return '\n'.join(lines)
def frame(s,path):
    im=Image.new('RGB',(w,h),(13,24,42)); d=ImageDraw.Draw(im)
    d.multiline_text((w/2,h/2),wrap(s),font=font,anchor='mm',align='center',fill='white',spacing=20)
    im.save(path)
n=1 if a.formato=='short' else 10
parts=[]
for i in range(n):
    x=r.randint(10,90); y=r.randint(2,9)
    for text,sec in [(f'DESAFÍO {i+1}\n¿Cuánto es {x} + {y}?',12 if n==1 else 25),(f'RESPUESTA: {x+y}\n{x} + {y} = {x+y}',5 if n==1 else 10)]:
        path=out/f'f{len(parts)}.png'; frame(text,path); parts.append((path,sec))
with open(out/'frames.txt','w') as f:
    for path,sec in parts: f.write(f"file '{path.resolve()}'\nduration {sec}\n")
    f.write(f"file '{parts[-1][0].resolve()}'\n")
subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(out/'frames.txt'),'-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2','-r','24','-c:v','libx264','-pix_fmt','yuv420p',str(out/'video.mp4')],check=True)
