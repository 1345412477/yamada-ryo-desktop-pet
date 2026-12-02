from PIL import Image
im = Image.open(r"tools\shots\_notify_preview.png").convert("RGB")
c = im.crop((508, 312, 950, 406))
c = c.resize((c.width * 2, c.height * 2), Image.LANCZOS)
c.save(r"tools\shots\_notify_card.png")
print(c.size)
