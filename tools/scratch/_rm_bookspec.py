src = open('action_fx.py', encoding='utf-8').read()
i = src.index('# 书：各套立绘里')
j = src.index("BOOK = BOOK_SPEC['stand']")
j = src.index('\n', j) + 1
src = src[:i] + src[j:]
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok lines', len(src.splitlines()))
