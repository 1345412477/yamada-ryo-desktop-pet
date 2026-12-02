import os, zipfile, time
base = r"E:\WorkBuddy\2026-11-19-09-50-35\分享版"
folder = "猫耳山田凉桌宠"
zpath = os.path.join(base, folder + "_分享版.zip")
files = ["使用说明.txt", "YamadaPet_猫耳山田凉桌宠.exe"]
t0 = time.time()
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in files:
        z.write(os.path.join(base, folder, f), folder + "/" + f)
print("zip MB", round(os.path.getsize(zpath)/1048576, 2), "sec", round(time.time()-t0, 1))
with zipfile.ZipFile(zpath) as z:
    for i in z.infolist():
        print(i.filename, i.file_size)
    print("bad:", z.testzip())
