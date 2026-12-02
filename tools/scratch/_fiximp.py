src = open('action_fx.py', encoding='utf-8').read()
src = src.replace("from PyQt5.QtCore import QPointF, QPolygonF, QRectF, Qt",
                  "from PyQt5.QtCore import QPointF, QRectF, Qt")
src = src.replace("from PyQt5.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter,",
                  "from PyQt5.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPolygonF,")
open('action_fx.py', 'w', encoding='utf-8').write(src)
print('ok')
