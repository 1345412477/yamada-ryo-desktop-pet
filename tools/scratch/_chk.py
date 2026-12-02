from PIL import Image
back = Image.new("RGB", (1330*2+20, 1773), (60, 72, 92))
for i, f in enumerate(["peek_out/peek_left_alpha.png", "peek_out/peek_right_alpha.png"]):
    im = Image.open(f).convert("RGBA")
    back.paste(im, (i*(1330+20), 0), im)
back.resize((back.width//2, back.height//2), Image.LANCZOS).save("peek_out/_check_dark.png")
print("ok")
