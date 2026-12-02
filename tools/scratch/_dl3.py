import urllib.request
from PIL import Image
import numpy as np
urls = {'school':'https://aka.doubaocdn.com/s/AxsG9M5VnM','maid':'https://aka.doubaocdn.com/s/C9DmpVzDg4','stage':'https://aka.doubaocdn.com/s/RxWClnDhvE'}
for n,u in urls.items():
    p='peek_out/n_%s.png'%n
    urllib.request.urlretrieve(u,p)
    im=Image.open(p); print(n, im.mode, im.size)
    a=np.array(im.convert('RGBA'))[:,:,3]
    print('  alpha corner', a[3,3], a[3,-3], 'min', a.min(), 'frac transparent', round(float((a<8).mean()),3))
    if im.mode=='RGB':
        print('  bgcolor', np.array(im)[2,2])
