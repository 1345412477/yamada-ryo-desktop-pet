import io
p='使用说明.txt'
t=io.open(p,encoding='utf-8').read()
t=t.replace('大小  ：107,504,490 字节（约 102.5 MiB）','大小  ：109,963,305 字节（约 104.9 MiB）')
t=t.replace('c454969a7da9dbf377ec10501f3bf1e5e5780dab6e224e7e6adf85e896a3ac82','4aafde6b88881508159b6e6e3cfdce13996d0c00fce692bd751608ae6751c249')
io.open(p,'w',encoding='utf-8').write(t)
print('doc ok')
