from PIL import ImageGrab
im = ImageGrab.grab()
im.save(r"E:\WorkBuddy\2026-11-19-09-50-35\tools\shots\_pack_shot.png")
print(im.size)
