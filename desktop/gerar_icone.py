from pathlib import Path
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parent/"mrc.ico"
im=Image.new("RGBA",(256,256),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle((8,8,248,248),radius=48,fill="#101d32",outline="#56e6df",width=9)
pts=[(48,170),(91,76),(129,146),(172,54),(210,166)]
d.line(pts,fill="#56e6df",width=12,joint="curve")
for x,y in pts: d.ellipse((x-12,y-12,x+12,y+12),fill="#b6fff5",outline="#258aaf",width=3)
im.save(p,sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
