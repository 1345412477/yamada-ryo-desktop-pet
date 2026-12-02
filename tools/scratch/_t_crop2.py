from PIL import Image
im = Image.open(r"tools\shots\_pack_shot.png").convert("RGB")
im.crop((1080, 560, 1440, 940)).save(r"tools\shots\_pack_crop.png")
print("ok")
