from PIL import Image, ImageDraw
files=[('pet_assets/stand_peek_edge.png','school'),('pet_assets/maid_stand_peek_edge.png','maid'),('pet_assets/stage_stand_peek_edge.png','stage')]
W=88; tiles=[]
for f,n in files:
    im=Image.open(f).convert('RGBA')
    h=max(1, int(round(im.height*(W/float(im.width)))))
    im=im.resize((W,h), Image.LANCZOS); tiles.append((n,im))
H=max(t[1].height for t in tiles)+30
c=Image.new('RGB',(W*3+80, H),(233,238,245)); d=ImageDraw.Draw(c); x=20
for n,im in tiles:
    c.paste(im,(x, H-10-im.height), im); x+=W+30
c=c.resize((c.width*3, c.height*3), Image.LANCZOS); c.save('_w88_cmp.png'); print(c.size)
