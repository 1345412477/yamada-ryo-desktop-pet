import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage, QPainter, QColor
from PyQt5.QtCore import QRectF
import action_fx, numpy as np
from PIL import Image
app = QApplication(sys.argv)
im = QImage(200, 283, QImage.Format_ARGB32); im.fill(QColor("#CFD8E6"))
p = QPainter(im)
action_fx.peek_spark(p, 0.18, 1.0, QRectF(0, 143, 104, 138), 'left')
p.end()
im.save("_spark_test.png")
print("ok", im.width())
