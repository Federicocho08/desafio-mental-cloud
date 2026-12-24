import random, subprocess, pathlib, argparse
from PIL import Image, ImageDraw, ImageFont
from huggingface_hub import HfApi, hf_hub_download

p=argparse.ArgumentParser()
p.add_argument('--formato',choices=['short','largo'],default='short')
p.add_argument('--semilla',default='demo')
a=p.parse_args()
r=random.Random(a.semilla)
out=pathlib.Path('salida'); out.mkdir(exist_ok=True)
w,h=(720,1280) if a.formato=='short' else (1280,720)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',54)
# DaveFX medium: CC0 dataset and CC0 base. Pin the verified retraining.
model_repo='rhasspy/piper-voices'
revision='cf910fb'
model='es/es_ES/davefx/medium/es_ES-davefx-medium.onnx'
hf_hub_download(model_repo, model+'.json', revision=revision)
model_path=hf_hub_download(model_repo, model, revision=revision)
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
    for visual,voz,sec in [(f'DESAFÍO {i+1}\n¿Cuánto es {x} + {y}?',f'Desafío {i+1}. ¿Cuánto es {x} más {y}?',12 if n==1 else 25),(f'RESPUESTA: {x+y}\n{x} + {y} = {x+y}',f'La respuesta es {x+y}.',5 if n==1 else 10)]:
        idx=len(parts)
        img=out/f'f{idx}.png'; wav=out/f'voz{idx}.wav'
        frame(visual,img)
        subprocess.run(['python','-m','piper','-m',model_path,'-f',str(wav),'--',voz],check=True)
        parts.append((img,wav,sec))
with open(out/'frames.txt','w') as f:
    for img,wav,sec in parts: f.write(f"file '{img.resolve()}'\nduration {sec}\n")
    f.write(f"file '{parts[-1][0].resolve()}'\n")
subprocess.run(['ffmpeg','-y','-f','concat','-safe','0','-i',str(out/'frames.txt'),'-r','24','-c:v','libx264','-pix_fmt','yuv420p',str(out/'silencio.mp4')],check=True)
args=['ffmpeg','-y']
for img,wav,sec in parts: args+=['-i',str(wav)]
filters=[]
for i,(_,_,sec) in enumerate(parts):
    filters.append(f'[{i}:a]aresample=22050,apad,atrim=duration={sec},asetpts=PTS-STARTPTS[a{i}]')
filters.append(''.join(f'[a{i}]' for i in range(len(parts)))+f'concat=n={len(parts)}:v=0:a=1[aout]')
subprocess.run(args+['-filter_complex',';'.join(filters),'-map','[aout]','-c:a','aac',str(out/'voz.m4a')],check=True)
subprocess.run(['ffmpeg','-y','-i',str(out/'silencio.mp4'),'-i',str(out/'voz.m4a'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','copy','-shortest',str(out/'video.mp4')],check=True)
