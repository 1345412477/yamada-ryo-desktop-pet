import io
p='使用说明.txt'
t=io.open(p,encoding='utf-8').read()
t=t.replace('大小  ：105,645,214 字节（约 100.8 MiB）','大小  ：107,504,490 字节（约 102.5 MiB）')
t=t.replace('76eafee16cc282b190339c98eb0c18fc5d17dfe5a0658c3593363ddfd18b9dac','c454969a7da9dbf377ec10501f3bf1e5e5780dab6e224e7e6adf85e896a3ac82')
io.open(p,'w',encoding='utf-8').write(t)
print('doc ok')
