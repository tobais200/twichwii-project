# Genera el cursor clasico de mano de la Wii (guante blanco, borde oscuro, brillo celeste, "1" en la palma)
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import sys, math
W,H=40,48; S=8
HX,HY=14,3          # hotspot = punta del indice (px del sprite)

def shape(draw,fill=255):
    d=draw
    # coordenadas en px del sprite (se multiplican por S)
    def P(pts): return [(x*S,y*S) for x,y in pts]
    def C(cx,cy,r): d.ellipse([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],fill=fill)
    def E(x0,y0,x1,y1): d.ellipse([x0*S,y0*S,x1*S,y1*S],fill=fill)
    def RR(x0,y0,x1,y1,r): d.rounded_rectangle([x0*S,y0*S,x1*S,y1*S],radius=r*S,fill=fill)
    # indice (capsula levemente inclinada a la izquierda)
    d.polygon(P([(10.6,6),(17.4,6),(18.6,24),(11.6,24)]),fill=fill)
    C(14,6.2,3.4)
    # palma / puño
    RR(10.5,21,32,40,4)
    # nudillos de los otros tres dedos
    C(21.6,23.2,3.4); C(26.4,24,3.3); C(30.2,26,3.1)
    # pulgar a la izquierda
    d.polygon(P([(10.8,26),(6.6,29),(7.4,36),(12,36)]),fill=fill)
    E(5.0,26.2,11.6,34.8); E(7.0,31,13,38)
    # puño de guante (puno)
    RR(12,38.5,30.5,44.5,1.6)

def mask(f):
    im=Image.new('L',(W*S,H*S),0); f(ImageDraw.Draw(im)); return im
body=mask(shape)
def dil(m,px):
    k=int(px*S)*2+1
    return m.filter(ImageFilter.MaxFilter(k if k%2 else k+1))
outline=dil(body,1.1)          # borde oscuro
glow=dil(body,2.2)             # aro celeste
# la dilatacion cuadrada de MaxFilter es angulosa: redondear con un blur + umbral
def smooth(m,r=0.5): return m.filter(ImageFilter.GaussianBlur(r*S)).point(lambda v:255 if v>110 else 0)
outline=smooth(outline); glow=smooth(glow)

canvas=Image.new('RGBA',(W*S,H*S),(0,0,0,0))
# sombra suave
sh=glow.filter(ImageFilter.GaussianBlur(1.6*S)).point(lambda v:int(v*0.45))
shadow=Image.new('RGBA',canvas.size,(0,0,0,0)); shadow.putalpha(sh.transform(sh.size,Image.AFFINE,(1,0,-int(1.5*S),0,1,-int(2.2*S))))
canvas=Image.alpha_composite(canvas,shadow)
def layer(m,color):
    l=Image.new('RGBA',canvas.size,color); l.putalpha(m); return l
canvas=Image.alpha_composite(canvas,layer(glow,(0x38,0xB6,0xFF,255)))
canvas=Image.alpha_composite(canvas,layer(outline,(0x22,0x2A,0x36,255)))
# relleno blanco con ligero degradado
fill=Image.new('RGBA',canvas.size,(255,255,255,255))
grad=Image.new('RGBA',canvas.size)
gd=ImageDraw.Draw(grad)
for y in range(H*S):
    t=y/(H*S); c=int(255-28*max(0,(t-0.45))/0.55)
    gd.line([(0,y),(W*S,y)],fill=(c,c,min(255,c+4),255))
fillimg=Image.composite(grad,Image.new('RGBA',canvas.size,(0,0,0,0)),body)
canvas=Image.alpha_composite(canvas,fillimg)
# detalles internos (lineas de dedos, pulgar, puño) en gris azulado
dr=ImageDraw.Draw(canvas)
LC=(0x7A,0x86,0x98,255)
def ln(pts,w=0.8): dr.line([(x*S,y*S) for x,y in pts],fill=LC,width=int(w*S),joint='curve')
ln([(18.4,22),(18.6,29)])           # indice | dedo 2
ln([(24.0,25),(24.0,29.5)]);ln([(28.5,26.8),(28.6,30)])
ln([(11.6,30),(14.6,34.4),(18.4,35)],0.8)   # pulgar
# cuff
dr.line([(12.2*S,38.6*S),(30.4*S,38.6*S)],fill=(0x38,0xB6,0xFF,255),width=int(1.1*S))
# "1" en la palma
try: f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(9.5*S))
except Exception as e: print(e); f=ImageFont.load_default()
dr.text((24.4*S,34.2*S),"1",font=f,fill=(0x00,0x8C,0xE6,255),anchor='mm')
out=canvas.resize((W,H),Image.LANCZOS)
out.save('cursor.png')
# vista previa
def prev(bg,name,scale=6):
    im=Image.new('RGBA',(W,H),bg); im=Image.alpha_composite(im,out); return im.resize((W*scale,H*scale),Image.NEAREST)
sheet=Image.new('RGBA',(W*6*4+50,H*6+20),(40,40,40,255))
for i,bg in enumerate([(0x0e,0x0e,0x10,255),(0x18,0x14,0x2a,255),(0xEE,0xEE,0xEE,255),(0x53,0xFC,0x18,255)]):
    sheet.paste(prev(bg,''),(10+i*(W*6+10),10))
sheet.convert('RGB').save('preview-zoom.png')
# C array (ARGB, premultiplicado no)
px=out.load()
with open('cursor_wii.c','w') as f:
    f.write('/* Cursor clasico de mano de la Wii (guante blanco, borde oscuro, aro celeste, "1" de jugador 1).\n   Generado con tools/gen_cursor.py: %dx%d ARGB8888, punto activo (punta del indice) en (%d,%d). */\n'%(W,H,HX,HY))
    f.write('#include <gctypes.h>\nconst int cursor_wii_w = %d, cursor_wii_h = %d, cursor_wii_hx = %d, cursor_wii_hy = %d;\n'%(W,H,HX,HY))
    f.write('const u32 cursor_wii_argb[%d*%d] = {\n'%(W,H))
    for y in range(H):
        f.write('    '+','.join('0x%02X%02X%02X%02X'%(px[x,y][3],px[x,y][0],px[x,y][1],px[x,y][2]) for x in range(W))+',\n')
    f.write('};\n')
