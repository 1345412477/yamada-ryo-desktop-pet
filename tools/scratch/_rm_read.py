src = open('action_fx.py', encoding='utf-8').read()
i = src.index('def _fx_read(')
j = src.index('def _fx_music(')
src = src[:i] + src[j:]
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('removed _fx_read, remaining lines', len(src.splitlines()))
