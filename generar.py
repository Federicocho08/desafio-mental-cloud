import argparse, json, pathlib, random, subprocess, wave, math, struct
from PIL import Image, ImageDraw, ImageFont
from huggingface_hub import hf_hub_download

p=argparse.ArgumentParser()
p.add_argument('--formato',choices=['short','largo'],default='short')
p.add_argument('--semilla',default='demo')
a=p.parse_args()
r=random.Random(a.semilla)
out=pathlib.Path('salida'); out.mkdir(exist_ok=True)
w,h=(1080,1920) if a.formato=='short' else (1920,1080)
vertical=a.formato=='short'
model='es/es_ES/davefx/medium/es_ES-davefx-medium.onnx'
revision='cf910fb'
hf_hub_download('rhasspy/piper-voices',model+'.json',revision=revision)
model_path=hf_hub_download('rhasspy/piper-voices',model,revision=revision)
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(size): return ImageFont.truetype(font_path,size)
def cmd(args): subprocess.run(args,check=True,stdout=subprocess.DEVNULL)
def center(d,y,s,f,fill='white'):
    d.text((w//2,y),s,font=f,fill=fill,anchor='mm')
def image(path, heading, lines, subtitle, accent, number):
    im=Image.new('RGB',(w,h),(12,20,39)); d=ImageDraw.Draw(im)
    for y in range(h):
        d.line((0,y,w,y),fill=(12,20+int(14*y/h),39+int(20*y/h)))
    cx=w//2; cy=h//2
    margin=90 if vertical else 260
    d.rounded_rectangle((margin,cy-320,w-margin,cy+320),radius=55,fill=(25,40,64),outline=accent,width=4)
    center(d,cy-230,heading,font(42),accent)
    for j,line in enumerate(lines):
        center(d,cy-45+j*105,line,font(85 if vertical else 78))
    center(d,cy+250,subtitle,font(32),(190,205,225))
    center(d,150,'DESAFÍO MENTAL  •  '+str(number),font(38),accent)
    im.save(path)
def music(path,sec):
    rate=22050
    with wave.open(str(path),'wb') as f:
        f.setparams((1,2,rate,0,'NONE','not compressed'))
        buf=bytearray()
        for i in range(int(sec*rate)):
            t=i/rate
            freq=[220,261.63,329.63,261.63][int(t*2)%4]
            v=int(900*math.sin(2*math.pi*freq*t)*max(0,1-(t*2%1)))
            buf.extend(struct.pack('<h',v))
        f.writeframes(buf)
def puzzle(i):
    kind=i%3
    if kind==0:
        x,y,z=r.randint(3,12),r.randint(2,9),r.randint(2,8)
        return (f'{x} + {y} × {z} = ?',x+y*z,f'{y} por {z} más {x}')
    if kind==1:
        x,y,z=r.randint(12,40),r.randint(2,9),r.randint(2,8)
        return (f'({x} + {y}) × {z} = ?',(x+y)*z,f'{x} más {y}, todo por {z}')
    x,y,z=r.randint(4,12),r.randint(2,9),r.randint(2,5)
    return (f'{x*z} ÷ {z} + {y} = ?',x+y,f'{x*z} dividido {z}, más {y}')
n=1 if vertical else 10
segments=[]; history=[]
for i in range(n):
    question,answer,spoken=puzzle(i)
    history.append(dict(pregunta=question,respuesta=answer))
    segments.append(('¿CUÁNTO ES?', [question], 'Tenés 8 segundos para resolverlo',f'Desafío {i+1}. ¿Cuánto es {spoken}?',12 if vertical else 25,i+1,(80,210,255)))
    segments.append(('RESPUESTA CORRECTA',[str(answer),question.replace('?',str(answer))],'¿Acertaste? Dejá tu respuesta en comentarios',f'La respuesta correcta es {answer}. ¿Acertaste?',6 if vertical else 10,i+1,(85,230,165)))
(out/'desafios.json').write_text(json.dumps(history,ensure_ascii=False,indent=2))
parts=[]
for i,(heading,lines,sub,voice,sec,num,accent) in enumerate(segments):
    img=out/f'frame{i}.png'; wav=out/f'voice{i}.wav'; bg=out/f'music{i}.wav'; clip=out/f'clip{i}.mp4'
    image(img,heading,lines,sub,accent,num)
    cmd(['python','-m','piper','-m',model_path,'-f',str(wav),'--',voice])
    music(bg,sec)
    cmd(['ffmpeg','-y','-loop','1','-i',str(img),'-i',str(wav),'-i',str(bg),'-filter_complex',f'[1:a]aresample=22050,apad,atrim=duration={sec}[voice];[2:a]volume=0.25[bg];[voice][bg]amix=inputs=2:duration=first[a]', '-map','0:v','-map','[a]','-t',str(sec),'-r','24','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',str(clip)])
    parts.append(clip)
listing=out/'clips.txt'
listing.write_text(''.join("file '"+str(x.resolve())+"'\n" for x in parts))
cmd(['ffmpeg','-y','-f','concat','-safe','0','-i',str(listing),'-c','copy',str(out/'video.mp4')])
cmd(['ffprobe','-v','error','-show_entries','format=duration:stream=width,height','-of','json',str(out/'video.mp4')])
