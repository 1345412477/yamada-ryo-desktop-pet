from PIL import Image
q = Image.open(r"pet_assets\question_0.png").convert("RGBA")
bg = Image.new("RGB", q.size, (120,140,160))
bg.paste(q, (0,0), q)
bg.crop((280, 0, 640, 240)).resize((720, 480), Image.LANCZOS).save(r"tools\shots\_q_zoom.png")
print("ok")
