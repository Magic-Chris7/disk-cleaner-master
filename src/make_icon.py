# -*- coding: utf-8 -*-
"""生成程序图标 icon.ico：多尺寸独立绘制（16/20/24/32/40/48/64/128/256）。

以前只塞一张 256×256 的 PNG，Windows 任务栏 16px、标题栏 24px 都要靠
缩小那张大图得来，缩出来自然发虚。这里每个尺寸都按目标像素重新画一遍，
小尺寸还会把三根条子放大一点、去掉最淡的一根，保证 16px 下也能看清。
"""

import struct

from PyQt5.QtCore import Qt, QBuffer, QByteArray, QIODevice
from PyQt5.QtGui import QColor, QPixmap, QPainter, QLinearGradient, QImage
from PyQt5.QtWidgets import QApplication

app = QApplication([])

SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def render(size):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)

    k = float(size)
    # 和界面里的 logo 保持一致：满幅圆角方，不留额外留白
    pad = 0.0
    rad = k * 0.22

    g = QLinearGradient(0, pad, k, k - pad)
    g.setColorAt(0.0, QColor("#54A8FF"))
    g.setColorAt(0.55, QColor("#3B82E8"))
    g.setColorAt(1.0, QColor("#2A66C8"))
    p.setBrush(g)
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(pad, pad, k - pad * 2, k - pad * 2, rad, rad)

    # 三根底部对齐、高度递减的白条：小尺寸下比斜向排列更好认
    bw = k * 0.155
    gap = k * 0.088
    x0 = k * 0.175
    base = k * 0.725
    br = max(1.0, k * 0.045)
    for i, (bh, al) in enumerate(((0.44, 255), (0.30, 225), (0.19, 195))):
        p.setBrush(QColor(255, 255, 255, al))
        p.drawRoundedRect(int(round(x0 + i * (bw + gap))), int(round(base - bh * k)),
                          int(round(bw)), int(round(bh * k)), br, br)
    p.end()
    return pm


frames = []
for s in SIZES:
    img = render(s).toImage().convertToFormat(QImage.Format_ARGB32)
    ba = QByteArray()
    b = QBuffer(ba)
    b.open(QIODevice.WriteOnly)
    img.save(b, "PNG")
    b.close()
    frames.append((s, bytes(ba)))

payload = b""
dir_entries = b""
offset = 6 + 16 * len(frames)
for s, data in frames:
    dir_entries += struct.pack(
        "<BBBBHHII",
        0 if s >= 256 else s,     # width（256 记作 0）
        0 if s >= 256 else s,     # height
        0, 0, 1, 32, len(data), offset)
    payload += data
    offset += len(data)

with open("icon.ico", "wb") as f:
    f.write(struct.pack("<HHH", 0, 1, len(frames)))
    f.write(dir_entries)
    f.write(payload)

render(256).save("icon.png", "PNG")
print("icon.ico 生成完成：%d 个尺寸，%d 字节"
      % (len(frames), 6 + 16 * len(frames) + len(payload)))
