# -*- coding: utf-8 -*-
"""
磁盘清理大师 · 图形界面
兼容 Windows 7 SP1 / 8 / 8.1 / 10 / 11（Qt 5.15，纯本地，无联网）
"""

import os
import re
import sys
import time
import json
import math
import html as htmlmod
import ctypes

from PyQt5.QtCore import (Qt, QThread, pyqtSignal, QSize, QTimer, QPropertyAnimation,
                          QEasingCurve, QRectF, QRect, QPoint, QPointF, QVariantAnimation,
                          QUrl, QEvent)
from PyQt5.QtGui import (QColor, QFont, QIcon, QPixmap, QPainter, QPen, QBrush,
                         QFontDatabase, QFontMetrics, QPainterPath, QPalette,
                         QLinearGradient, QRadialGradient, QGuiApplication,
                         QDesktopServices, QKeySequence)
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QFrame, QStackedWidget, QTableWidget,
                             QTableWidgetItem, QHeaderView, QAbstractItemView, QProgressBar,
                             QCheckBox, QMessageBox, QTreeWidget, QTreeWidgetItem,
                             QScrollArea, QSizePolicy, QTextBrowser,
                             QMenu, QGridLayout, QLayout, QDialog, QToolTip,
                             QGraphicsOpacityEffect, QStyle, QProxyStyle, QStyleFactory,
                             QSpinBox)

import engine
import i18n
from engine import fmt_size, fmt_num

APP_NAME = "磁盘清理大师"
APP_VER = "3.4"
APP_AUTHOR = "Magic_Chris"
GITHUB_URL = "https://github.com/Magic-Chris7/disk-cleaner-master"
T_START = time.time()
TB_H = 36                     # 自绘标题栏高度
# 完整界面的目标尺寸：约 1K（1080p 屏上铺满，更高的屏也不会大得离谱）
FULL_W, FULL_H = 1440, 900

# ---------------- 配色 ----------------
C_BG = "#0E1116"
C_BG2 = "#131820"
C_CARD = "#171D25"
C_LINE = "#242C36"
C_FG = "#E6EBF2"
C_DIM = "#8A97A8"
C_MUT = "#5D6B7C"
C_ACC = "#4C8DFF"
C_T1 = "#35C08A"
C_T2 = "#E9B44C"
C_T3 = "#E0605E"

# 界面字体：HarmonyOS Sans SC（字形圆润，中英数字同一套风格）
# 打包在 exe 里，系统没装也能用；加载失败再退回雅黑。
UI_FONT_FILE = "fonts/HarmonyOS_Sans_SC_Regular.ttf"
UI_FONT_NAME = "HarmonyOS Sans SC"
UI_FONT_STACK = '"HarmonyOS Sans SC","Microsoft YaHei UI","Microsoft YaHei","Segoe UI"'
UI_FAMILY = UI_FONT_NAME        # 运行时由 load_ui_font() 改成真实族名
RAD = 14                        # 卡片圆角，QSS 与自绘两边要一致

QSS = """
* { outline: none; }
QWidget { color: %(fg)s; font-family: %(font)s; font-size: 13.5px; }
QMainWindow { background: %(bg)s; }
QWidget#shell { background: %(bg)s; border: 1px solid #26303D; border-radius: 15px; }
QWidget#root { background: transparent; }
QDialog, QMessageBox { background: %(bg)s; }

/* 自绘标题栏：黑色，只有最小化和关闭 */
QWidget#titlebar { background: #0A0D12; border-top-left-radius: 14px;
                   border-top-right-radius: 14px; }
QLabel#tbTitle { color: #C6D2E1; font-size: 12.5px; font-weight: 500; }
QLabel#tbVer { color: %(acc)s; font-size: 9.5px; font-weight: 500; padding: 0px 6px;
               border: 1px solid #2C4A70; border-radius: 7px; background: #16233A; }
QLabel#tbAuthor { color: #718096; font-size: 11px; }
QPushButton#winbtn, QPushButton#winbtnClose { background: transparent; border: none;
               color: %(dim)s; border-radius: 8px; padding: 0; font-size: 12px; }
QPushButton#winbtn:hover { background: #1E2733; color: %(fg)s; }
QPushButton#winbtnClose:hover { background: #C0453F; color: #FFFFFF; }
QPushButton#winbtn:pressed, QPushButton#winbtnClose:pressed { background: #151B23; }
QMessageBox QLabel { color: %(fg)s; }
QFrame#card { background: %(card)s; border: 1px solid %(line)s; border-radius: 14px; }
QFrame#card:hover { border-color: #324054; background: #182029; }
QLabel#h1 { font-size: 19px; font-weight: 500; color: %(fg)s; }
QLabel#sub { color: %(mut)s; font-size: 12px; }
QLabel#cardK { color: %(dim)s; font-size: 11.5px; }
QLabel#cardV { font-size: 22px; font-weight: 500; }
QLabel#sectT { font-size: 13.5px; font-weight: 500; color: %(fg)s; }
QLabel#dim { color: %(dim)s; font-size: 12px; }
QLabel#badge { color: %(dim)s; font-size: 11px; padding: 2px 9px; border: 1px solid %(line)s;
               border-radius: 10px; background: %(bg2)s; }

QPushButton { background: %(bg2)s; border: 1px solid %(line)s; border-radius: 11px;
              padding: 7px 15px; color: %(fg)s; font-size: 13px; }
QPushButton:hover { background: #1D242E; border-color: #313C4A; }
QPushButton:pressed { background: #161C24; }
QPushButton:disabled { color: %(mut)s; border-color: #1E252E; }
QPushButton#primary { background: %(acc)s; border: 1px solid %(acc)s; color: #FFFFFF; font-weight: 500; }
QPushButton#primary:hover { background: #5D99FF; }
QPushButton#primary:pressed { background: #3D7BE8; }
QPushButton#primary:disabled { background: #2A3441; border-color: #2A3441; color: %(mut)s; }
QPushButton#danger { background: transparent; border: 1px solid #5A3138; color: %(t3)s; }
QPushButton#danger:hover { background: #2A1B1E; }

QTableWidget { background: transparent; border: none; gridline-color: transparent;
               selection-background-color: #1E2A3A; selection-color: %(fg)s; }
QTableWidget::item { padding: 8px 7px; border-bottom: 1px solid #1D242D; }
QTableWidget::item:hover { background: #171F29; }
QHeaderView::section { background: %(bg2)s; color: %(dim)s; border: none;
                       border-bottom: 1px solid %(line)s; padding: 9px 7px;
                       font-size: 11.5px; font-weight: 500; }
QTableCornerButton::section { background: %(bg2)s; border: none; }
QHeaderView { background: %(bg2)s; }
QTreeView QHeaderView::section { padding: 9px 7px; }

QTreeWidget { background: transparent; border: none; }
QTreeWidget::item { padding: 6px 3px; border-bottom: 1px solid #1B222B; }
QTreeWidget::item:hover { background: #171F29; }
QTreeWidget::item:selected { background: #1E2A3A; }
QHeaderView::section:first { border-top-left-radius: 9px; }

QProgressBar { background: #1A212A; border: none; border-radius: 5px; height: 8px; text-align: center; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                     stop:0 #6FA8FF, stop:1 #7E7BFF); border-radius: 5px; }

QCheckBox { color: %(dim)s; font-size: 12px; spacing: 8px; }
QSpinBox { background: #111821; border: 1px solid #2A3542; border-radius: 8px;
           padding: 3px 8px; color: %(fg)s; font-size: 12px; min-height: 24px; }
QSpinBox:focus { border-color: %(acc)s; }
QSpinBox::up-button, QSpinBox::down-button { width: 16px; background: #1B2430; border: none; }
QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: #253244; }
QPushButton#keybtn { background: #111821; border: 1px solid #2A3542; border-radius: 8px;
                     padding: 3px 10px; color: %(fg)s; font-size: 12px; min-height: 24px; }
QPushButton#keybtn:hover { border-color: %(acc)s; }


QScrollBar:vertical { background: transparent; width: 11px; margin: 0; }
QScrollBar::handle:vertical { background: #2C3746; border-radius: 5.5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #3A4A60; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 11px; }
QScrollBar::handle:horizontal { background: #2C3746; border-radius: 5.5px; min-width: 30px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QTextBrowser { background: transparent; border: none; }
QScrollArea { background: transparent; border: none; }
QMenu { background: %(card)s; border: 1px solid %(line)s; border-radius: 12px; padding: 6px; }
QMenu::item { padding: 8px 22px; border-radius: 8px; }
QMenu::item:selected { background: #22303F; }
QMenu::item:disabled { color: %(mut)s; }
QMenu::separator { height: 1px; background: %(line)s; margin: 5px 8px; }
QToolTip { background: %(card)s; color: %(fg)s; border: 1px solid %(line)s; padding: 6px 10px;
           border-radius: 9px; font-size: 12px; }

QLabel#miniKey { color: %(mut)s; font-size: 10.5px; }
QLabel#miniVal { color: %(fg)s; font-size: 15px; font-weight: 500; }
QLabel#miniFoot { color: %(mut)s; font-size: 10.5px; }
QLabel#miniStat { color: %(dim)s; font-size: 11.5px; }
QPushButton#ghost { background: transparent; border: 1px solid %(line)s; border-radius: 10px;
                    color: %(dim)s; padding: 3px 11px; font-size: 11px; }
QPushButton#ghost:hover { background: #1D242E; color: %(fg)s; border-color: #313C4A; }
QPushButton#drive { background: %(card)s; border: 1px solid %(line)s; border-radius: 11px;
                    color: %(fg)s; padding: 5px 12px; font-size: 12px; font-weight: 500; }
QPushButton#drive:hover { border-color: %(acc)s; background: #1B2230; }
QPushButton#drive:disabled { color: %(mut)s; border-color: #1E252E; }
QProgressBar#thin { background: #1A212A; border: none; border-radius: 3px; }
QProgressBar#thin::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                          stop:0 #6FA8FF, stop:1 #7E7BFF); border-radius: 3px; }
""" % dict(bg=C_BG, bg2=C_BG2, card=C_CARD, line=C_LINE, fg=C_FG, dim=C_DIM,
           mut=C_MUT, acc=C_ACC, t1=C_T1, t2=C_T2, t3=C_T3, font="@FONT@")


# ======================================================================
#  内存管理设置 / 全局快捷键 / 外部链接
# ======================================================================
MEM_CFG_DEFAULT = {
    "auto_pct_on": True,
    "auto_pct": 90,
    "auto_interval_on": True,
    "auto_interval_min": 15,
    "hotkey_on": False,
    "hotkey": "Ctrl+F1",
}
WM_HOTKEY = 0x0312
HOTKEY_ID = 0x4D43
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000


class _MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint),
        ("wParam", ctypes.c_size_t),
        ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]


def mem_cfg_path():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "DiskCleanMaster", "settings.json")


def open_github():
    try:
        QDesktopServices.openUrl(QUrl(GITHUB_URL))
    except Exception:
        pass


def parse_hotkey(qs):
    """把 QKeySequence 转成 RegisterHotKey 的 (modifiers, vk)；不支持返回 None。"""
    try:
        if qs.isEmpty():
            return None
        combo = int(qs[0])
        mods = 0
        if combo & 0x02000000:
            mods |= MOD_SHIFT
        if combo & 0x04000000:
            mods |= MOD_CONTROL
        if combo & 0x08000000:
            mods |= MOD_ALT
        if combo & 0x10000000:
            mods |= MOD_WIN
        key = combo & 0x01FFFFFF
        vk = 0
        if 0x41 <= key <= 0x5A or 0x30 <= key <= 0x39:
            vk = key
        elif int(Qt.Key_F1) <= key <= int(Qt.Key_F24):
            vk = 0x70 + (key - int(Qt.Key_F1))  # F1..F24
        else:
            special = {
                int(Qt.Key_Space): 0x20,
                int(Qt.Key_Home): 0x24,
                int(Qt.Key_End): 0x23,
                int(Qt.Key_Insert): 0x2D,
                int(Qt.Key_Delete): 0x2E,
                int(Qt.Key_PageUp): 0x21,
                int(Qt.Key_PageDown): 0x22,
                int(Qt.Key_Left): 0x25,
                int(Qt.Key_Up): 0x26,
                int(Qt.Key_Right): 0x27,
                int(Qt.Key_Down): 0x28,
                int(Qt.Key_Tab): 0x09,
                int(Qt.Key_Backspace): 0x08,
                int(Qt.Key_Pause): 0x13,
                int(Qt.Key_Print): 0x2C,
            }
            vk = special.get(key, 0)
        if not vk:
            return None
        return (mods | MOD_NOREPEAT), vk
    except Exception:
        return None


# ======================================================================
#  勾选框自绘：圆角方块 + 白色对勾（QSS 只能填纯色块，画不出勾）
# ======================================================================
class DarkStyle(QProxyStyle):
    BOX_ON = QColor(C_ACC)
    BOX_OFF = QColor("#131A22")
    LINE = QColor("#33404F")
    LINE_HOVER = QColor("#4C8DFF")

    def drawPrimitive(self, el, opt, p, w=None):
        if el == QStyle.PE_IndicatorCheckBox:
            self._check(opt, p, True)
            return
        if el == QStyle.PE_IndicatorItemViewItemCheck:
            self._check(opt, p, False)
            return
        if el == QStyle.PE_IndicatorMenuCheckMark:
            self._tick(QRectF(opt.rect), p, QColor(C_ACC), 1.9)
            return
        super().drawPrimitive(el, opt, p, w)

    def pixelMetric(self, m, opt=None, w=None):
        if m in (QStyle.PM_IndicatorWidth, QStyle.PM_IndicatorHeight):
            return 16
        return super().pixelMetric(m, opt, w)

    def _check(self, opt, p, has_hover):
        st = opt.state
        on = bool(st & QStyle.State_On)
        partial = bool(st & QStyle.State_NoChange)
        en = bool(st & QStyle.State_Enabled)
        hov = bool(st & QStyle.State_MouseOver) if has_hover else False

        r = QRectF(opt.rect)
        size = min(17.0, r.width() - 1, r.height() - 1)
        if size < 6:
            size = min(r.width(), r.height())
        box = QRectF(r.center().x() - size / 2.0, r.center().y() - size / 2.0, size, size)
        rad = max(3.0, size * 0.3)

        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        inner = box.adjusted(0.6, 0.6, -0.6, -0.6)
        if on or partial:
            p.setPen(Qt.NoPen)
            p.setBrush(self.BOX_ON if en else QColor("#2B3A4C"))
            p.drawRoundedRect(inner, rad, rad)
            p.setPen(QPen(QColor(255, 255, 255, 255 if en else 140),
                          max(1.5, size * 0.13), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            if partial:
                y = inner.center().y()
                p.drawLine(QPointF(inner.left() + size * 0.28, y),
                           QPointF(inner.right() - size * 0.28, y))
            else:
                self._tick(inner, p, QColor(255, 255, 255, 255 if en else 140),
                           max(1.5, size * 0.13))
        else:
            p.setPen(QPen(self.LINE_HOVER if (hov and en) else self.LINE, 1.0))
            p.setBrush(self.BOX_OFF)
            p.drawRoundedRect(inner, rad, rad)
        p.restore()

    @staticmethod
    def _tick(box, p, color, width):
        size = min(box.width(), box.height())
        path = QPainterPath()
        path.moveTo(box.left() + size * 0.26, box.top() + size * 0.53)
        path.lineTo(box.left() + size * 0.44, box.top() + size * 0.70)
        path.lineTo(box.left() + size * 0.75, box.top() + size * 0.31)
        p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)


# ======================================================================
#  资源 / Logo
# ======================================================================
def res_path(name):
    """打包后（onefile）资源在 _MEIPASS，源码运行时在本文件同级目录。"""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)


def load_ui_font():
    """注册随包的圆体（HarmonyOS Sans SC），失败就退回系统雅黑。

    选它是因为笔画端点圆、字形松，中英数字是同一套设计；字重只用 Regular，
    层次靠字号和颜色拉，不再靠加粗 —— 粗体在深色底上会发闷、边缘也容易糊。
    """
    global UI_FAMILY
    fam = ""
    try:
        p = res_path(UI_FONT_FILE)
        if os.path.exists(p):
            fid = QFontDatabase.addApplicationFont(p)
            if fid >= 0:
                fams = QFontDatabase.applicationFontFamilies(fid)
                if fams:
                    fam = fams[0]
    except Exception:
        fam = ""
    if not fam:
        try:
            have = set(QFontDatabase().families())
        except Exception:
            have = set()
        for cand in ("HarmonyOS Sans SC", "HarmonyOS Sans", "MiSans",
                     "OPPO Sans", "Microsoft YaHei UI"):
            if cand in have:
                fam = cand
                break
    UI_FAMILY = fam or "Microsoft YaHei UI"
    return UI_FAMILY


def ui_font(px, weight=None, family=None):
    """统一出口：圆体 + 关掉 hinting（笔画不被打成台阶，边缘更圆滑）。"""
    f = QFont(family or UI_FAMILY)
    f.setPixelSize(max(1, int(round(px))))
    if weight is not None:
        f.setWeight(weight)
    f.setStyleStrategy(QFont.PreferAntialias)
    try:
        f.setHintingPreference(QFont.PreferNoHinting)
    except Exception:
        pass
    return f


_LOGO_CACHE = {}


def ui_dpr():
    """当前界面的缩放比（125% -> 1.25）。高分屏上必须按物理像素画，否则必糊。"""
    try:
        w = QApplication.activeWindow()
        if w is not None:
            d = float(w.devicePixelRatioF())
            if d > 0:
                return d
    except Exception:
        pass
    try:
        s = QApplication.primaryScreen()
        if s is not None:
            d = float(s.devicePixelRatio())
            if d > 0:
                return d
    except Exception:
        pass
    return 1.0


def logo_pixmap(size):
    """程序 Logo：优先读打包进去的 icon.ico，读不到时退回同款矢量绘制。

    关键点：按「逻辑尺寸 × 屏幕缩放比」的物理像素来画，再
    setDevicePixelRatio 还原逻辑尺寸。以前固定画 17×17 物理像素，
    在 150% / 200% 缩放下被系统拉伸，所以怎么调都是糊的。
    """
    dpr = ui_dpr()
    key = (int(size), round(dpr, 2))
    if key in _LOGO_CACHE:
        return _LOGO_CACHE[key]

    logical = int(size)
    phys = max(int(round(logical * dpr)), logical)

    pm = None
    # 小尺寸直接用矢量绘制，避免 256px 图标缩放后发虚
    if phys > 64:
        for nm in ("icon.ico", "icon.png"):
            p = res_path(nm)
            try:
                if os.path.exists(p):
                    ic = QIcon(p)
                    if not ic.isNull():
                        q = ic.pixmap(QSize(phys, phys))
                        if q is not None and not q.isNull():
                            pm = q
                            break
            except Exception:
                pass

    if pm is None:
        pm = QPixmap(phys, phys)
        pm.fill(Qt.transparent)
        pt = QPainter(pm)
        pt.setRenderHint(QPainter.Antialiasing)
        pt.setRenderHint(QPainter.SmoothPixmapTransform)
        k = float(phys)
        g = QLinearGradient(0, 0, k, k)
        g.setColorAt(0, QColor("#4EA1FF"))
        g.setColorAt(1, QColor("#2B6FD0"))
        pt.setBrush(QBrush(g))
        pt.setPen(Qt.NoPen)
        r = k * 0.22
        pt.drawRoundedRect(QRectF(0, 0, k, k), r, r)
        # 三根底部对齐、高度递减的白条：小尺寸下比斜向排列更好认
        bw = k * 0.155
        gap = k * 0.088
        x0 = k * 0.175
        base = k * 0.725
        for i, (bh, al) in enumerate(((0.44, 255), (0.30, 225), (0.19, 195))):
            pt.setBrush(QColor(255, 255, 255, al))
            pt.drawRoundedRect(QRectF(x0 + i * (bw + gap), base - bh * k, bw, bh * k),
                               k * 0.045, k * 0.045)
        pt.end()

    try:
        pm.setDevicePixelRatio(dpr)
    except Exception:
        pass
    _LOGO_CACHE[key] = pm
    return pm


# ======================================================================
#  轻量动画（纯本地、无配置文件、无可调节参数）
# ======================================================================
def fade_in(widget, ms=200, delay=0, start=0.15):
    """淡入一个控件；动画结束后立刻摘掉 effect，避免拖慢表格重绘。"""
    if widget is None:
        return

    def run():
        try:
            # 疯狂切换时同一个控件可能被反复触发：先清掉上一次的动画与 effect，
            # 保证任何时刻每个页面只有一个淡入在跑，避免多层 effect 拖慢整页重绘。
            prev = getattr(widget, "_fade_anim", None)
            if prev is not None:
                try:
                    prev.stop()
                except Exception:
                    pass
                try:
                    if widget.graphicsEffect() is not None:
                        widget.setGraphicsEffect(None)
                except Exception:
                    pass
            eff = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(eff)
            a = QPropertyAnimation(eff, b"opacity", widget)
            a.setDuration(max(60, int(ms)))
            a.setStartValue(float(start))
            a.setEndValue(1.0)
            a.setEasingCurve(QEasingCurve.OutCubic)

            def done():
                try:
                    if widget.graphicsEffect() is eff:
                        widget.setGraphicsEffect(None)
                except Exception:
                    pass

            a.finished.connect(done)
            widget._fade_anim = a
            a.start(QPropertyAnimation.DeleteWhenStopped)
        except Exception:
            pass

    try:
        if delay > 0:
            QTimer.singleShot(int(delay), run)
        else:
            run()
    except Exception:
        pass


def _mixc(a, b, t):
    """两个颜色按 t 插值（含 alpha），用来做渐变过渡。"""
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t),
                  int(a.alpha() + (b.alpha() - a.alpha()) * t))


def grad_light(col, k=126):
    """同色系浅一档：渐变上沿用它，字看起来像从上方打了光。"""
    return QColor(col).lighter(k)


def chunk_qss(col, radius=5, h=8):
    """QProgressBar 的圆头渐变块样式（左浅右深，比纯色有质感）。"""
    c1 = grad_light(col, 116).name()
    c2 = QColor(col).name()
    return ("QProgressBar{background:#1A212A;border:none;border-radius:%dpx;height:%dpx;}"
            "QProgressBar::chunk{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 %s,stop:1 %s);border-radius:%dpx;}" % (radius, h, c1, c2, radius))


def _pal(bg, bgh, bgp, bd, bdh, bdp, fg, fgh, r=10,
         bg2=None, bgh2=None, bgp2=None):
    """bg2 / bgh2 / bgp2 给了就画斜向渐变，否则是纯色。"""
    return dict(bg=QColor(bg), bgh=QColor(bgh), bgp=QColor(bgp),
                bd=QColor(bd), bdh=QColor(bdh), bdp=QColor(bdp),
                fg=QColor(fg), fgh=QColor(fgh), r=r,
                bg2=QColor(bg2) if bg2 else None,
                bgh2=QColor(bgh2) if bgh2 else None,
                bgp2=QColor(bgp2) if bgp2 else None)


# 按钮配色：普通 / 悬停 / 按下 三档 + 可选渐变，全部自己绘制
_BST = {
    "": _pal("#131820", "#1C242F", "#151B23", "#242C36", "#343F4F", "#28323E",
             "#E6EBF2", "#FFFFFF"),
    # 重新扫描：蓝
    "primary": _pal("#4C8DFF", "#62A0FF", "#3E7BEA", "#4C8DFF", "#7CB2FF", "#3E7BEA",
                    "#FFFFFF", "#FFFFFF", 10,
                    "#3E76E8", "#4C8DFF", "#3366D8"),
    # 一键清理：绿
    "clean": _pal("#2FA97A", "#3CC08C", "#238A61", "#2FA97A", "#4CD3A0", "#238A61",
                  "#FFFFFF", "#FFFFFF", 10,
                  "#1F8A63", "#2FA97A", "#1B7654"),
    # 清理内存：紫
    "mem": _pal("#7B6BFF", "#9285FF", "#6553E6", "#7B6BFF", "#A79DFF", "#6553E6",
                "#FFFFFF", "#FFFFFF", 10,
                "#6250E8", "#7B6BFF", "#5443D0"),
    # 导出报告：红，和扫描蓝 / 清理绿 / 内存紫区分开
    "report": _pal("#E1544C", "#EE665D", "#C43F37", "#E1544C", "#F4796F", "#C43F37",
                   "#FFFFFF", "#FFFFFF", 10,
                   "#C33E36", "#E1544C", "#AA322B"),
    "danger": _pal("transparent", "#2B1A1D", "#241518", "#5A3138", "#7B434C", "#4A282E",
                   "#E0605E", "#F0807E"),
    "ghost": _pal("transparent", "#1C232D", "#171D26", "#242C36", "#333F4E", "#2A333F",
                  "#8A97A8", "#E6EBF2"),
    "drive": _pal("#171D25", "#1B2230", "#151B22", "#242C36", "#4C8DFF", "#3F7CE6",
                  "#E6EBF2", "#FFFFFF"),
    "winbtn": _pal("transparent", "#1E2733", "#151B23", "transparent", "transparent",
                   "transparent", "#8A97A8", "#E6EBF2", 6),
    "winbtnClose": _pal("transparent", "#C0453F", "#A83A35", "transparent", "transparent",
                        "transparent", "#8A97A8", "#FFFFFF", 6),
}


# ======================================================================
#  自绘按钮：圆角纯色 + 悬停渐变 + 按下回弹 + 点击水波
# ======================================================================
class AnimButton(QPushButton):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self._hov = 0.0
        self._pre = 0.0
        self._rip = 1.0
        self._rip_at = QPointF(0, 0)
        self._rip_max = 1.0
        self._anims = {}

    # ---- 内部 ----
    def _palette(self):
        return _BST.get(self.objectName(), _BST[""])

    def _to(self, attr, target, ms, ease=QEasingCurve.OutCubic):
        key = "_" + attr
        old = self._anims.get(attr)
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        cur = float(getattr(self, key))
        if abs(cur - target) < 0.004:
            setattr(self, key, float(target))
            self.update()
            return
        a = QVariantAnimation(self)
        a.setStartValue(cur)
        a.setEndValue(float(target))
        a.setDuration(int(ms))
        a.setEasingCurve(ease)
        a.valueChanged.connect(lambda v: (setattr(self, key, float(v)), self.update()))
        self._anims[attr] = a
        a.start(QVariantAnimation.DeleteWhenStopped)

    # ---- 事件 ----
    def enterEvent(self, ev):
        if self.isEnabled():
            self._to("hov", 1.0, 130)
        super().enterEvent(ev)

    def leaveEvent(self, ev):
        self._to("hov", 0.0, 170)
        self._to("pre", 0.0, 150)
        super().leaveEvent(ev)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.isEnabled():
            self._rip_at = QPointF(ev.pos())
            d = max((ev.pos() - QPoint(0, 0)).manhattanLength(),
                    (ev.pos() - QPoint(self.width(), self.height())).manhattanLength())
            self._rip_max = max(18.0, d * 0.9)
            self._rip = 0.0
            a = QVariantAnimation(self)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.setDuration(460)
            a.setEasingCurve(QEasingCurve.OutCubic)
            a.valueChanged.connect(lambda v: (setattr(self, "_rip", float(v)), self.update()))
            self._anims["rip"] = a
            a.start(QVariantAnimation.DeleteWhenStopped)
            self._to("pre", 1.0, 90)
        super().mousePressEvent(ev)

    def mouseReleaseEvent(self, ev):
        self._to("pre", 0.0, 210, QEasingCurve.OutCubic)
        super().mouseReleaseEvent(ev)

    # ---- 绘制 ----
    def paintEvent(self, ev):
        st = self._palette()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)

        w, h = self.width(), self.height()
        rect = QRectF(0.5, 0.5, max(1, w - 1), max(1, h - 1))
        rad = min(st["r"], rect.height() / 2.0)

        en = self.isEnabled()
        t = self._hov if en else 0.0
        pr = self._pre if en else 0.0

        bg = _mixc(st["bg"], st["bgh"], t)
        bg = _mixc(bg, st["bgp"], pr)
        bg2 = None
        if st.get("bg2") is not None:
            bg2 = _mixc(st["bg2"], st.get("bgh2") or st["bgh"], t)
            bg2 = _mixc(bg2, st.get("bgp2") or st["bgp"], pr)
        bd = _mixc(st["bd"], st["bdh"], t)
        bd = _mixc(bd, st["bdp"], pr)
        fg = _mixc(st["fg"], st["fgh"], t)
        if not en:
            # 禁用态统一压成深灰，别让绿色/紫色按钮看起来还能点
            bg = QColor("#1A212A")
            bg2 = None
            bd = QColor("#222A33")
            fg = QColor(C_MUT)

        path = QPainterPath()
        path.addRoundedRect(rect, rad, rad)
        p.setPen(Qt.NoPen)
        if bg.alpha() > 0:
            if bg2 is not None:
                g = QLinearGradient(rect.topLeft(), rect.bottomRight())
                g.setColorAt(0.0, bg)
                g.setColorAt(1.0, bg2)
                p.setBrush(QBrush(g))
            else:
                p.setBrush(bg)
            p.drawPath(path)
        if bd.alpha() > 0:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(bd, 1.0))
            p.drawPath(path)

        # 点击水波
        if self._rip < 1.0:
            p.save()
            p.setClipPath(path)
            r = self._rip_max * self._rip
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, max(0, int(42 * (1.0 - self._rip)))))
            p.drawEllipse(self._rip_at, r, r)
            p.restore()

        txt = self.text()
        if txt:
            dy = pr * 0.7
            p.setPen(fg)
            p.setFont(self.font())
            p.drawText(QRectF(0, dy, w, h), int(Qt.AlignCenter), txt)


# 之后的 QPushButton(...) 全部走自绘实现（外观统一、带动画）
QPushButton = AnimButton


class FadeMenu(QMenu):
    """弹出菜单淡入，避免"啪一下"出现。"""

    def showEvent(self, ev):
        super().showEvent(ev)
        try:
            self.setWindowOpacity(0.0)
            a = QPropertyAnimation(self, b"windowOpacity", self)
            a.setDuration(120)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.setEasingCurve(QEasingCurve.OutCubic)
            a.start(QPropertyAnimation.DeleteWhenStopped)
            self._fa = a
        except Exception:
            pass


# ======================================================================
#  圆角纯色对话框基座（无系统边框、无系统标题栏）
# ======================================================================
class RoundedDialog(QDialog):
    RADIUS = 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setStyleSheet("QDialog { background: transparent; }")
        self._drag = None

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setPen(QPen(QColor("#2A3441"), 1))
        p.setBrush(QColor(C_BG))
        p.drawRoundedRect(r, self.RADIUS, self.RADIUS)

    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._drag = ev.globalPos() - self.frameGeometry().topLeft()
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._drag is not None and (ev.buttons() & Qt.LeftButton):
            self.move(ev.globalPos() - self._drag)
        super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        self._drag = None
        super().mouseReleaseEvent(ev)

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(ev)


class GlyphBadge(QWidget):
    """对话框左上角的小圆标：✓ ! ✕ ?（自己画，不用系统图标）。"""

    _MAP = {1: ("✓", "#35C08A"), 2: ("!", "#E9B44C"), 3: ("✕", "#E0605E"),
            4: ("?", "#4C8DFF"), 0: ("", "#4C8DFF")}

    def __init__(self, kind=0, parent=None):
        super().__init__(parent)
        self.setFixedSize(30, 30)
        self._kind = int(kind or 0)

    def set_kind(self, k):
        self._kind = int(k or 0)
        self.update()

    def paintEvent(self, ev):
        glyph, col = self._MAP.get(self._kind, ("", "#4C8DFF"))
        if not glyph:
            return
        c = QColor(col)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(c.red(), c.green(), c.blue(), 32))
        p.drawEllipse(QRectF(1, 1, 28, 28))
        p.setPen(QPen(c))
        f = QFont(self.font())
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), int(Qt.AlignCenter), glyph)


# ======================================================================
#  自绘消息框：纯色圆角、无系统图标、按钮带交互动画
# ======================================================================
class MsgBox(RoundedDialog):
    AcceptRole, RejectRole, DestructiveRole = 0, 1, 2
    NoIcon, Information, Warning, Critical, Question = 0, 1, 2, 3, 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setModal(True)
        self._title = ""
        self._text = ""
        self._icon = self.NoIcon
        self._clicked = None
        self._rich = True
        self._btns = []
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.inner = QWidget(self)
        self.inner.setObjectName("dlgBody")
        self.inner.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(self.inner)
        lay.setContentsMargins(24, 18, 24, 18)
        lay.setSpacing(15)

        head = QHBoxLayout()
        head.setSpacing(10)
        self.badge = GlyphBadge(self.NoIcon, self.inner)
        head.addWidget(self.badge)

        self.lbl_title = QLabel("", self.inner)
        self.lbl_title.setStyleSheet(
            "color:%s;font-size:14px;font-weight:600;background:transparent;" % C_FG)
        head.addWidget(self.lbl_title, 1)

        self.btn_close = QPushButton("✕", self.inner)
        self.btn_close.setObjectName("winbtn")
        self.btn_close.setFixedSize(26, 26)
        self.btn_close.setStyleSheet("font-size:11px;")
        self.btn_close.setToolTip("关闭")
        self.btn_close.clicked.connect(self.reject)
        head.addWidget(self.btn_close, 0, Qt.AlignTop)
        lay.addLayout(head)

        self.lbl = QLabel("", self.inner)
        self.lbl.setWordWrap(True)
        self.lbl.setTextFormat(Qt.RichText)
        self.lbl.setStyleSheet(
            "color:%s;font-size:13px;line-height:150%%;background:transparent;" % C_FG)
        lay.addWidget(self.lbl)

        self.row = QHBoxLayout()
        self.row.setSpacing(9)
        self.row.addStretch(1)
        lay.addLayout(self.row)

        outer.addWidget(self.inner)

    # ---- 兼容 QMessageBox 的接口 ----
    def setWindowTitle(self, t):
        self._title = t or ""
        if hasattr(self, "lbl_title"):
            self.lbl_title.setText(self._title)

    def setText(self, t):
        self._text = t or ""
        self._rich = bool(re.search(
            r"<(b|br|span|div|i|u|font)(\s[^>]*)?/?>", self._text, re.I))
        self.lbl.setTextFormat(Qt.RichText if self._rich else Qt.PlainText)
        self.lbl.setText(self._text)

    def setTextFormat(self, fmt):
        self._rich = (fmt == Qt.RichText)
        self.lbl.setTextFormat(fmt)

    def setIcon(self, kind):
        self._icon = int(kind or 0)
        self.badge.set_kind(self._icon)

    def addButton(self, text, role):
        name = "primary" if role == self.AcceptRole else (
            "danger" if role == self.DestructiveRole else "")
        b = QPushButton(text, self.inner)
        b.setObjectName(name)
        b.setFixedHeight(33)
        b.setMinimumWidth(86)
        b.clicked.connect(lambda: self._finish(b, role))
        self.row.addWidget(b)
        self._btns.append((b, role))
        return b

    def clickedButton(self):
        return self._clicked

    def _finish(self, btn, role):
        self._clicked = btn
        if role == self.RejectRole:
            self.reject()
        else:
            self.accept()

    # ---- 尺寸 / 位置 / 出场 ----
    def _plain(self):
        t = re.sub(r"<br\s*/?>", "\n", self._text or "", flags=re.I)
        t = re.sub(r"<[^>]+>", "", t)
        return htmlmod.unescape(t)

    def _auto(self):
        plain = self._plain()
        fm = QFontMetrics(self.lbl.font())
        need = 0
        for line in plain.split("\n"):
            need = max(need, fm.horizontalAdvance(line))
        w_text = max(280, min(500, need + 12))
        bw = 0
        for b, _r in self._btns:
            bw += max(86, b.sizeHint().width()) + 9
        w = max(400, w_text + 48, bw + 30)
        self.setFixedWidth(w)

        lw = w - 48
        self.lbl.setFixedWidth(lw)
        h = self.lbl.heightForWidth(lw)
        if h <= 0:
            h = max(20, self.lbl.sizeHint().height())
        self.lbl.setFixedHeight(max(20, h))
        self.setFixedHeight(18 + 30 + 15 + max(20, h) + 15 + 33 + 18)

    def _center(self):
        scr = QApplication.desktop().availableGeometry(self)
        par = self.parentWidget()
        if par is not None:
            g = par.window().frameGeometry()
            x = g.x() + (g.width() - self.width()) // 2
            y = g.y() + (g.height() - self.height()) // 2
        else:
            x = scr.x() + (scr.width() - self.width()) // 2
            y = scr.y() + (scr.height() - self.height()) // 2
        x = max(scr.x(), min(x, scr.right() - self.width()))
        y = max(scr.y(), min(y, scr.bottom() - self.height()))
        self.move(x, y)

    def showEvent(self, ev):
        super().showEvent(ev)
        try:
            self.setWindowOpacity(0.0)
            a = QPropertyAnimation(self, b"windowOpacity", self)
            a.setDuration(150)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.setEasingCurve(QEasingCurve.OutCubic)
            a.start(QPropertyAnimation.DeleteWhenStopped)
            self._oa = a
        except Exception:
            pass

    def exec_(self):
        self._auto()
        self._center()
        return super().exec_()

    def keyPressEvent(self, ev):
        if ev.key() in (Qt.Key_Return, Qt.Key_Enter):
            for b, role in self._btns:
                if role == self.AcceptRole:
                    self._finish(b, role)
                    return
        super().keyPressEvent(ev)

    # ---- 静态用法（替代 QMessageBox.information / warning / critical）----
    @classmethod
    def _simple(cls, parent, title, text, icon, ok="知道了"):
        b = cls(parent)
        b.setWindowTitle(title)
        b.setText(text)
        b.setIcon(icon)
        b.addButton(ok, cls.AcceptRole)
        b.exec_()
        return b

    @classmethod
    def information(cls, parent, title, text, *a, **kw):
        return cls._simple(parent, title, text, cls.Information)

    @classmethod
    def warning(cls, parent, title, text, *a, **kw):
        return cls._simple(parent, title, text, cls.Warning)

    @classmethod
    def critical(cls, parent, title, text, *a, **kw):
        return cls._simple(parent, title, text, cls.Critical)


# 原有调用点（QMessageBox(...) / QMessageBox.warning 等）全部改走自绘实现
QMessageBox = MsgBox


def _split_num(text):
    """'774 MB' → (774.0,'MB',0)；'542,905' → (542905.0,'',0)；不是数字返回 None。"""
    t = (text or "").strip()
    if not t or t[0] not in "0123456789":
        return None
    i = 0
    while i < len(t) and (t[i].isdigit() or t[i] in ",."):
        i += 1
    head, unit = t[:i], t[i:].strip()
    try:
        num = float(head.replace(",", ""))
    except ValueError:
        return None
    return num, unit, (1 if "." in head else 0)


def anim_label_num(label, text, ms=520):
    """单位没变就让数字从旧值滚到新值；不适用时返回 False（调用方直接 setText）。"""
    new = _split_num(text)
    old = _split_num(label.text())
    if not new or not old or new[1] != old[1]:
        return False
    if abs(new[0] - old[0]) < 1e-9:
        return False
    unit = (" " + new[1]) if new[1] else ""

    def fmt(v):
        if new[2] == 0:
            return fmt_num(int(round(v))) + unit
        return ("%.1f" % v) + unit

    try:
        va = QVariantAnimation(label)
        va.setStartValue(float(old[0]))
        va.setEndValue(float(new[0]))
        va.setDuration(max(120, int(ms)))
        va.setEasingCurve(QEasingCurve.OutCubic)
        va.valueChanged.connect(lambda v: label.setText(fmt(float(v))))
        va.finished.connect(lambda: label.setText(text))
        label._num_anim = va
        va.start(QVariantAnimation.DeleteWhenStopped)
        return True
    except Exception:
        return False


# ======================================================================
#  可省略文字的标签（窄窗口时用 … 截断，而不是把按钮挤出屏幕）
# ======================================================================
class GradLabel(QLabel):
    """文字用竖向渐变填充的标签。

    QSS 的 color 只能给纯色；标题和数值这里自己画，让笔画由浅到深过一下，
    配合圆体字看着更润。文本仍走 setText()，数字滚动动画照常可用。
    """

    def __init__(self, text="", c1=C_FG, c2=None, parent=None, px=13,
                 weight=None, align=None):
        super().__init__(text, parent)
        self._c1 = QColor(c1)
        self._c2 = QColor(c2) if c2 else QColor(c1)
        self.setFont(ui_font(px, weight))
        if align is not None:
            self.setAlignment(align)

    def set_grad(self, c1, c2=None):
        self._c1 = QColor(c1)
        self._c2 = QColor(c2) if c2 else QColor(c1)
        self.update()

    def set_px(self, px, weight=None):
        self.setFont(ui_font(px, weight))

    def sizeHint(self):
        fm = QFontMetrics(self.font())
        return QSize(fm.horizontalAdvance(self.text()) + 3, fm.height() + 2)

    def minimumSizeHint(self):
        return QSize(0, QFontMetrics(self.font()).height() + 2)

    def paintEvent(self, ev):
        txt = self.text()
        if not txt:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(self.rect())
        g = QLinearGradient(r.topLeft(), QPointF(r.left(), r.bottom()))
        g.setColorAt(0.0, self._c1)
        g.setColorAt(1.0, self._c2)
        p.setFont(self.font())
        p.setPen(QPen(QBrush(g), 1))
        al = (self.alignment() & (Qt.AlignLeft | Qt.AlignRight | Qt.AlignHCenter |
                                  Qt.AlignTop | Qt.AlignBottom | Qt.AlignVCenter))
        p.drawText(r, int(al) | int(Qt.TextSingleLine), txt)


class ElideLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__("", parent)
        self._full = text
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMinimumWidth(40)

    def setText(self, t):
        self._full = t or ""
        self.setToolTip(self._full)
        self._apply()

    def fullText(self):
        return self._full

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._apply()

    def _apply(self):
        fm = self.fontMetrics()
        super().setText(fm.elidedText(self._full, Qt.ElideRight, max(40, self.width() - 2)))


# ======================================================================
#  自动换行布局（窄窗口时按钮换行，而不是被裁掉）
# ======================================================================
class FlowLayout(QLayout):
    def __init__(self, parent=None, hspacing=8, vspacing=8):
        super().__init__(parent)
        self._items = []
        self._hs = hspacing
        self._vs = vspacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(Qt.Orientation(0))

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        m = self.contentsMargins()
        return s + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = eff.x(), eff.y(), 0
        right = eff.x() + eff.width()
        for it in self._items:
            hint = it.sizeHint()
            w, h = hint.width(), hint.height()
            if x + w > right and line_h > 0:
                x = eff.x()
                y += line_h + self._vs
                line_h = 0
            if not test_only:
                it.setGeometry(QRect(QPoint(x, y), hint))
            x += w + self._hs
            line_h = max(line_h, h)
        return y + line_h - rect.y() + m.bottom()


# ======================================================================
#  自绘标题栏（黑色，只有最小化和关闭，不做最大化）
# ======================================================================
class LangCapsule(QWidget):
    """横过来的胶囊：中 / EN 两格，滑块平滑滑过去。

    不用系统控件，也不用下拉菜单——点一下就切，切完整个界面立刻重译。
    """

    changed = pyqtSignal(str)

    W, H = 66, 22

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lang = i18n.LANG
        self._t = 1.0 if self._lang == "en" else 0.0
        self._hov = 0.0
        self._anims = {}
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover, True)
        self.setToolTip("切换界面语言：中文 / English")

    # ---- 对外 ----
    def set_lang(self, code, animate=True):
        code = "en" if str(code).lower().startswith("en") else "zh"
        self._lang = code
        target = 1.0 if code == "en" else 0.0
        if not animate or not self.isVisible():
            self._t = target
            self.update()
            return
        old = self._anims.get("t")
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        a = QVariantAnimation(self)
        a.setStartValue(float(self._t))
        a.setEndValue(target)
        a.setDuration(220)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.valueChanged.connect(lambda v: (setattr(self, "_t", float(v)), self.update()))
        self._anims["t"] = a
        a.start(QVariantAnimation.DeleteWhenStopped)

    # ---- 交互 ----
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            code = "zh" if self._lang == "en" else "en"
            self.set_lang(code)
            self.changed.emit(code)
            ev.accept()
        else:
            super().mousePressEvent(ev)

    def enterEvent(self, ev):
        self._to_hov(1.0, 120)
        super().enterEvent(ev)

    def leaveEvent(self, ev):
        self._to_hov(0.0, 170)
        super().leaveEvent(ev)

    def _to_hov(self, target, ms):
        old = self._anims.get("hov")
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        a = QVariantAnimation(self)
        a.setStartValue(float(self._hov))
        a.setEndValue(float(target))
        a.setDuration(int(ms))
        a.valueChanged.connect(lambda v: (setattr(self, "_hov", float(v)), self.update()))
        self._anims["hov"] = a
        a.start(QVariantAnimation.DeleteWhenStopped)

    # ---- 绘制 ----
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setPen(QPen(QColor("#2A3542" if self._hov < 0.5 else "#3A4A5E"), 1))
        p.setBrush(QColor("#111821"))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)

        # 滑块
        inner = 2.0
        half = (self.width() - inner * 2) / 2.0
        x = inner + self._t * half
        thumb = QRectF(x, inner, half, self.height() - inner * 2)
        g = QLinearGradient(thumb.topLeft(), thumb.bottomRight())
        g.setColorAt(0, QColor("#4C8DFF"))
        g.setColorAt(1, QColor("#2F6BD8"))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawRoundedRect(thumb, thumb.height() / 2, thumb.height() / 2)

        f = QFont(self.font())
        f.setPixelSize(10)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        for i, txt in enumerate(("中", "EN")):
            box = QRectF(inner + i * half, inner, half, self.height() - inner * 2)
            active = abs(self._t - i) < 0.5
            p.setPen(QColor("#FFFFFF" if active else "#7C8A9C"))
            p.drawText(box, Qt.AlignCenter, txt)
        p.end()


class StarPill(QPushButton):
    """标题栏 GitHub 按钮：黄色渐变胶囊 + 白色五角星。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(32, 21)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("打开项目 GitHub 仓库")
        self._hover = False
        self._down = False
        self.clicked.connect(open_github)

    def enterEvent(self, ev):
        self._hover = True
        self.update()
        super().enterEvent(ev)

    def leaveEvent(self, ev):
        self._hover = False
        self._down = False
        self.update()
        super().leaveEvent(ev)

    def mousePressEvent(self, ev):
        self._down = True
        self.update()
        super().mousePressEvent(ev)

    def mouseReleaseEvent(self, ev):
        self._down = False
        self.update()
        super().mouseReleaseEvent(ev)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        if self._down:
            g.setColorAt(0.0, QColor("#F2B33A"))
            g.setColorAt(1.0, QColor("#D98A12"))
        elif self._hover:
            g.setColorAt(0.0, QColor("#FFEE9A"))
            g.setColorAt(0.5, QColor("#FFD45A"))
            g.setColorAt(1.0, QColor("#FFB63A"))
        else:
            g.setColorAt(0.0, QColor("#FFE680"))
            g.setColorAt(0.5, QColor("#FFC93C"))
            g.setColorAt(1.0, QColor("#F0A31E"))
        p.setPen(QPen(QColor("#FFE9A8" if self._hover else "#FFD75E"), 1))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)

        cx, cy = self.width() / 2.0, self.height() / 2.0
        outer, inner = 6.4, 2.7
        path = QPainterPath()
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = outer if i % 2 == 0 else inner
            x = cx + rad * math.cos(ang)
            y = cy + rad * math.sin(ang)
            if i == 0:
                path.moveTo(x, y)
            else:
                path.lineTo(x, y)
        path.closeSubpath()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.drawPath(path)
        p.end()


class TitleBar(QWidget):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self._drag = None
        self.setObjectName("titlebar")
        self.setFixedHeight(TB_H)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(11, 0, 7, 0)
        lay.setSpacing(8)
        self._lay = lay

        self.logo = QLabel()
        self.logo.setFixedSize(17, 17)
        self.logo.setPixmap(logo_pixmap(17))
        lay.addWidget(self.logo)

        self.title = GradLabel(APP_NAME, "#FFFFFF", "#93B7EE", px=13.5)
        self.title.setObjectName("tbTitle")
        lay.addWidget(self.title)

        self.ver = QLabel("v%s" % APP_VER)
        self.ver.setObjectName("tbVer")
        self.ver.setFixedHeight(17)
        self.ver.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.ver)

        # 版本号旁边直接写明作者
        self.author = QLabel("作者：%s" % APP_AUTHOR)
        self.author.setObjectName("tbAuthor")
        lay.addWidget(self.author)

        lay.addStretch(1)

        # 主窗口把「收起·展开」和 GitHub 胶囊插到这里
        self.slot = QHBoxLayout()
        self.slot.setSpacing(6)
        lay.addLayout(self.slot)

        self.btn_gh = StarPill()

        # 语言切换胶囊（替代原来的权限徽标）
        self.lang = LangCapsule()
        self.lang.changed.connect(self._on_lang)
        lay.addWidget(self.lang)

        self.btn_min = QPushButton("—")
        self.btn_min.setObjectName("winbtn")
        self.btn_min.setFixedSize(34, 24)
        self.btn_min.setCursor(Qt.PointingHandCursor)
        self.btn_min.setToolTip("最小化到任务栏")
        self.btn_min.clicked.connect(win.showMinimized)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("winbtnClose")
        self.btn_close.setFixedSize(34, 24)
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setToolTip("关闭")
        self.btn_close.clicked.connect(win.close)

        lay.addWidget(self.btn_min)
        lay.addWidget(self.btn_close)
        self.setToolTip("按住这里可以拖动窗口")

    def _on_lang(self, code):
        """标题栏的语言胶囊：切完语言，主窗口自己把动态内容刷一遍。"""
        i18n.set_lang(code)

    def set_compact_look(self, on):
        """小窗只有 368px：隐去软件名，给版本号 + 作者腾地方。"""
        self.title.setVisible(not on)
        # 小窗放不下语言胶囊，展开后再出现
        self.lang.setVisible(not on)
        self._lay.setSpacing(6 if on else 8)
        self.author.setStyleSheet("color:#718096;font-size:%dpx;" % (10 if on else 11))
        w = 30 if on else 34
        self.btn_min.setFixedWidth(w)
        self.btn_close.setFixedWidth(w)

    def paintEvent(self, ev):
        """标题栏底边压一条从蓝到紫再淡出的细线，把标题区和内容区分开。"""
        super().paintEvent(ev)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        w = float(self.width())
        y = float(self.height()) - 1.0
        g = QLinearGradient(0.0, 0.0, w, 0.0)
        g.setColorAt(0.0, QColor(76, 141, 255, 0))
        g.setColorAt(0.18, QColor(76, 141, 255, 120))
        g.setColorAt(0.52, QColor(123, 107, 255, 105))
        g.setColorAt(0.86, QColor(76, 141, 255, 55))
        g.setColorAt(1.0, QColor(76, 141, 255, 0))
        p.setPen(QPen(QBrush(g), 1.0))
        p.drawLine(QPointF(0.0, y + 0.5), QPointF(w, y + 0.5))

    # ---- 拖动窗口（无边框窗口没有系统标题栏可拖）----
    def mousePressEvent(self, ev):
        if ev.button() == Qt.LeftButton:
            self._drag = ev.globalPos() - self.win.frameGeometry().topLeft()
            ev.accept()
        else:
            super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):
        if self._drag is not None and (ev.buttons() & Qt.LeftButton):
            self.win.move(ev.globalPos() - self._drag)
            ev.accept()
        else:
            super().mouseMoveEvent(ev)

    def mouseReleaseEvent(self, ev):
        self._drag = None
        ev.accept()

    def mouseDoubleClickEvent(self, ev):
        # 明确不做最大化：双击标题栏什么也不发生
        ev.accept()


# ======================================================================
#  权限
# ======================================================================
def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    try:
        params = " ".join('"%s"' % a for a in sys.argv[1:])
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, params, None, 1)
        return rc > 32
    except Exception:
        return False


# ======================================================================
#  后台线程
# ======================================================================
class ScanWorker(QThread):
    progress = pyqtSignal(int, str)
    logged = pyqtSignal(str)
    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, drives, do_dup, min_mb):
        super().__init__()
        self.drives = drives
        self.do_dup = do_dup
        self.min_mb = min_mb
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            sc = engine.Scanner(
                drives=self.drives, deep=True, dup=self.do_dup,
                min_size=max(self.min_mb, 1) * engine.MB,
                on_progress=lambda p, t: self.progress.emit(int(p), t),
                on_log=lambda t: self.logged.emit(t),
                should_stop=lambda: self._stop)
            s = sc.run()
            s._dyn = getattr(sc, "_dyn", [])
            self.finished_ok.emit(s)
        except Exception:
            import traceback
            self.failed.emit(traceback.format_exc())


class DupWorker(QThread):
    """只查找重复文件：不产生清理项，也不碰主扫描的结果。"""
    progress = pyqtSignal(int, str)
    # 用 object 传字节数：pyqtSignal(int) 是 32 位，超过 2 GB 会溢出成负数
    finished_ok = pyqtSignal(object, object, object)
    failed = pyqtSignal(str)

    def __init__(self, drives, min_mb=1):
        super().__init__()
        self.drives = drives
        self.min_mb = min_mb
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            groups, files, wasted = engine.scan_duplicates(
                self.drives, max(self.min_mb, 1) * engine.MB,
                on_progress=lambda p, t: self.progress.emit(int(p), t),
                should_stop=lambda: self._stop)
            self.finished_ok.emit(groups, files, wasted)
        except Exception:
            import traceback
            self.failed.emit(traceback.format_exc())


class CleanWorker(QThread):
    progress = pyqtSignal(int, str)
    item_done = pyqtSignal(str, object, object, object)
    finished_ok = pyqtSignal(object)

    def __init__(self, targets, dry=False, dup_paths=None, file_paths=None, label="文件"):
        super().__init__()
        self.targets = targets or []
        self.dry = dry
        self.dup_paths = dup_paths
        self.file_paths = file_paths
        self.label = label
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            if self.file_paths is not None:
                r = engine.delete_user_files(
                    self.file_paths, label=self.label, dry=self.dry,
                    on_progress=lambda p, t: self.progress.emit(int(p), t),
                    should_stop=lambda: self._stop)
            elif self.dup_paths is not None:
                r = engine.delete_dup_files(
                    self.dup_paths, dry=self.dry,
                    on_progress=lambda p, t: self.progress.emit(int(p), t),
                    should_stop=lambda: self._stop)
            else:
                r = engine.clean_targets(
                    self.targets, dry=self.dry,
                    on_progress=lambda p, t: self.progress.emit(int(p), t),
                    on_item=lambda n, f, c, l: self.item_done.emit(n, f, c, l),
                    should_stop=lambda: self._stop)
            self.finished_ok.emit(r)
        except Exception:
            import traceback
            self.progress.emit(100, traceback.format_exc()[:200])


class MemWorker(QThread):
    """按勾选的区域清理物理内存，独立线程避免界面卡顿。"""
    progress = pyqtSignal(int, str)
    finished_ok = pyqtSignal(object)

    def __init__(self, options=None):
        super().__init__()
        self._stop = False
        self.options = dict(options or {})

    def stop(self):
        self._stop = True

    def run(self):
        try:
            r = engine.clean_memory(
                on_progress=lambda p, t: self.progress.emit(int(p), t),
                should_stop=lambda: self._stop,
                **self.options)
            self.finished_ok.emit(r)
        except Exception:
            import traceback
            self.finished_ok.emit(None)
            sys.stderr.write(traceback.format_exc())


# ======================================================================
#  自定义控件
# ======================================================================
class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")


class MemRow(Card):
    """概览页的物理内存条，样式与磁盘行保持一致。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 9, 14, 9)
        lay.setSpacing(14)

        badge = QLabel("RAM")
        badge.setFixedSize(38, 38)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            "background:#1B2733;color:%s;border-radius:9px;font-size:12px;"
            "font-weight:600;" % C_ACC)
        lay.addWidget(badge)

        mid = QVBoxLayout()
        mid.setSpacing(5)
        top = QHBoxLayout()
        self.nm = QLabel("物理内存")
        self.nm.setStyleSheet("font-size:13px;")
        self.tot = QLabel("—")
        self.tot.setObjectName("dim")
        top.addWidget(self.nm)
        top.addStretch(1)
        top.addWidget(self.tot)
        mid.addLayout(top)

        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        mid.addWidget(self.bar)
        lay.addLayout(mid, 1)

        self.pct = QLabel("—")
        self.pct.setFixedWidth(44)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.pct.setStyleSheet("color:%s;font-size:12px;" % C_DIM)
        lay.addWidget(self.pct)
        self.refresh()

    def refresh(self, res=None):
        total, avail, load = engine.mem_status()
        if not total:
            return
        if res is not None and getattr(res, "total", 0):
            total, avail = res.total, res.avail_after
            load = int((total - avail) * 100 / total)
        self.tot.setText("%s 可用 / 共 %s" % (fmt_size(avail), fmt_size(total)))
        self.pct.setText("%d%%" % load)
        col = C_T1 if load < 75 else (C_T2 if load < 90 else C_T3)
        self.bar.setValue(int(load * 10))
        self.bar.setStyleSheet(chunk_qss(col))
        self.pct.setStyleSheet("color:%s;font-size:12px;" % col)


class SmoothBar(QWidget):
    """自绘进度条：16ms 一帧向目标值指数逼近。

    扫描时进度回调是几十毫秒一次的高频信号，QProgressBar + QPropertyAnimation
    每次都要 stop/restart，永远追不上目标值，看上去一格一格地跳。
    这里改成常驻的近似插值：无论 setValue 多频繁，视觉上都是一条连续推进的条。
    """

    def __init__(self, parent=None, height=8, color=C_ACC, track="#1B2230", radius=None):
        super().__init__(parent)
        self._min = 0.0
        self._max = 100.0
        self._cur = 0.0
        self._tgt = 0.0
        self._color = QColor(color)
        self._track = QColor(track)
        self._radius = radius
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.setFixedHeight(int(height))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    # ---------- 兼容 QProgressBar 的常用接口 ----------
    def setRange(self, lo, hi):
        self._min, self._max = float(lo), float(hi)
        if self._max <= self._min:
            self._max = self._min + 1.0
        self.setValue(self._tgt)

    def setValue(self, v):
        try:
            v = float(v)
        except Exception:
            return
        v = max(self._min, min(self._max, v))
        if abs(v - self._tgt) < 0.01:
            return
        self._tgt = v
        if not self._timer.isActive():
            self._timer.start()

    def value(self):
        return int(round(self._tgt))

    def jump(self, v):
        """无动画直接落位（扫描开始时归零用）。"""
        try:
            v = float(v)
        except Exception:
            return
        self._tgt = max(self._min, min(self._max, v))
        self._cur = self._tgt
        self._timer.stop()
        self.update()

    def setColor(self, c):
        self._color = QColor(c)
        self.update()

    def setTrack(self, c):
        self._track = QColor(c)
        self.update()

    # ---------- 内部 ----------
    def _tick(self):
        d = self._tgt - self._cur
        if abs(d) <= 0.35:
            self._cur = self._tgt
            self._timer.stop()
        else:
            self._cur += d * 0.22
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(0.0, 0.0, float(self.width()), float(self.height()))
        rad = self._radius if self._radius is not None else r.height() / 2.0
        clip = QPainterPath()
        clip.addRoundedRect(r, rad, rad)
        p.fillPath(clip, self._track)

        span = self._max - self._min
        if span <= 0:
            return
        frac = (self._cur - self._min) / span
        if frac <= 0.0005:
            return
        w = r.width() * frac
        # 进度很小时也保证有个圆头，不然看着像没开始
        w = min(r.width(), max(w, r.height()))
        p.setClipPath(clip)
        g = QLinearGradient(0.0, 0.0, r.width(), 0.0)
        g.setColorAt(0.0, self._color.lighter(116))
        g.setColorAt(1.0, self._color)
        p.fillRect(QRectF(0.0, 0.0, w, r.height()), QBrush(g))


class MiniMem(QWidget):
    """小窗里的内存条：故意做得比进度条弱一档（细、灰、小字）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(7)
        k = QLabel("内存")
        k.setFixedWidth(26)
        k.setStyleSheet("color:%s;font-size:10px;" % C_MUT)
        self.bar = SmoothBar(self, height=3, color="#46586E", track="#1A2029", radius=1.5)
        self.bar.setRange(0, 1000)
        self.pct = QLabel("—")
        self.pct.setFixedWidth(30)
        self.pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.pct.setStyleSheet("color:%s;font-size:10px;" % C_MUT)
        lay.addWidget(k)
        lay.addWidget(self.bar, 1)
        lay.addWidget(self.pct)
        self.refresh()

    def refresh(self, res=None):
        total, avail, load = engine.mem_status()
        if not total:
            return
        if res is not None and getattr(res, "total", 0):
            total, avail = res.total, res.avail_after
            load = int((total - avail) * 100 / total)
        # 只有真的吃紧才变红，平时保持低调
        col = "#46586E" if load < 85 else (C_T2 if load < 93 else C_T3)
        self.bar.setColor(col)
        self.bar.setValue(int(load * 10))
        self.pct.setText("%d%%" % load)
        self.pct.setStyleSheet("color:%s;font-size:10px;"
                               % (C_MUT if load < 85 else col))
        self.setToolTip("物理内存：%s 可用 / 共 %s" % (fmt_size(avail), fmt_size(total)))


class Metric(Card):
    def __init__(self, key, value="—", color=C_FG, sub="", parent=None):
        super().__init__(parent)
        self.setMinimumWidth(150)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(3)
        self._color = color
        self.k = QLabel(key)
        self.k.setObjectName("cardK")
        self.v = GradLabel("", grad_light(color), color, px=22)
        self.s = QLabel(sub)
        self.s.setObjectName("sub")
        lay.addWidget(self.k)
        lay.addWidget(self.v)
        lay.addWidget(self.s)
        self.set(value)

    def paintEvent(self, ev):
        """卡片右上角抹一团同色系的柔光，四张并排时颜色能拉开层次。"""
        super().paintEvent(ev)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), RAD, RAD)
        p.setClipPath(path)
        c = QColor(self._color)
        c.setAlpha(52)
        c0 = QColor(self._color)
        c0.setAlpha(0)
        g = QRadialGradient(QPointF(r.width() * 0.88, -r.height() * 0.18),
                            max(60.0, r.width() * 0.95))
        g.setColorAt(0.0, c)
        g.setColorAt(1.0, c0)
        p.fillRect(r, QBrush(g))

    def set(self, value, sub=None, animate=True):
        idle = value in ("—", "未扫描", "")
        try:
            old = getattr(self.v, "_num_anim", None)
            if old is not None:
                old.stop()
        except Exception:
            pass
        if idle:
            self.v.setFont(ui_font(14))
            self.v.set_grad(C_MUT, C_MUT)
            self.v.setText(value)
        else:
            self.v.setFont(ui_font(22))
            self.v.set_grad(grad_light(self._color), self._color)
            # 同一单位下让数字滚过去，别硬跳
            if not (animate and anim_label_num(self.v, value)):
                self.v.setText(value)
        if sub is not None:
            self.s.setText(sub)


class DriveRow(Card):
    def __init__(self, letter, total, free, label="", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 9, 14, 9)
        lay.setSpacing(14)

        badge = QLabel(letter + ":")
        badge.setFixedSize(38, 38)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            "background:#1B2733;color:%s;border-radius:9px;font-size:15px;font-weight:600;" % C_ACC)
        lay.addWidget(badge)

        mid = QVBoxLayout()
        mid.setSpacing(5)
        top = QHBoxLayout()
        nm = QLabel(label or ("本地磁盘 (%s:)" % letter))
        nm.setStyleSheet("font-size:13px;")
        tot = QLabel("%s 可用 / 共 %s" % (fmt_size(free), fmt_size(total)))
        tot.setObjectName("dim")
        top.addWidget(nm)
        top.addStretch(1)
        top.addWidget(tot)
        mid.addLayout(top)

        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setTextVisible(False)
        used = (total - free) * 100.0 / total if total else 0
        bar.setValue(int(used * 10))
        col = C_T1 if used < 75 else (C_T2 if used < 90 else C_T3)
        bar.setStyleSheet(chunk_qss(col))
        mid.addWidget(bar)
        lay.addLayout(mid, 1)

        pct = QLabel("%.0f%%" % used)
        pct.setFixedWidth(44)
        pct.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        pct.setStyleSheet("color:%s;font-size:12px;" % C_DIM)
        lay.addWidget(pct)


class StackBar(QWidget):
    """清理等级占比条。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parts = []
        self.setFixedHeight(10)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set(self, parts):
        self.parts = [p for p in parts if p[0] > 0]
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()
        path = QPainterPath()
        path.addRoundedRect(QRectF(rect), 5, 5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1A212A"))
        p.drawPath(path)
        total = sum(x[0] for x in self.parts) or 1
        x = 0.0
        w = float(rect.width())
        p.setClipPath(path)
        for val, col in self.parts:
            seg = w * val / total
            c = QColor(col)
            g = QLinearGradient(x, 0.0, x + max(seg, 2), 0.0)
            g.setColorAt(0.0, c.lighter(116))
            g.setColorAt(1.0, c)
            p.setBrush(QBrush(g))
            p.drawRect(QRectF(x, 0, max(seg, 2), rect.height()))
            x += seg


class MiniBar(QWidget):
    """带底轨的迷你占比条。"""

    def __init__(self, ratio=0.0, color=C_ACC, width=96, parent=None):
        super().__init__(parent)
        self.ratio = max(0.0, min(1.0, ratio))
        self.color = color
        self.setFixedSize(width, 6)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1E252E"))
        p.drawRoundedRect(QRectF(0, 0, r.width(), r.height()), 3, 3)
        w = max(self.ratio * r.width(), 3)
        p.setBrush(QColor(self.color))
        p.drawRoundedRect(QRectF(0, 0, w, r.height()), 3, 3)


class NavBar(QWidget):
    """自绘标签栏：选中块平滑滑过去，文字颜色跟着一起过渡。"""

    changed = pyqtSignal(int)

    def __init__(self, items, parent=None):
        super().__init__(parent)
        self._items = list(items)
        self._idx = 0
        self._from = 0
        self._to = 0
        self._t = 1.0
        self._hover = -1
        self._hov = 0.0
        self._rects = []
        self._anims = {}
        self.setMouseTracking(True)
        self.setFixedHeight(34)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        f = ui_font(13.5)
        self._f = f
        fb = ui_font(13.5, QFont.DemiBold)
        self._fb = fb
        self._gap = 6
        self._last_w = -1
        self._need_w = 0
        self._relayout(940)

    def _relayout(self, avail=None):
        """9 个标签要挤进一行：先缩内边距，再缩字号，实在不行继续收。

        宽屏则反过来：把多出来的宽度均分给每个标签再整体居中，看起来像
        一个完整的分段控件，而不是全挤在左边、右边空一大片。
        """
        w = int(avail if avail is not None else self.width())
        if w <= 1:
            w = 940
        if w == self._last_w and self._rects:
            return
        self._last_w = w
        plans = ((14, 34, 7, 82), (13.5, 28, 6, 74), (13, 22, 5, 66),
                 (12.5, 16, 4, 58), (12, 11, 4, 50), (11, 7, 3, 43),
                 (10.5, 5, 2, 38))
        best = None
        for px, pad, gap, mn in plans:
            f = ui_font(px)
            # 选中态不再加粗：圆体本身够饱满，加粗反而糊
            fb = ui_font(px, QFont.DemiBold)
            fm = QFontMetrics(f)
            rects = []
            x = 0
            for t in self._items:
                tw = fm.horizontalAdvance(i18n.tr(t))
                bw = max(mn, tw + pad)
                rects.append(QRect(x, 0, bw, self.height() or 34))
                x += bw + gap
            total = max(0, x - gap)
            best = (rects, f, fb, gap, total)
            if total <= w * 0.94:
                break
        rects, f, fb, gap, total = best
        need_w = total
        if total < w and rects:
            extra = min((w - total) / float(len(rects)), 28.0)
            span = total + extra * len(rects)
            x = (w - span) / 2.0
            out = []
            for r in rects:
                out.append(QRect(int(round(x)), 0,
                                 int(round(r.width() + extra)), self.height() or 34))
                x += r.width() + extra + gap
            rects = out
        self._rects, self._f, self._fb, self._gap, self._need_w = (
            rects, f, fb, gap, need_w)
        self.setMinimumWidth(0)
        self.update()

    def resizeEvent(self, ev):
        self._relayout(ev.size().width())
        super().resizeEvent(ev)

    def sizeHint(self):
        return QSize(max(self._need_w, 320), 34)

    # ---------- 对外 ----------
    def select(self, i, animate=True):
        if not (0 <= i < len(self._items)):
            return
        if i == self._idx and self._t >= 1.0:
            return
        self._from = self._idx
        self._to = i
        self._idx = i
        if not animate or not self.isVisible():
            self._from = self._to = i
            self._t = 1.0
            self.update()
            self.changed.emit(i)
            return
        self._t = 0.0
        old = self._anims.get("t")
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        a = QVariantAnimation(self)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.setDuration(250)
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.valueChanged.connect(lambda v: (setattr(self, "_t", float(v)), self.update()))
        self._anims["t"] = a
        a.start(QVariantAnimation.DeleteWhenStopped)
        self.changed.emit(i)

    def current(self):
        return self._idx

    # ---------- 内部 ----------
    def _hov_to(self, target, ms):
        old = self._anims.get("hov")
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        a = QVariantAnimation(self)
        a.setStartValue(float(self._hov))
        a.setEndValue(float(target))
        a.setDuration(int(ms))
        a.setEasingCurve(QEasingCurve.OutCubic)
        a.valueChanged.connect(lambda v: (setattr(self, "_hov", float(v)), self.update()))
        self._anims["hov"] = a
        a.start(QVariantAnimation.DeleteWhenStopped)

    def _at(self, pos):
        for i, r in enumerate(self._rects):
            if r.contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, ev):
        i = self._at(ev.pos())
        if i != self._hover:
            self._hover = i
            self.setCursor(Qt.PointingHandCursor if i >= 0 else Qt.ArrowCursor)
            self._hov_to(1.0 if i >= 0 else 0.0, 120)
        super().mouseMoveEvent(ev)

    def leaveEvent(self, ev):
        self._hover = -1
        self.setCursor(Qt.ArrowCursor)
        self._hov_to(0.0, 170)
        super().leaveEvent(ev)

    def mousePressEvent(self, ev):
        i = self._at(ev.pos())
        if i >= 0 and ev.button() == Qt.LeftButton:
            self.select(i)
        super().mousePressEvent(ev)

    def paintEvent(self, ev):
        if not self._rects:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)

        # 悬停底色（在选中块下面）
        if self._hover >= 0 and self._hov > 0.01 and self._hover != self._to:
            hr = QRectF(self._rects[self._hover])
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(26, 33, 42, int(230 * self._hov)))
            p.drawRoundedRect(hr, 11, 11)

        # 选中块：从上一个位置滑到新位置
        a = self._rects[self._from]
        b = self._rects[self._to]
        t = self._t
        cur = QRectF(a.x() + (b.x() - a.x()) * t, 0,
                     a.width() + (b.width() - a.width()) * t, self.height())
        p.setPen(Qt.NoPen)
        g = QLinearGradient(0, 0, 0, self.height())
        g.setColorAt(0.0, QColor("#2C3E57"))
        g.setColorAt(1.0, QColor("#1B2533"))
        p.setBrush(QBrush(g))
        p.drawRoundedRect(cur, 11, 11)
        # 再补一圈淡蓝描边，选中块不会糊在深色底上
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(94, 152, 255, 105), 1.0))
        p.drawRoundedRect(cur.adjusted(0.5, 0.5, -0.5, -0.5), 11, 11)

        white = QColor("#FFFFFF")
        dim = QColor(C_DIM)
        for i, txt in enumerate(self._items):
            col = dim
            bold = False
            if i == self._from and t < 1.0:
                col = _mixc(white, dim, t)
                bold = t < 0.5
            elif i == self._to:
                col = _mixc(dim, white, t)
                bold = t >= 0.5
            elif i == self._hover and self._hov > 0.01:
                col = _mixc(dim, QColor(C_FG), self._hov)
            p.setFont(self._fb if bold else self._f)
            if i == self._to and t >= 1.0:
                tg = QLinearGradient(0, 4, 0, self.height() - 4)
                tg.setColorAt(0.0, QColor("#FFFFFF"))
                tg.setColorAt(1.0, QColor("#A6C6F8"))
                p.setPen(QPen(QBrush(tg), 1))
            else:
                p.setPen(col)
            p.drawText(self._rects[i], int(Qt.AlignCenter), i18n.tr(txt))


def drive_text(letters, joiner=" "):
    """盘符拼成一句话：中文是「C 盘 D 盘」，英文只留「C: D:」。"""
    return joiner.join(i18n.tr("%s 盘") % d for d in letters)


class FlexTable(QTableWidget):
    """列宽跟着窗口一起长。

    以前列宽是给 940px 窗口写死的，窗口放大到 1K 之后所有列都挤在左边、
    右边空一大片。这里把初始列宽当"最小比例"，窗口变宽时按同一比例放大，
    版面才铺得开。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._base = None
        self._stretch_last = True
        self._busy = False

    def set_base_widths(self, widths, stretch_last=True):
        self._base = [int(w or 0) for w in widths]
        self._stretch_last = bool(stretch_last)
        self._apply_widths()

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self._apply_widths()

    def _apply_widths(self):
        base = self._base
        if not base or self._busy:
            return
        self._busy = True
        try:
            has_tail = self._stretch_last and len(base) > 1
            cols = base[:-1] if has_tail else base
            total = sum(w for w in cols if w)
            if total <= 0:
                return
            vw = max(1, self.viewport().width())
            # 列宽是按 940px 窗口定的：窗口变宽就同比例放大，最多 2 倍
            scale = max(1.0, min(2.0, vw / 940.0))
            if has_tail:
                # 最后一列是拉伸列，最多让它占 30%
                scale = min(scale, max(1.0, (vw * 0.70) / total))
            for i, w in enumerate(cols):
                if w:
                    self.setColumnWidth(i, int(round(w * scale)))
        finally:
            self._busy = False


def make_table(headers, widths=None, stretch_last=True):
    t = FlexTable()
    t.setColumnCount(len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(36)
    t.setShowGrid(False)
    t.setAlternatingRowColors(False)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
    t.setWordWrap(False)
    t.setTextElideMode(Qt.ElideMiddle)
    hh = t.horizontalHeader()
    hh.setHighlightSections(False)
    hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    for i in range(len(headers)):
        hh.setSectionResizeMode(i, QHeaderView.Interactive if widths else QHeaderView.Stretch)
    if widths:
        for i, w in enumerate(widths):
            if w:
                t.setColumnWidth(i, w)
        if stretch_last:
            hh.setSectionResizeMode(len(headers) - 1, QHeaderView.Stretch)
        t.set_base_widths(widths, stretch_last)
    return t


# ======================================================================
#  明细对话框：把一个可清理项拆成一个个文件，逐项勾选
# ======================================================================
class TargetDetailDialog(RoundedDialog):
    """列出某个缓存目录下的具体文件，每个文件单独勾选，只删勾选的。"""

    MAX_ROWS = 5000

    def __init__(self, parent, target):
        super().__init__(parent)
        self.target = target
        self.paths = []
        self.sizes = []
        self._idx = 0
        self._worker = None
        self.quiet = False          # 自检时置 True：跳过弹窗
        self._load_timer = QTimer(self)
        self._load_timer.setInterval(16)
        self._load_timer.timeout.connect(self._load_chunk)

        self.setWindowTitle("明细 · %s" % target.name)
        self.resize(760, 520)
        self.setMinimumSize(560, 380)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 15, 20, 15)
        lay.setSpacing(9)

        hrow = QHBoxLayout()
        hrow.setSpacing(10)
        head = QLabel("<b>%s</b>" % htmlmod.escape(target.name))
        head.setStyleSheet("font-size:13.5px;color:%s;background:transparent;" % C_FG)
        hrow.addWidget(head, 1)
        btn_close = QPushButton("✕", self)
        btn_close.setObjectName("winbtn")
        btn_close.setFixedSize(26, 26)
        btn_close.setStyleSheet("font-size:11px;")
        btn_close.setToolTip("关闭")
        btn_close.clicked.connect(self.reject)
        hrow.addWidget(btn_close, 0, Qt.AlignTop)
        lay.addLayout(hrow)

        pth = QLabel(target.where)
        pth.setObjectName("dim")
        pth.setWordWrap(False)
        pth.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pth.setToolTip(target.where)
        lay.addWidget(pth)

        self.lbl = QLabel("正在读取文件列表…")
        self.lbl.setObjectName("dim")
        lay.addWidget(self.lbl)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.btn_all = QPushButton("全选")
        self.btn_all.setFixedWidth(62)
        self.btn_all.clicked.connect(lambda: self._check_all(True))
        self.btn_none = QPushButton("全不选")
        self.btn_none.setFixedWidth(78)
        self.btn_none.clicked.connect(lambda: self._check_all(False))
        bar.addWidget(self.btn_all)
        bar.addWidget(self.btn_none)
        bar.addStretch(1)
        self.btn_del = QPushButton("删除勾选")
        self.btn_del.setFixedWidth(96)
        self.btn_del.setObjectName("danger")
        self.btn_del.setCursor(Qt.PointingHandCursor)
        self.btn_del.clicked.connect(self.on_delete)
        bar.addWidget(self.btn_del)
        lay.addLayout(bar)

        self.table = make_table(["", "文件", "大小", "修改时间"], [34, 0, 84, 110])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.itemChanged.connect(lambda *_: self._refresh_count())
        lay.addWidget(self.table, 1)

        foot = QHBoxLayout()
        hint = QLabel("只删勾选项，占用的自动跳过")
        hint.setObjectName("miniFoot")
        foot.addWidget(hint)
        foot.addStretch(1)
        btn_close = QPushButton("关闭")
        btn_close.setFixedWidth(70)
        btn_close.clicked.connect(self.reject)
        foot.addWidget(btn_close)
        lay.addLayout(foot)

        self._gen = self._iter_files()
        self._batch = []
        self._load_timer.start()

    # ---- 读取文件 ----
    def _iter_files(self):
        if self.target.kind == "files":
            for x in self.target.paths:
                yield x
            return
        p = self.target.path
        try:
            if os.path.isfile(p):
                yield p
                return
            for root, dirs, files in os.walk(p):
                for f in files:
                    yield os.path.join(root, f)
        except Exception:
            return

    def _load_chunk(self):
        got = 0
        while got < 300:
            try:
                p = next(self._gen)
            except StopIteration:
                self._load_timer.stop()
                self._finish_load()
                return
            try:
                st = os.stat(p)
            except OSError:
                continue
            self.paths.append(p)
            self.sizes.append(st.st_size)
            self._batch.append((p, st.st_size, st.st_mtime))
            got += 1
            if len(self.paths) >= self.MAX_ROWS:
                self._load_timer.stop()
                self._finish_load()
                return
        self._append_rows()

    def _append_rows(self):
        rows = self._batch
        self._batch = []
        if not rows:
            return
        base = self.table.rowCount()
        self.table.blockSignals(True)
        self.table.setRowCount(base + len(rows))
        for k, (p, sz, mt) in enumerate(rows):
            i = base + k
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Unchecked)
            chk.setData(Qt.UserRole, p)
            self.table.setItem(i, 0, chk)
            if self.target.kind == "files":
                rel = p
            else:
                rel = (os.path.relpath(p, self.target.path)
                       if os.path.isdir(self.target.path) else os.path.basename(p))
            nm = QTableWidgetItem(rel)
            nm.setToolTip(p)
            self.table.setItem(i, 1, nm)
            a = QTableWidgetItem(fmt_size(sz))
            a.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            a.setForeground(QColor(C_DIM))
            a.setData(Qt.UserRole, sz)
            self.table.setItem(i, 2, a)
            t = QTableWidgetItem(time.strftime("%Y-%m-%d %H:%M", time.localtime(mt)))
            t.setForeground(QColor(C_MUT))
            self.table.setItem(i, 3, t)
        self.table.blockSignals(False)
        self._refresh_count()

    def _finish_load(self):
        self._append_rows()
        if not self.paths:
            self.lbl.setText("没有可删除的文件（可能已清空或需要管理员权限）")
            self.btn_del.setEnabled(False)
            self.btn_all.setEnabled(False)
            self.btn_none.setEnabled(False)
            return
        self._refresh_count()

    # ---- 勾选 ----
    def _check_all(self, on):
        self.table.blockSignals(True)
        for i in range(self.table.rowCount()):
            it = self.table.item(i, 0)
            if it:
                it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.table.blockSignals(False)
        self._refresh_count()

    def checked(self):
        out = []
        for i in range(self.table.rowCount()):
            it = self.table.item(i, 0)
            if it and it.checkState() == Qt.Checked:
                out.append(it.data(Qt.UserRole))
        return out

    def _refresh_count(self):
        n = self.table.rowCount()
        sel = self.checked()
        total = 0
        for i in range(self.table.rowCount()):
            it = self.table.item(i, 0)
            if it and it.checkState() == Qt.Checked:
                try:
                    total += int(self.table.item(i, 2).data(Qt.UserRole) or 0)
                except Exception:
                    pass
        more = "（仅列出前 %d 个）" % self.MAX_ROWS if n >= self.MAX_ROWS else ""
        self.lbl.setText("共 %s 个文件 · 已勾选 %d 个 / %s%s" %
                         (fmt_num(n), len(sel), fmt_size(total), more))
        self.btn_del.setEnabled(bool(sel) and self._worker is None)

    # ---- 删除 ----
    def on_delete(self):
        paths = self.checked()
        if not paths:
            return
        total = 0
        for i in range(self.table.rowCount()):
            it = self.table.item(i, 0)
            if it and it.checkState() == Qt.Checked:
                try:
                    total += int(self.table.item(i, 2).data(Qt.UserRole) or 0)
                except Exception:
                    pass
        msg = ("将删除 <b>%d</b> 个文件，共 <b>%s</b>。<br><br>"
               "只删勾选的，占用的自动跳过。<br>"
               "<span style='color:%s'>这些都是缓存/临时文件，程序需要时会自动重建。</span>"
               % (len(paths), fmt_size(total), C_T2))
        box = QMessageBox(self)
        box.setWindowTitle("确认删除")
        box.setTextFormat(Qt.RichText)
        box.setText(msg)
        box.setIcon(QMessageBox.Question)
        ok = box.addButton("删除这些文件", QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is not ok:
            return
        self._start_delete(paths)

    def _start_delete(self, paths):
        if not paths:
            return
        self.btn_del.setEnabled(False)
        self.btn_all.setEnabled(False)
        self.btn_none.setEnabled(False)
        self.lbl.setText("正在删除 %d 个文件…" % len(paths))
        self._worker = CleanWorker(None, file_paths=paths, label="缓存文件")
        self._worker.finished_ok.connect(self._on_done)
        self._worker.start()

    def _on_done(self, r):
        self._worker = None
        deleted = set(p for (_t, _n, p, _f, _c) in getattr(r, "items", []))
        self.table.blockSignals(True)
        for i in range(self.table.rowCount() - 1, -1, -1):
            it = self.table.item(i, 0)
            if it and it.data(Qt.UserRole) in deleted:
                self.table.removeRow(i)
        self.table.blockSignals(False)
        self.btn_all.setEnabled(True)
        self.btn_none.setEnabled(True)
        self._refresh_count()
        if self.quiet:
            return
        QMessageBox.information(
            self, "删除完成",
            "已释放 <b style='color:%s'>%s</b>，删除 %s 个文件%s。<br><br>"
            "剩下的文件继续显示在列表里，可以再勾选删除。"
            % (C_T1, fmt_size(r.freed), fmt_num(r.files),
               ("，%s 个被占用已跳过" % fmt_num(r.locked)) if r.locked else ""))

    def closeEvent(self, ev):
        try:
            self._load_timer.stop()
        except Exception:
            pass
        super().closeEvent(ev)


def clear_layout(lay):
    """清空一个布局并立即把控件从界面上摘掉（deleteLater 要等事件循环，会留残影）。"""
    while lay.count():
        it = lay.takeAt(0)
        wd = it.widget()
        if wd is not None:
            wd.setParent(None)
            wd.deleteLater()


# ======================================================================
#  扫描范围选择（只列内置固定盘，U 盘 / 移动硬盘 / 光驱不出现；默认只选系统盘）
# ======================================================================
class DrivePicker(QPushButton):
    changed = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("drive")
        self.setCursor(Qt.PointingHandCursor)
        # 默认只扫系统盘：别的盘多是资料盘 / 备份盘，不该被默认整盘遍历
        self._sel = self.default_sel()
        self._menu = FadeMenu(self)
        self._menu.setToolTipsVisible(True)
        self.clicked.connect(self._popup)
        self._refresh_text()

    # ---------- 默认范围 ----------
    @staticmethod
    def system_drive():
        """系统盘盘符，如 'C'（环境变量异常时退回 C）。"""
        raw = (os.environ.get("SystemDrive") or "C:").strip()
        return (raw[:1] or "C").upper()

    @classmethod
    def default_sel(cls):
        """默认选中的磁盘：系统盘优先，系统盘不可用时取第一个固定盘。"""
        fixed = engine.fixed_drives()
        sysd = cls.system_drive()
        if sysd in fixed:
            return [sysd]
        return fixed[:1]

    # ---------- 对外 ----------
    def drives(self):
        """当前选中的盘符（始终只会是内置固定盘）。"""
        fixed = engine.fixed_drives()
        sel = [d for d in self._sel if d in fixed]
        return sel or fixed

    def short_text(self):
        sel = self.drives()
        fixed = engine.fixed_drives()
        if not sel:
            return "无磁盘"
        if len(sel) >= len(fixed) and len(sel) > 1:
            return "全部盘"
        if len(sel) > 2:
            return "%d 个盘" % len(sel)
        return drive_text(sel)

    def describe(self):
        sel = self.drives()
        fixed = engine.fixed_drives()
        if len(sel) >= len(fixed) and len(sel) > 1:
            return "全部固定盘（%s）" % drive_text(sel)
        if len(sel) == 1 and sel[0] == self.system_drive():
            return "%s 盘（系统盘）" % sel[0]
        return drive_text(sel, "、")

    def popup_from(self, widget):
        """让小窗里的紧凑按钮弹出同一个菜单。"""
        self._popup(widget)

    # ---------- 内部 ----------
    def _popup(self, anchor=None):
        fixed = engine.fixed_drives()
        if not fixed:
            QToolTip.showText(self.mapToGlobal(self.rect().bottomLeft()),
                              "没有检测到可扫描的内置磁盘")
            return
        self._fill_menu(fixed)
        base = anchor or self
        pos = base.mapToGlobal(QPoint(0, base.height() + 3))
        if pos.y() + self._menu.sizeHint().height() > \
                QApplication.desktop().availableGeometry(base).bottom():
            pos = base.mapToGlobal(QPoint(0, -self._menu.sizeHint().height() - 3))
        self._menu.exec_(pos)

    def _fill_menu(self, fixed):
        self._sel = [d for d in self._sel if d in fixed] or self.default_sel()
        self._menu.clear()

        head = self._menu.addAction("扫描哪些磁盘（共 %d 个内置固定盘，默认只扫系统盘）"
                                    % len(fixed))
        head.setEnabled(False)
        sysd = os.environ.get("SystemDrive", "C:")[:1].upper()
        for L in fixed:
            total, free = engine.drive_space(L)
            name = engine.drive_label(L) or "本地磁盘"
            txt = "%s:   %s%s   总 %s / 空闲 %s" % (
                L, name, "（系统盘）" if L == sysd else "",
                fmt_size(total), fmt_size(free))
            act = self._menu.addAction(txt)
            act.setCheckable(True)
            act.setChecked(L in self._sel)
            act.setData(L)
            act.triggered.connect(lambda chk, d=L: self._toggle(d, chk))
        self._menu.addSeparator()
        allv = self._menu.addAction("全选（扫描全部固定盘）")
        allv.setEnabled(len(self._sel) < len(fixed))
        allv.triggered.connect(lambda: self._set(list(fixed)))

    def _toggle(self, letter, checked):
        sel = [d for d in self._sel if d != letter]
        if checked:
            sel.append(letter)
        elif not sel:
            QToolTip.showText(QPoint(*self._tip_pos()), "至少要保留一个磁盘")
            return
        self._set(sel)

    def _tip_pos(self):
        g = self.mapToGlobal(self.rect().bottomLeft())
        return g.x(), g.y() + 4

    def _set(self, sel):
        fixed = engine.fixed_drives()
        sel = [d for d in fixed if d in sel]
        if not sel:
            return
        old = list(self._sel)
        self._sel = sel
        self._refresh_text()
        if sel != old:
            self.changed.emit(list(sel))

    def _refresh_text(self):
        fixed = engine.fixed_drives()
        sel = [d for d in self._sel if d in fixed]
        if not sel:
            self.setText("没有可用磁盘")
            self.setEnabled(False)
            return
        self.setEnabled(True)
        if len(sel) >= len(fixed) and len(sel) > 1:
            self.setText("扫描范围  全部盘  ▾")
        else:
            self.setText("扫描范围  %s  ▾" % drive_text(sel))
        self.setToolTip("点这里选择要扫描的磁盘（当前：%s）\n只列出本机内置固定盘，"
                        "U 盘 / 移动硬盘 / 光驱不会被扫描" % self.describe())


# ======================================================================
#  磁盘工具用到的几个小控件
# ======================================================================
class ToolWorker(QThread):
    """跑一段可能很慢的系统操作（defrag / dism / chkdsk / 读 SMART）。"""

    line = pyqtSignal(str)
    done = pyqtSignal(object)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn
        self._stop = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            r = self._fn(self.line.emit, lambda: self._stop)
        except Exception as e:                     # 不让异常吞掉线程
            self.line.emit("出错：%s" % e)
            r = None
        self.done.emit(r)


class DiskHealthCard(Card):
    """一块物理盘的健康卡片：温度、通电时间、磨损、错误计数 + 综合评分 + 分区列表。"""

    def __init__(self, d, parts=None, parent=None):
        super().__init__(parent)
        self.data = d
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 13, 16, 13)
        lay.setSpacing(9)

        top = QHBoxLayout()
        top.setSpacing(10)
        nm = QLabel(d.get("name") or "未知硬盘")
        nm.setStyleSheet("font-size:13.5px;font-weight:600;")
        top.addWidget(nm)
        meta = QLabel("%s · %s · %s" % (d.get("media") or "—",
                                        d.get("bus") or "—",
                                        fmt_size(d.get("size") or 0)))
        meta.setObjectName("dim")
        top.addWidget(meta)
        top.addStretch(1)

        score, why = self._judge(d)
        self.score = score
        col = C_T1 if score >= 85 else (C_T2 if score >= 60 else C_T3)
        badge = QLabel("%s %d 分" % ("健康" if score >= 85 else
                                     ("注意" if score >= 60 else "危险"), score))
        badge.setStyleSheet("color:%s;font-size:11.5px;padding:3px 9px;"
                            "border:1px solid %s;border-radius:9px;" % (col, col))
        top.addWidget(badge)
        lay.addLayout(top)

        row = QHBoxLayout()
        row.setSpacing(18)
        for name, val in (("温度", "—" if d.get("temp") is None else "%d°C" % d["temp"]),
                          ("通电时间", self._hours(d.get("hours"))),
                          ("磨损", "—" if d.get("wear") is None else "%d%%" % d["wear"]),
                          ("读取错误", "—" if d.get("rdErr") is None else fmt_num(d["rdErr"])),
                          ("写入错误", "—" if d.get("wrErr") is None else fmt_num(d["wrErr"])),
                          ("通电次数", "—" if d.get("startStop") is None
                           else fmt_num(d["startStop"]))):
            cell = QVBoxLayout()
            cell.setSpacing(1)
            k = QLabel(name)
            k.setObjectName("dim")
            k.setStyleSheet("font-size:10.5px;color:%s;" % C_MUT)
            v = QLabel(val)
            v.setStyleSheet("font-size:12.5px;")
            cell.addWidget(k)
            cell.addWidget(v)
            row.addLayout(cell)
        row.addStretch(1)
        lay.addLayout(row)

        bar = SmoothBar(self, height=4, color=col, track="#1B2230", radius=2)
        bar.setRange(0, 100)
        bar.jump(score)
        lay.addWidget(bar)

        if why:
            tip = QLabel(why)
            tip.setStyleSheet("color:%s;font-size:11px;" % C_DIM)
            tip.setWordWrap(True)
            lay.addWidget(tip)

        # 分区子目录：这块盘下面挂了哪些卷
        if parts:
            line = QFrame()
            line.setFrameShape(QFrame.HLine)
            line.setStyleSheet("color:#1B2230;")
            lay.addWidget(line)
            for p in parts:
                letter = (p.get("letter") or "").strip("\x00")
                label = p.get("label") or ""
                fs = p.get("fs") or ""
                sz = p.get("size") or 0
                free = p.get("free")
                pname = ("%s 盘" % letter) if letter else "分区 %d" % (p.get("num", 0))
                if label:
                    pname += "（%s）" % label
                prow = QHBoxLayout()
                prow.setSpacing(8)
                pl = QLabel("　· %s" % pname)
                pl.setStyleSheet("font-size:11.5px;")
                prow.addWidget(pl)
                prow.addStretch(1)
                if free is not None and sz:
                    pct = int(free * 100 / sz)
                    pv = QLabel("%s · 剩 %s (%d%%)" % (fs or "—", fmt_size(free), pct))
                    pv.setStyleSheet("font-size:11px;color:%s;" %
                                     (C_T3 if pct < 15 else C_DIM))
                else:
                    pv = QLabel("%s · %s" % (fs or "—", fmt_size(sz)))
                    pv.setStyleSheet("font-size:11px;color:%s;" % C_DIM)
                prow.addWidget(pv)
                lay.addLayout(prow)

    @staticmethod
    def _hours(h):
        if h is None:
            return "—"
        if h >= 1000:
            return "%.1f 千小时" % (h / 1000.0)
        return "%d 小时" % h

    @staticmethod
    def _judge(d):
        score = 100
        why = []
        temp = d.get("temp")
        if temp:
            if temp >= 65:
                score -= 18
                why.append("温度 %d°C 偏高，注意散热" % temp)
            elif temp >= 55:
                score -= 8
                why.append("温度 %d°C 略高" % temp)
        wear = d.get("wear")
        if wear:
            score -= min(30, int(wear * 0.3))
            if wear >= 80:
                why.append("寿命已用掉 %d%%，建议尽快备份" % wear)
        rd = d.get("rdErr") or 0
        wr = d.get("wrErr") or 0
        if rd or wr:
            score -= min(35, (rd + wr) * 3)
            why.append("出现过 %s 次读写错误" % fmt_num(rd + wr))
        if (d.get("health") or "").lower().startswith("unhealthy"):
            score -= 40
            why.append("系统报告这块盘状态异常")
        return max(0, min(100, score)), "；".join(why)


class MemCleanDialog(RoundedDialog):
    """清理内存前选择要清理的区域；默认全部勾选。"""

    REGIONS = [
        ("do_working", "工作集"),
        ("do_filecache", "系统文件缓存"),
        ("do_modified", "已修改页面列表"),
        ("do_standby", "备用列表"),
        ("do_low_standby", "备用列表（无优先级）"),
        ("do_volume", "卷缓存（已修改文件缓存）"),
        ("do_registry", "注册表缓存（Win8.1+）"),
        ("do_combine", "合并内存列表（Win10+）"),
    ]

    def __init__(self, parent, total, avail, load):
        super().__init__(parent)
        self.setFixedWidth(440)
        self._checks = {}
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 16, 22, 16)
        lay.setSpacing(11)

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("清理内存")
        title.setStyleSheet("font-size:14px;font-weight:600;")
        head.addWidget(title, 1)
        btn_close = QPushButton("✕")
        btn_close.setObjectName("winbtn")
        btn_close.setFixedSize(26, 26)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setToolTip("关闭")
        btn_close.clicked.connect(self.reject)
        head.addWidget(btn_close)
        lay.addLayout(head)

        info = QLabel("当前占用 <b>%d%%</b> · 可用 <b>%s</b> / 共 %s"
                      % (load, fmt_size(avail), fmt_size(total)))
        info.setObjectName("dim")
        lay.addWidget(info)

        sect = QLabel("要清理的内存区域：")
        sect.setStyleSheet("font-size:12.5px;font-weight:500;")
        lay.addWidget(sect)

        card = QFrame()
        card.setObjectName("card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(13, 9, 13, 9)
        cl.setSpacing(7)
        for key, label in self.REGIONS:
            cb = QCheckBox(label)
            cb.setChecked(True)
            cb.setCursor(Qt.PointingHandCursor)
            self._checks[key] = cb
            cl.addWidget(cb)
        lay.addWidget(card)

        hint = QLabel("默认全部勾选；取消勾选可跳过对应阶段。不会关闭任何程序、不会丢失数据。")
        hint.setObjectName("dim")
        hint.setWordWrap(True)
        lay.addWidget(hint)

        row = QHBoxLayout()
        row.setSpacing(9)
        row.addStretch(1)
        cancel = QPushButton("取消")
        cancel.setFixedWidth(76)
        cancel.clicked.connect(self.reject)
        ok = QPushButton("立即清理")
        ok.setObjectName("primary")
        ok.setFixedWidth(96)
        ok.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)
        i18n.sweep(self)

    def options(self):
        def on(k):
            return self._checks[k].isChecked()
        work = on("do_working")
        return {
            "do_processes": work,
            "do_sysws": work,
            "do_filecache": on("do_filecache"),
            "do_modified": on("do_modified"),
            "do_standby": on("do_standby"),
            "do_low_standby": on("do_low_standby"),
            "do_volume": on("do_volume"),
            "do_registry": on("do_registry"),
            "do_combine": on("do_combine"),
        }


# ======================================================================
#  主窗口
# ======================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.survey = None
        self.worker = None
        self.cleaner = None
        self.mem_worker = None
        self.dup_worker = None
        self._mem_cfg = dict(MEM_CFG_DEFAULT)
        self._mem_last_clean = time.time()
        self._hotkey_registered = False
        self._mem_silent = False
        self._mem_auto = False
        self._load_mem_cfg()
        self.sel_targets = []
        self.dup_selected = []
        # 重复文件是独立扫描：和主扫描互不影响
        self.dup_groups = []
        self.dup_files = 0
        self.dup_wasted = 0
        self.dup_done = False
        # 磁盘工具：后台命令线程 + 各页的缓存数据
        self._tool = None
        self._defrag_rows = []
        self._health_data = []
        self._loaded = set()
        # 启动时绝不自动扫盘：只有用户点「开始扫描」才遍历磁盘
        self.want_drives = ""
        for i, a in enumerate(sys.argv):
            if a == "--drives" and i + 1 < len(sys.argv):
                self.want_drives = sys.argv[i + 1]
            elif a.startswith("--drives="):
                self.want_drives = a.split("=", 1)[1]
        # 默认不自动扫描：只有点「开始扫描」才开始（--auto-scan / --shot 仅供自检使用）
        want_auto = ("--auto-scan" in sys.argv) or ("--shot" in sys.argv) \
            or ("--shot-all" in sys.argv)
        self.auto_scan = bool(want_auto and ("--no-scan" not in sys.argv))
        # 默认收成右下角小窗；--full / 截图模式直接展开完整界面（--mini 可强制小窗）
        force_full = any(a in sys.argv for a in ("--full", "--shot", "--shot-all")) \
            and ("--mini" not in sys.argv)
        self.start_compact = not force_full
        self.is_compact = False

        self.setWindowTitle("%s v%s  ·  by %s" % (APP_NAME, APP_VER, APP_AUTHOR))
        # 自绘标题栏：不要系统边框（也就没有最大化按钮和白色标题条）
        # 不用 WA_TranslucentBackground：整窗分层合成在 2x 缩放下又慢又糊，
        # 圆角改由 Windows 11 的 DWM 自己裁（见 _round_corners）。
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMinimumSize(340, 258)
        self.resize(FULL_W, FULL_H)
        self.setStyleSheet(QSS)
        self._animating = False
        self._geom_anim = None

        shell = QWidget()
        shell.setObjectName("shell")
        sv = QVBoxLayout(shell)
        sv.setContentsMargins(1, 1, 1, 1)
        sv.setSpacing(0)
        self.titlebar = TitleBar(self)
        sv.addWidget(self.titlebar)

        self.root_stack = QStackedWidget()
        self.root_stack.setObjectName("root_stack")
        sv.addWidget(self.root_stack, 1)
        self.setCentralWidget(shell)

        self.page_mini = self._page_mini()
        self.page_full = self._page_full()
        self.root_stack.addWidget(self.page_mini)
        self.root_stack.addWidget(self.page_full)

        self._set_busy(False)
        # 切语言后把动态内容（表格 / 状态行 / 图表）重新生成一遍
        i18n.on_change(self._on_lang_repaint)

        # --drives CD 可在命令行指定初始范围（自检用；普通启动一律用界面选择）
        if self.want_drives:
            self.picker._set([c for c in self.want_drives.upper() if c.isalpha()])

        # 内存读数每 5 秒刷新一次（GlobalMemoryStatusEx 开销可忽略）
        self.mem_timer = QTimer(self)
        self.mem_timer.setInterval(5000)
        self.mem_timer.timeout.connect(self._tick_mem)
        self.mem_timer.start()

        # 小窗模式下把完整界面的状态镜像过来。只在小窗可见时跑定时器，
        # 完整界面下它每次都立刻 return，没必要每 400ms 唤醒主线程一次。
        self.sync_timer = QTimer(self)
        self.sync_timer.setInterval(400)
        self.sync_timer.timeout.connect(lambda: self._sync_mini())

        if self.auto_scan:
            QTimer.singleShot(260, self.start_scan)
        else:
            self._show_idle()

        # 界面搭完再补登记构造时写死的中文（切语言要用）
        i18n.sweep(self)

        # 先按大致尺寸出现，再精确定位；避免启动瞬间闪一下大窗口
        try:
            self.resize(*((368, 320) if self.start_compact
                          else self._fit_size(FULL_W, FULL_H)))
        except Exception:
            pass
        QTimer.singleShot(0, lambda: self.set_compact(self.start_compact, animate=False))
        QTimer.singleShot(60, lambda: _round_corners(self))

    # ---------------- 完整界面 ----------------
    def _page_full(self):
        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(16, 12, 16, 10)
        outer.setSpacing(9)

        outer.addLayout(self._build_header())
        outer.addLayout(self._build_stats())

        # 大文件之后是四页工具，最后才是智能分析
        self.nav = NavBar(["概览", "可清理项", "重复文件", "大文件",
                           "碎片整理", "内存管理", "磁盘健康", "深度清理", "智能分析"])
        self.nav.changed.connect(self._switch_page)
        outer.addWidget(self.nav)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_overview())
        self.stack.addWidget(self._page_targets())
        self.stack.addWidget(self._page_dups())
        self.stack.addWidget(self._page_big())
        self.stack.addWidget(self._page_defrag())
        self.stack.addWidget(self._page_memmanage())
        self.stack.addWidget(self._page_health())
        self.stack.addWidget(self._page_deep())
        self.stack.addWidget(self._page_insight())
        outer.addWidget(self.stack, 1)
        outer.addLayout(self._build_footer())
        return root

    # ---------------- 顶栏 ----------------
    def _build_header(self):
        outer = QVBoxLayout()
        outer.setSpacing(7)

        # 名称/版本/语言切换/收起都在自绘标题栏里，这里只留操作行
        self.btn_compact = QPushButton("收起")
        self.btn_compact.setObjectName("ghost")
        self.btn_compact.setCursor(Qt.PointingHandCursor)
        self.btn_compact.setToolTip("收成屏幕右下角的小窗 / 再展开成完整界面")
        self.btn_compact.clicked.connect(lambda: self.set_compact(not self.is_compact))
        self.btn_mini = self.btn_compact          # 旧名字保留，别处还在引用
        self.titlebar.slot.addWidget(self.titlebar.btn_gh)
        self.titlebar.slot.addWidget(self.btn_compact)

        # 操作行：扫描范围 + 勾选 + 按钮，窄窗口自动换行
        self.picker = DrivePicker()
        self.picker.changed.connect(self._on_drives_changed)
        try:
            self.mn_drive.setText(self.picker.short_text())
        except Exception:
            pass

        # 重复文件不再挂在主工具栏：它有自己的子页面，单独挑盘、单独扫描

        self.btn_scan = QPushButton("开始扫描")
        self.btn_scan.setObjectName("primary")
        self.btn_scan.setCursor(Qt.PointingHandCursor)
        self.btn_scan.clicked.connect(self.start_scan)

        self.btn_clean = QPushButton("一键清理")
        self.btn_clean.setObjectName("clean")
        self.btn_clean.setCursor(Qt.PointingHandCursor)
        self.btn_clean.clicked.connect(self.on_clean_clicked)

        self.btn_mem = QPushButton("清理内存")
        self.btn_mem.setObjectName("mem")
        self.btn_mem.setCursor(Qt.PointingHandCursor)
        self.btn_mem.setToolTip("交还进程工作集并裁剪系统缓存，不关闭任何程序")
        self.btn_mem.clicked.connect(self.on_mem_clicked)

        self.btn_report = QPushButton("导出报告")
        self.btn_report.setObjectName("report")
        self.btn_report.setCursor(Qt.PointingHandCursor)
        self.btn_report.clicked.connect(self.export_report)

        flow = FlowLayout(hspacing=8, vspacing=7)
        for wdg in (self.picker, self.btn_scan, self.btn_clean,
                    self.btn_mem, self.btn_report):
            flow.addWidget(wdg)
        outer.addLayout(flow)

        # 副标题行已去掉：功能在按钮上已经说清楚，作者署名放底栏，省一行高度
        self.sub_row = None
        self.lbl_sub = None
        return outer

    def _on_drives_changed(self, sel):
        """扫描范围变了：旧结果属于别的盘，直接作废，等用户重新扫描。"""
        try:
            self.mn_drive.setText(self.picker.short_text())
        except Exception:
            pass
        if not hasattr(self, "drive_box") or not hasattr(self, "status"):
            return  # 界面还没搭完（构造阶段）
        if self.survey is not None:
            self._wipe_results()
            self.status.setText("扫描范围已改为 %s，点「开始扫描」重新统计"
                                % self.picker.describe())
            self._sync_mini(force=True)
        else:
            self._render_idle_drives()
            self.status.setText("扫描范围：%s · 点「开始扫描」" % self.picker.describe())

    def _wipe_results(self):
        """清空主扫描的结果，回到「未扫描」；重复文件是独立结果，不跟着作废。"""
        self.survey = None
        for tb in (getattr(self, "tgt_table", None), getattr(self, "big_table", None)):
            try:
                tb.setRowCount(0)
            except Exception:
                pass
        for m in (getattr(self, "m_free", None),
                  getattr(self, "m_files", None), getattr(self, "m_score", None)):
            try:
                m.set("—", "")
            except Exception:
                pass
        try:
            for _tier, (val, cnt) in self.tier_rows.items():
                val.setText("—")
                cnt.setText("—")
            self.tier_bar.set([])
            self._set_progress(0, animate=False)
        except Exception:
            pass
        try:
            clear_layout(self.top_box)
        except Exception:
            pass
        # 没有结果就没法清理/导出
        for b in (getattr(self, "btn_clean", None), getattr(self, "mn_clean", None),
                  getattr(self, "btn_report", None)):
            try:
                b.setEnabled(False)
            except Exception:
                pass
        for b in (getattr(self, "btn_scan", None), getattr(self, "mn_scan", None)):
            try:
                b.setText("开始扫描")
            except Exception:
                pass
        self._show_idle()

    # ---------------- 小窗（右下角小格子） ----------------
    def _page_mini(self):
        w = QWidget()
        w.setObjectName("root")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(13, 8, 13, 9)
        lay.setSpacing(7)

        # 标题/版本/展开都在自绘标题栏里，这里直接从四项摘要开始

        # 四项摘要（2×2）
        grid = QGridLayout()
        grid.setContentsMargins(0, 1, 0, 1)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        self.mn_free = self._mini_metric(grid, 0, 0, "可释放", C_T1)
        self.mn_dup = self._mini_metric(grid, 0, 1, "重复文件", C_T2)
        self.mn_files = self._mini_metric(grid, 1, 0, "已扫描", C_ACC)
        self.mn_score = self._mini_metric(grid, 1, 1, "健康度", C_FG)
        lay.addLayout(grid)

        # 进度条：放在按钮上方，是这块小窗里最显眼的状态指示
        self.mn_pbar = SmoothBar(self, height=6, color=C_ACC, track="#1B2430", radius=3)
        self.mn_pbar.setRange(0, 100)
        lay.addWidget(self.mn_pbar)

        self.mn_status = ElideLabel("就绪")
        self.mn_status.setObjectName("miniStat")
        self.mn_status.setToolTip("完整状态见展开后的界面")
        lay.addWidget(self.mn_status)

        # 内存：细条 + 淡字，比进度条弱一档
        self.mn_mem = MiniMem()
        lay.addWidget(self.mn_mem)

        srow = QWidget()
        sl = QHBoxLayout(srow)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(7)
        self.mn_drive = QPushButton(
            self.picker.short_text() if hasattr(self, "picker") else "C 盘")
        self.mn_drive.setObjectName("drive")
        self.mn_drive.setCursor(Qt.PointingHandCursor)
        self.mn_drive.setFixedHeight(32)
        self.mn_drive.setFixedWidth(88)
        self.mn_drive.setStyleSheet("font-size:11.5px;padding:2px 5px;")
        self.mn_drive.setToolTip("选择要扫描的磁盘（U 盘不会被扫描）")
        self.mn_drive.clicked.connect(lambda: self.picker.popup_from(self.mn_drive))

        self.mn_scan = QPushButton("开始扫描")
        self.mn_scan.setObjectName("primary")
        self.mn_scan.setCursor(Qt.PointingHandCursor)
        self.mn_scan.setFixedHeight(34)
        self.mn_scan.clicked.connect(self.start_scan)
        sl.addWidget(self.mn_drive)
        sl.addWidget(self.mn_scan, 1)
        lay.addWidget(srow)

        brow = QHBoxLayout()
        brow.setSpacing(8)
        self.mn_clean = QPushButton("一键清理")
        self.mn_clean.setObjectName("clean")
        self.mn_clean.setCursor(Qt.PointingHandCursor)
        self.mn_clean.setFixedHeight(28)
        self.mn_clean.setStyleSheet("font-size:12px;padding:3px 8px;")
        self.mn_clean.clicked.connect(self.on_clean_clicked)
        self.mn_mem_btn = QPushButton("清理内存")
        self.mn_mem_btn.setObjectName("mem")
        self.mn_mem_btn.setCursor(Qt.PointingHandCursor)
        self.mn_mem_btn.setFixedHeight(28)
        self.mn_mem_btn.setStyleSheet("font-size:12px;padding:3px 8px;")
        self.mn_mem_btn.clicked.connect(self.on_mem_clicked)
        brow.addWidget(self.mn_clean, 1)
        brow.addWidget(self.mn_mem_btn, 1)
        lay.addLayout(brow)

        lay.addStretch(1)

        # 右下角署名
        foot = QHBoxLayout()
        foot.setSpacing(5)
        foot.addStretch(1)
        fl = QLabel()
        fl.setFixedSize(13, 13)
        fl.setPixmap(logo_pixmap(13))
        foot.addWidget(fl)
        fa = QLabel("作者：%s · v%s" % (APP_AUTHOR, APP_VER))
        fa.setObjectName("miniFoot")
        foot.addWidget(fa)
        lay.addLayout(foot)
        return w

    def _mini_metric(self, grid, row, col, key, color):
        box = QWidget()
        v = QHBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        k = QLabel(key)
        k.setObjectName("miniKey")
        val = QLabel("未扫描")
        val.setStyleSheet("color:%s;font-size:12.5px;" % C_MUT)
        v.addWidget(k)
        v.addStretch(1)
        v.addWidget(val)
        grid.addWidget(box, row, col)
        val._color = color
        return val

    def _tick_mem(self):
        try:
            self.mem_row.refresh()
        except Exception:
            pass
        try:
            self.mn_mem.refresh()
        except Exception:
            pass
        try:
            self._refresh_mem_page()
        except Exception:
            pass
        try:
            self._check_auto_mem_clean()
        except Exception:
            pass

    def _sync_mini(self, force=False):
        if not self.is_compact and not force:
            return
        try:
            st = self.status.text()
            # 小窗装不下完整状态：扫描完成时只留「耗时 / 文件数」，容量数字让位
            if st.startswith("扫描完成"):
                parts = st.split(" · ")
                if len(parts) > 3:
                    st = " · ".join(parts[:3])
            try:
                wid = max(180, min(self.mn_status.width(), 420))
                st = self.mn_status.fontMetrics().elidedText(st, Qt.ElideRight, wid)
            except Exception:
                pass
            if self.mn_status.text() != st:
                self.mn_status.setText(st)
            # 进度条由 _set_progress 直接同步，这里不再重复镜像（否则会打断插值）

            if self.mn_scan.text() != self.btn_scan.text():
                self.mn_scan.setText(self.btn_scan.text())
            if self.mn_clean.text() != self.btn_clean.text():
                self.mn_clean.setText(self.btn_clean.text())
            if self.mn_clean.isEnabled() != self.btn_clean.isEnabled():
                self.mn_clean.setEnabled(self.btn_clean.isEnabled())
            if self.mn_scan.isEnabled() != self.btn_scan.isEnabled():
                self.mn_scan.setEnabled(self.btn_scan.isEnabled())
            s = self.survey
            if s:
                self._mini_set(self.mn_free, fmt_size(s.sum_clean))
                self._mini_set(self.mn_files, fmt_num(s.total_files))
                self._mini_set(self.mn_score, str(s.score))
                col = C_T1 if s.score >= 85 else (C_T2 if s.score >= 60 else C_T3)
            else:
                self._mini_set(self.mn_free, "未扫描")
                self._mini_set(self.mn_files, "未扫描")
                self._mini_set(self.mn_score, "未扫描")
                col = C_FG
            # 重复文件走自己的扫描结果，不受主扫描影响
            self._mini_set(self.mn_dup,
                           fmt_size(self.dup_wasted) if self.dup_done else "未检测")
            if getattr(self, "_mini_score_col", None) != col:
                self._mini_score_col = col
                self.mn_score.setStyleSheet(
                    "color:%s;font-size:12.5px;font-weight:600;" % col)
        except Exception:
            pass

    @staticmethod
    def _mini_set(lb, text):
        if lb.text() == text:
            return
        lb.setText(text)
        col = getattr(lb, "_color", C_FG)
        lb.setStyleSheet("color:%s;font-size:12.5px;font-weight:600;" % col)

    # ---------------- 模式切换 ----------------
    def _fit_size(self, w, h):
        """把目标尺寸塞进「任务栏之外」的可用区域，任何分辨率下都不会超出屏幕。

        之前下限写死 820×540：屏幕可用高度只有 504 时，540 的高度会把底部
        状态栏和进度条顶到任务栏底下（看着就是「进度条不见了」）。
        """
        scr = QApplication.desktop().availableGeometry()
        mw, mh = 36, 22
        aw = max(560, scr.width() - mw)
        ah = max(400, scr.height() - mh)
        lo_w, lo_h = min(820, aw), min(486, ah)
        return (max(lo_w, min(w, aw)), max(lo_h, min(h, ah)))

    def _dock_bottom_right(self):
        scr = QApplication.desktop().availableGeometry()
        m = 16
        x = scr.x() + scr.width() - self.width() - m
        y = scr.y() + scr.height() - self.height() - m
        self.move(max(scr.x(), x), max(scr.y(), y))

    def _center_screen(self):
        scr = QApplication.desktop().availableGeometry()
        self.move(scr.x() + max(0, (scr.width() - self.width()) // 2),
                  scr.y() + max(0, (scr.height() - self.height()) // 2))

    def _fit_mini_height(self):
        """小窗按内容收缩到刚好合适的高度（首次布局算完后校正一次）。"""
        if not self.is_compact:
            return
        try:
            h = self.page_mini.sizeHint().height() + TB_H + 2
            if 220 <= h <= 700 and abs(h - self.height()) > 3:
                self.resize(self.width(), h)
                self._dock_bottom_right()
        except Exception:
            pass

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        try:
            show_sub = self.is_compact or self.height() >= 690 + TB_H
            if self.sub_row is not None and self.sub_row.isVisible() != show_sub:
                self.sub_row.setVisible(show_sub)
        except Exception:
            pass

    # ---------------- 形态切换（带几何动画） ----------------
    def _shape_geometry(self, compact):
        """算出某种形态下窗口应该占据的矩形（含标题栏高度）。"""
        scr = QApplication.desktop().availableGeometry()
        if compact:
            tw = min(368, max(300, scr.width() - 24))
            hint = self.page_mini.sizeHint().height()
            th = max(258, min(hint + TB_H + 2, 620 + TB_H))
            th = min(th, scr.height() - 24)
            m = 16
            x = max(scr.x(), scr.x() + scr.width() - tw - m)
            y = max(scr.y(), scr.y() + scr.height() - th - m)
        else:
            tw, th = self._fit_size(FULL_W, FULL_H)
            x = scr.x() + max(0, (scr.width() - tw) // 2)
            y = scr.y() + max(0, (scr.height() - th) // 2)
        return QRect(int(x), int(y), int(tw), int(th))

    def _restore_hidden(self):
        p = getattr(self, "_hidden_page", None)
        if p is not None:
            self._hidden_page = None
            try:
                p.setVisible(True)
            except Exception:
                pass

    def _animate_geometry(self, target, ms=210):
        try:
            self._restore_hidden()
            if self._geom_anim is not None:
                self._geom_anim.stop()
            # 展开时把完整页先藏起来：动画每帧 resize 都会触发表格重排，
            # 200ms 里重画十几次就是「卡卡的」来源。收起时小窗很轻，不用藏。
            if not self.is_compact:
                self.page_full.setVisible(False)
                self._hidden_page = self.page_full
            a = QPropertyAnimation(self, b"geometry", self)
            a.setDuration(int(ms))
            a.setStartValue(self.geometry())
            a.setEndValue(target)
            a.setEasingCurve(QEasingCurve.OutQuint)
            a.finished.connect(self._on_geom_done)
            self._geom_anim = a
            self._animating = True
            a.start()
            return True
        except Exception:
            self._animating = False
            self._restore_hidden()
            self.setGeometry(target)
            return False

    def _on_geom_done(self):
        self._animating = False
        p = getattr(self, "_hidden_page", None)
        if p is not None:
            self._hidden_page = None
            try:
                p.setVisible(True)
                fade_in(p, 170, start=0.45)
            except Exception:
                pass
        if self.is_compact:
            self._fit_mini_height()

    def set_compact(self, on, animate=True):
        on = bool(on)
        self.is_compact = on
        # 镜像定时器只在小窗模式运行；完整界面下停掉，省掉每 400ms 的主线程唤醒
        try:
            if on and not self.sync_timer.isActive():
                self.sync_timer.start()
            elif not on and self.sync_timer.isActive():
                self.sync_timer.stop()
        except Exception:
            pass
        self._restore_hidden()
        # 无边框窗口没有拖边缩放，最小尺寸只用来兜底，切换时不再改动它
        self.root_stack.setCurrentIndex(0 if on else 1)
        try:
            self.btn_compact.setText("展开" if on else "收起")
            self.btn_compact.setFixedWidth(48 if on else 52)
            self.titlebar.set_compact_look(on)
        except Exception:
            pass

        target = self._shape_geometry(on)
        can_anim = bool(animate and self.isVisible() and not self._animating)
        if can_anim:
            self._animate_geometry(target)
        else:
            self.setGeometry(target)

        if on:
            self._sync_mini(force=True)
            self.mn_mem.refresh()
            if not can_anim:
                fade_in(self.page_mini, 180, start=0.4)
            self.setWindowTitle("%s v%s · %s" % (APP_NAME, APP_VER, APP_AUTHOR))
        else:
            if not can_anim:
                fade_in(self.page_full, 200, start=0.35)
            self.setWindowTitle("%s v%s  ·  by %s" % (APP_NAME, APP_VER, APP_AUTHOR))

    # ---------------- 数据卡片 ----------------
    def _build_stats(self):
        lay = QHBoxLayout()
        lay.setSpacing(12)
        self.m_free = Metric("可安全释放", "未扫描", C_T1, "缓存与临时文件")
        self.m_dup = Metric("重复文件", "未检测", C_T2, "到「重复文件」页单独查找")
        self.m_files = Metric("已扫描文件", "未扫描", C_ACC, "所选磁盘")
        self.m_score = Metric("磁盘健康度", "未扫描", C_FG, "满分 100")
        for m in (self.m_free, self.m_dup, self.m_files, self.m_score):
            lay.addWidget(m, 1)
        return lay

    # ---------------- 概览 ----------------
    def _page_overview(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        self.drive_box = QVBoxLayout()
        self.drive_box.setSpacing(8)
        lay.addLayout(self.drive_box)

        self.mem_row = MemRow()
        lay.addWidget(self.mem_row)

        row = QHBoxLayout()
        row.setSpacing(12)

        left = Card()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(10)
        t1 = QLabel("清理等级构成")
        t1.setObjectName("sectT")
        ll.addWidget(t1)
        self.tier_rows = {}
        tier_names = []
        for tier, name, desc, col in (
                (1, "T1 系统缓存", "临时文件 / 日志 / 转储，删了自动重建", C_T1),
                (2, "T2 应用缓存", "浏览器 / 软件 / 开发工具缓存", C_T2),
                (3, "T3 系统级", "旧系统 / 索引 / 事件日志，默认不动", C_T3)):
            line = QHBoxLayout()
            line.setSpacing(10)
            dot = QLabel()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet("background:%s;border-radius:4px;" % col)
            nm = QLabel(name)
            nm.setMinimumWidth(84)
            nm.setStyleSheet("font-size:12px;")
            tier_names.append(nm)
            val = QLabel("—")
            val.setStyleSheet("color:%s;font-size:13px;font-weight:600;" % col)
            cnt = QLabel("")
            cnt.setObjectName("dim")
            line.addWidget(dot)
            line.addWidget(nm)
            line.addWidget(val)
            line.addStretch(1)
            line.addWidget(cnt)
            ll.addLayout(line)
            self.tier_rows[tier] = (val, cnt)
        self._tier_names = tier_names
        self._fit_tier_names()
        ll.addSpacing(2)
        self.tier_bar = StackBar()
        ll.addWidget(self.tier_bar)
        ll.addSpacing(4)
        self.overview_note = QLabel("尚未扫描")
        self.overview_note.setObjectName("dim")
        self.overview_note.setWordWrap(True)
        ll.addWidget(self.overview_note)
        ll.addStretch(1)
        row.addWidget(left, 3)

        right = Card()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 14, 16, 14)
        rl.setSpacing(7)
        head = QHBoxLayout()
        t2 = QLabel("占空间最多的项")
        t2.setObjectName("sectT")
        head.addWidget(t2)
        head.addStretch(1)
        self.top_hint = QLabel("")
        self.top_hint.setObjectName("dim")
        head.addWidget(self.top_hint)
        rl.addLayout(head)
        self.top_box = QVBoxLayout()
        self.top_box.setSpacing(6)
        rl.addLayout(self.top_box)
        rl.addStretch(1)
        self.quick = QLabel("扫描后给出结论")
        self.quick.setWordWrap(True)
        self.quick.setStyleSheet("color:%s;font-size:12.5px;" % C_DIM)
        rl.addWidget(self.quick)
        row.addWidget(right, 4)

        lay.addLayout(row, 1)

        # 小屏幕上放不下时可滚动，而不是被窗口硬裁掉
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        sa.setWidget(w)
        # 滚动区默认会用调色板的浅色底，卡片圆角处会露出白边 —— 这里压成透明
        sa.viewport().setAutoFillBackground(False)
        sa.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }")
        sa.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        return sa

    def _fit_tier_names(self):
        """三种等级的标签宽度对齐到最宽的那个（英文比中文长，不能写死）。"""
        names = getattr(self, "_tier_names", None)
        if not names:
            return
        w = max(n.sizeHint().width() for n in names) + 4
        for n in names:
            n.setFixedWidth(w)

    # ---------------- 可清理项 ----------------
    def _page_targets(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_tgt = ElideLabel("等待扫描")
        self.lbl_tgt.setObjectName("dim")
        bar.addWidget(self.lbl_tgt, 1)

        self.btn_detail = QPushButton("查看明细")
        self.btn_detail.setCursor(Qt.PointingHandCursor)
        self.btn_detail.setToolTip("拆成单个文件，逐个勾选（双击行也可以）")
        self.btn_detail.clicked.connect(self.open_target_detail)
        bar.addWidget(self.btn_detail)

        self.cb_auto = QCheckBox("自动发现项")
        self.cb_auto.setChecked(True)
        self.cb_auto.stateChanged.connect(self._fill_target_table)
        bar.addWidget(self.cb_auto)

        for text, tier in (("T1", 1), ("T2", 2), ("T3", 3)):
            b = QPushButton(text)
            b.setFixedWidth(46)
            b.clicked.connect(lambda _, t=tier: self._toggle_tier(t))
            bar.addWidget(b)
        lay.addLayout(bar)

        self.tgt_table = make_table(
            ["", "名称", "大小", "等级", "说明"], [34, 210, 88, 52])
        self.tgt_table.setTextElideMode(Qt.ElideRight)
        self.tgt_table.itemChanged.connect(self._on_tgt_item_changed)
        self.tgt_table.itemDoubleClicked.connect(lambda *_: self.open_target_detail())
        lay.addWidget(self.tgt_table, 1)
        return w

    # ---------------- 重复文件 ----------------
    def _page_dups(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        # 第一行：说明 + 这一页自己的扫描范围 + 开始查找 + 删除
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_dup = ElideLabel("重复文件单独扫描，和磁盘扫描互不影响")
        self.lbl_dup.setObjectName("dim")
        bar.addWidget(self.lbl_dup, 1)

        self.dup_picker = DrivePicker()
        self.dup_picker.setToolTip("选择要查找重复文件的磁盘\n只列本机内置固定盘")
        self.dup_picker.changed.connect(self._on_dup_drives_changed)
        bar.addWidget(self.dup_picker)

        self.btn_dup_scan = QPushButton("开始查找")
        self.btn_dup_scan.setObjectName("primary")
        self.btn_dup_scan.setCursor(Qt.PointingHandCursor)
        self.btn_dup_scan.setFixedWidth(94)
        self.btn_dup_scan.clicked.connect(self.start_dup_scan)
        bar.addWidget(self.btn_dup_scan)

        self.btn_dup_del = QPushButton("删除选中副本")
        self.btn_dup_del.setObjectName("danger")
        self.btn_dup_del.setCursor(Qt.PointingHandCursor)
        self.btn_dup_del.setEnabled(False)
        self.btn_dup_del.clicked.connect(self.on_del_dups)
        bar.addWidget(self.btn_dup_del)
        lay.addLayout(bar)

        # 独立进度条：4px，只反映重复文件这一条线
        self.dup_bar = SmoothBar(self, height=4, color=C_T2, track="#1B2230", radius=2)
        self.dup_bar.setRange(0, 100)
        lay.addWidget(self.dup_bar)

        self.dup_tree = QTreeWidget()
        self.dup_tree.setHeaderLabels(["文件 / 分组", "大小", "位置", "可回收"])
        self.dup_tree.setColumnWidth(0, 560)
        self.dup_tree.setColumnWidth(1, 84)
        self.dup_tree.setColumnWidth(2, 150)
        self.dup_tree.setColumnWidth(3, 110)
        self.dup_tree.setAlternatingRowColors(False)
        self.dup_tree.setRootIsDecorated(True)
        self.dup_tree.setTextElideMode(Qt.ElideMiddle)
        self.dup_tree.itemChanged.connect(self._on_dup_item_changed)
        lay.addWidget(self.dup_tree, 1)
        return w

    # ---------------- 大文件 ----------------
    def _page_big(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_big = ElideLabel("勾选后点「删除选中」")
        self.lbl_big.setObjectName("dim")
        bar.addWidget(self.lbl_big, 1)
        self.btn_big_all = QPushButton("全选")
        self.btn_big_all.setFixedWidth(62)
        self.btn_big_all.clicked.connect(lambda: self._check_all_big(True))
        bar.addWidget(self.btn_big_all)
        self.btn_big_none = QPushButton("全不选")
        self.btn_big_none.setFixedWidth(78)
        self.btn_big_none.clicked.connect(lambda: self._check_all_big(False))
        bar.addWidget(self.btn_big_none)
        self.btn_big_del = QPushButton("删除选中")
        self.btn_big_del.setObjectName("danger")
        self.btn_big_del.setCursor(Qt.PointingHandCursor)
        self.btn_big_del.clicked.connect(self.on_del_big)
        bar.addWidget(self.btn_big_del)
        lay.addLayout(bar)

        self.big_table = make_table(["", "大小", "路径", "修改时间"], [34, 88, 0, 104])
        self.big_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.big_table.itemChanged.connect(lambda *_: self._refresh_big_count())
        lay.addWidget(self.big_table, 1)
        return w

    # ==================================================================
    #  磁盘工具：碎片整理 / 分区管理 / 磁盘健康 / 深度清理
    # ==================================================================
    def _tool_log(self):
        box = QTextBrowser()
        box.setOpenExternalLinks(False)
        box.setFrameShape(QFrame.NoFrame)
        box.setFixedHeight(96)
        box.setStyleSheet(
            "QTextBrowser{background:#0B1016;border:1px solid #1E2733;"
            "border-radius:9px;padding:6px 8px;color:#8A97A8;font-size:11.5px;}")
        return box

    def _log_line(self, box, text):
        try:
            box.append(text.replace("<", "&lt;"))
        except Exception:
            pass

    # ---------------- 碎片整理 ----------------
    def _page_defrag(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_defrag = ElideLabel("机械盘整理碎片可加快读取；固态盘只需发 TRIM 信号，Windows 一般会自动处理")
        self.lbl_defrag.setObjectName("dim")
        bar.addWidget(self.lbl_defrag, 1)

        self.btn_df_analyze = QPushButton("分析碎片")
        self.btn_df_analyze.setObjectName("primary")
        self.btn_df_analyze.setCursor(Qt.PointingHandCursor)
        self.btn_df_analyze.clicked.connect(self.on_defrag_analyze)
        bar.addWidget(self.btn_df_analyze)

        self.btn_df_run = QPushButton("开始优化")
        self.btn_df_run.setObjectName("clean")
        self.btn_df_run.setCursor(Qt.PointingHandCursor)
        self.btn_df_run.clicked.connect(self.on_defrag_run)
        bar.addWidget(self.btn_df_run)

        self.btn_df_stop = QPushButton("取消")
        self.btn_df_stop.setFixedWidth(64)
        self.btn_df_stop.setVisible(False)
        self.btn_df_stop.clicked.connect(self.on_defrag_stop)
        bar.addWidget(self.btn_df_stop)
        lay.addLayout(bar)

        self.defrag_table = make_table(
            ["", "盘", "介质", "文件系统", "总容量", "可用", "碎片率", "状态", "建议"],
            [34, 56, 72, 80, 92, 92, 72, 90])
        lay.addWidget(self.defrag_table, 1)

        self.defrag_log = self._tool_log()
        lay.addWidget(self.defrag_log)
        return w

    def _load_defrag(self):
        # 介质类型与容量要查 WMI，开销较大。放后台线程，别卡住导航切换。
        if getattr(self, "_defrag_loading", False):
            return
        self._defrag_loading = True

        def job(emit, stop):
            rows = []
            try:
                media = engine.drive_media()
            except Exception:
                media = {}
            for L in engine.fixed_drives():
                if stop():
                    break
                cap, free = engine.drive_space(L)
                m = media.get(L, {})
                rows.append(dict(letter=L, media=m.get("media", ""),
                                 bus=m.get("bus", ""), fs=m.get("fs", ""),
                                 cap=cap, free=free, pct=None))
            return rows

        self._defrag_load_worker = ToolWorker(job, self)
        self._defrag_load_worker.done.connect(self._on_defrag_loaded)
        self._defrag_load_worker.start()

    def _on_defrag_loaded(self, rows):
        self._defrag_loading = False
        self._defrag_rows = rows or []
        self._fill_defrag()

    def _fill_defrag(self):
        rows = getattr(self, "_defrag_rows", [])
        t = self.defrag_table
        t.blockSignals(True)
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            ssd = engine.is_ssd_media(r["media"])
            kind = "SSD" if ssd else ("HDD" if r["media"] else "—")
            # 勾选列
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Checked if not ssd else Qt.Unchecked)
            t.setItem(i, 0, chk)
            name = QTableWidgetItem("%s 盘" % r["letter"])
            name.setData(Qt.UserRole, r["letter"])
            t.setItem(i, 1, name)
            t.setItem(i, 2, QTableWidgetItem(kind))
            t.setItem(i, 3, QTableWidgetItem(r["fs"] or "—"))
            t.setItem(i, 4, QTableWidgetItem(fmt_size(r["cap"])))
            t.setItem(i, 5, QTableWidgetItem(fmt_size(r["free"])))
            pct = QTableWidgetItem("—" if r["pct"] is None else "%d%%" % r["pct"])
            pct.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if r["pct"] is not None:
                pct.setForeground(QColor(C_T3 if r["pct"] >= 10 else (C_T2 if r["pct"] >= 5 else C_T1)))
            t.setItem(i, 6, pct)
            # 状态列：一眼看出需不需要动手
            if ssd:
                st = QTableWidgetItem("SSD 自动 TRIM")
                st.setForeground(QColor(C_T1))
            elif r["pct"] is None:
                st = QTableWidgetItem("未分析")
                st.setForeground(QColor(C_DIM))
            elif r["pct"] >= 10:
                st = QTableWidgetItem("建议优化")
                st.setForeground(QColor(C_T3))
            elif r["pct"] >= 5:
                st = QTableWidgetItem("可以优化")
                st.setForeground(QColor(C_T2))
            else:
                st = QTableWidgetItem("状态良好")
                st.setForeground(QColor(C_T1))
            t.setItem(i, 7, st)
            tip = QTableWidgetItem("TRIM（/L）" if ssd else "整理碎片（/O）")
            tip.setForeground(QColor(C_DIM))
            t.setItem(i, 8, tip)
            for c in range(9):
                it = t.item(i, c)
                if it:
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        t.blockSignals(False)
        # 更新顶部说明
        hdd = [r for r in rows if not engine.is_ssd_media(r["media"])]
        need = [r for r in hdd if r.get("pct") is not None and r["pct"] >= 5]
        if hdd and not any(r.get("pct") is not None for r in hdd):
            self.lbl_defrag.setText("共 %d 块机械盘 · %d 块固态盘 · 先点「分析碎片」查看碎片率"
                                    % (len(hdd), len(rows) - len(hdd)))
        elif need:
            self.lbl_defrag.setText("%d 块盘建议优化（碎片率 ≥ 5%%）· %d 块固态盘无需手动整理"
                                    % (len(need), len(rows) - len(hdd)))
        else:
            self.lbl_defrag.setText("机械盘整理碎片可加快读取；固态盘只需发 TRIM 信号")

    def _defrag_sel(self):
        rs = getattr(self, "_defrag_rows", [])
        out = []
        for i in range(self.defrag_table.rowCount()):
            it = self.defrag_table.item(i, 0)
            if it is not None and it.checkState() == Qt.Checked:
                if 0 <= i < len(rs):
                    out.append(rs[i])
        return out

    def on_defrag_analyze(self):
        if self._tool_busy():
            return
        rows = self._defrag_sel() or getattr(self, "_defrag_rows", [])
        letters = [r["letter"] for r in rows]
        if not letters:
            return
        self._defrag_busy(True)
        self._log_line(self.defrag_log, "开始分析 %s…" % drive_text(letters))

        def job(emit, stop):
            out = {}
            for L in letters:
                if stop():
                    break
                emit("分析 %s 盘…" % L)
                pct, _ = engine.defrag_analyze(L)
                out[L] = pct
            return out

        self._tool = ToolWorker(job, self)
        self._tool.line.connect(lambda s: self._log_line(self.defrag_log, s))
        self._tool.done.connect(self._on_defrag_analyzed)
        self._tool.start()

    def _on_defrag_analyzed(self, res):
        self._defrag_busy(False)
        if isinstance(res, dict):
            for r in getattr(self, "_defrag_rows", []):
                if r["letter"] in res:
                    r["pct"] = res[r["letter"]]
            self._fill_defrag()
            self._log_line(self.defrag_log, "分析完成")

    def on_defrag_run(self):
        if self._tool_busy():
            return
        rows = self._defrag_sel()
        if not rows:
            QMessageBox.information(self, "没有选中", "先在列表里勾选要优化的盘。")
            return
        if len(rows) == 1:
            r = rows[0]
            ssd = engine.is_ssd_media(r["media"])
            head = ("将对 <b>%s 盘</b>执行 TRIM 优化。" if ssd
                    else "将对 <b>%s 盘</b>执行碎片整理。") % r["letter"]
            tail = ("固态盘不做碎片整理，只告诉主控哪些块可以回收。" if ssd
                    else "机械盘会移动文件位置，过程可能持续几分钟，期间别断电。")
            msg = "%s<br><br><span style='color:#8A97A8'>%s</span>" % (head, tail)
        else:
            letters = [r["letter"] for r in rows]
            msg = ("将依次优化 <b>%s</b> 共 %d 块盘。<br><br>"
                   "<span style='color:#8A97A8'>机械盘会移动文件位置，过程可能持续几分钟；"
                   "固态盘只发 TRIM 信号。期间别断电。</span>"
                   % (drive_text(letters), len(rows)))
        box = MsgBox(self)
        box.setWindowTitle("确认优化")
        box.setIcon(MsgBox.Question)
        box.setText(msg)
        box.addButton("开始", MsgBox.AcceptRole)
        box.addButton("取消", MsgBox.RejectRole)
        if box.exec_() != QDialog.Accepted:
            return
        self._defrag_busy(True)
        letters = [r["letter"] for r in rows]

        def job(emit, stop):
            out = {}
            for r in rows:
                if stop():
                    break
                ssd = engine.is_ssd_media(r["media"])
                emit("> defrag %s: /%s" % (r["letter"], "L" if ssd else "O"))
                out[r["letter"]] = engine.defrag_run(r["letter"], emit, stop, ssd=ssd)
            return out

        self._tool = ToolWorker(job, self)
        self._tool.line.connect(lambda s: self._log_line(self.defrag_log, s))
        self._tool.done.connect(self._on_defrag_done)
        self._tool.start()

    def _on_defrag_done(self, res):
        self._defrag_busy(False)
        if isinstance(res, dict):
            for L, rc in res.items():
                self._log_line(self.defrag_log,
                               "%s 盘完成（退出码 %s）" % (L, rc) if rc == 0
                               else "%s 盘结束（退出码 %s）" % (L, rc))
        else:
            self._log_line(self.defrag_log,
                           "完成（退出码 %s）" % res if res == 0
                           else "结束（退出码 %s）" % res)
        self._load_defrag()

    def on_defrag_stop(self):
        if self._tool is not None:
            self._tool.stop()

    def _defrag_busy(self, on):
        self.btn_df_analyze.setEnabled(not on)
        self.btn_df_run.setEnabled(not on)
        self.btn_df_stop.setVisible(on)

    # ---------------- 内存管理 ----------------
    def _page_memmanage(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        # 实时内存占用
        top = QFrame()
        top.setObjectName("card")
        tl = QVBoxLayout(top)
        tl.setContentsMargins(16, 12, 16, 12)
        tl.setSpacing(8)
        h = QHBoxLayout()
        h.setSpacing(8)
        k = QLabel("物理内存")
        k.setObjectName("sectT")
        h.addWidget(k)
        h.addStretch(1)
        self.mm_pct = QLabel("—")
        self.mm_pct.setStyleSheet("color:%s;font-size:13px;font-weight:600;" % C_FG)
        h.addWidget(self.mm_pct)
        tl.addLayout(h)
        self.mm_bar = SmoothBar(self, height=9, color=C_ACC, track="#1B2230", radius=4.5)
        self.mm_bar.setRange(0, 1000)
        tl.addWidget(self.mm_bar)
        self.mm_detail = QLabel("—")
        self.mm_detail.setObjectName("dim")
        tl.addWidget(self.mm_detail)
        lay.addWidget(top)

        # 自动清理
        auto = QFrame()
        auto.setObjectName("card")
        al = QVBoxLayout(auto)
        al.setContentsMargins(16, 12, 16, 14)
        al.setSpacing(10)
        at = QLabel("自动清理")
        at.setObjectName("sectT")
        al.addWidget(at)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.setColumnStretch(0, 1)
        self.mm_auto_pct_cb = QCheckBox("内存占用超过以下值时清理：")
        grid.addWidget(self.mm_auto_pct_cb, 0, 0)
        self.mm_auto_pct_spin = QSpinBox()
        self.mm_auto_pct_spin.setRange(1, 100)
        self.mm_auto_pct_spin.setSuffix(" %")
        self.mm_auto_pct_spin.setFixedWidth(92)
        self.mm_auto_pct_spin.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grid.addWidget(self.mm_auto_pct_spin, 0, 1)
        self.mm_min_lbl = QLabel("分钟")
        self.mm_min_lbl.setObjectName("dim")
        self.mm_min_lbl.setFixedWidth(34)
        grid.addWidget(self.mm_min_lbl, 1, 2)

        self.mm_auto_interval_cb = QCheckBox("每隔指定时间清理：")
        grid.addWidget(self.mm_auto_interval_cb, 1, 0)
        self.mm_auto_interval_spin = QSpinBox()
        self.mm_auto_interval_spin.setRange(1, 1440)
        self.mm_auto_interval_spin.setFixedWidth(92)
        self.mm_auto_interval_spin.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        grid.addWidget(self.mm_auto_interval_spin, 1, 1)
        al.addLayout(grid)

        self.mm_auto_hint = QLabel("满足条件时在后台自动清理，不弹窗打扰；两次清理至少间隔 30 秒。")
        self.mm_auto_hint.setObjectName("dim")
        self.mm_auto_hint.setWordWrap(True)
        al.addWidget(self.mm_auto_hint)
        lay.addWidget(auto)

        # 全局快捷键
        hk = QFrame()
        hk.setObjectName("card")
        hl = QVBoxLayout(hk)
        hl.setContentsMargins(16, 12, 16, 14)
        hl.setSpacing(10)
        ht = QLabel("全局快捷键")
        ht.setObjectName("sectT")
        hl.addWidget(ht)

        hrow = QHBoxLayout()
        hrow.setSpacing(8)
        self.mm_hotkey_cb = QCheckBox("清理内存：")
        hrow.addWidget(self.mm_hotkey_cb)
        hrow.addStretch(1)
        self.mm_hotkey_btn = QPushButton("Ctrl + F1")
        self.mm_hotkey_btn.setObjectName("keybtn")
        self.mm_hotkey_btn.setCursor(Qt.PointingHandCursor)
        self.mm_hotkey_btn.setMinimumWidth(132)
        self.mm_hotkey_btn.setToolTip("点击后按下新的快捷键")
        self.mm_hotkey_btn.clicked.connect(self._begin_hotkey_capture)
        hrow.addWidget(self.mm_hotkey_btn)
        self.mm_hotkey_reset = QPushButton("重置")
        self.mm_hotkey_reset.setObjectName("keybtn")
        self.mm_hotkey_reset.setCursor(Qt.PointingHandCursor)
        self.mm_hotkey_reset.setToolTip("恢复默认快捷键 Ctrl + F1")
        self.mm_hotkey_reset.clicked.connect(self._reset_hotkey)
        hrow.addWidget(self.mm_hotkey_reset)
        hl.addLayout(hrow)

        self.mm_hotkey_hint = QLabel("点击快捷键按钮后按下按键或组合键；Esc 取消，Enter 或点击空白处确认。")
        self.mm_hotkey_hint.setObjectName("dim")
        self.mm_hotkey_hint.setWordWrap(True)
        hl.addWidget(self.mm_hotkey_hint)
        lay.addWidget(hk)

        brow = QHBoxLayout()
        brow.addStretch(1)
        self.mm_clean_btn = QPushButton("立即清理…")
        self.mm_clean_btn.setObjectName("primary")
        self.mm_clean_btn.setCursor(Qt.PointingHandCursor)
        self.mm_clean_btn.clicked.connect(self.on_mem_clicked)
        brow.addWidget(self.mm_clean_btn)
        lay.addLayout(brow)
        lay.addStretch(1)

        # 初始值（先阻断信号，避免加载时触发保存/注册）
        cfg = self._mem_cfg
        for wd in (self.mm_auto_pct_cb, self.mm_auto_interval_cb, self.mm_hotkey_cb):
            wd.blockSignals(True)
        self.mm_auto_pct_cb.setChecked(bool(cfg.get("auto_pct_on", True)))
        self.mm_auto_pct_spin.blockSignals(True)
        self.mm_auto_pct_spin.setValue(int(cfg.get("auto_pct", 90)))
        self.mm_auto_pct_spin.blockSignals(False)
        self.mm_auto_interval_cb.setChecked(bool(cfg.get("auto_interval_on", True)))
        self.mm_auto_interval_spin.blockSignals(True)
        self.mm_auto_interval_spin.setValue(int(cfg.get("auto_interval_min", 15)))
        self.mm_auto_interval_spin.blockSignals(False)
        self.mm_hotkey_cb.setChecked(bool(cfg.get("hotkey_on", False)))
        for wd in (self.mm_auto_pct_cb, self.mm_auto_interval_cb, self.mm_hotkey_cb):
            wd.blockSignals(False)
        self._hotkey_capturing = False
        self._hotkey_pending = None
        self._hotkey_old = str(cfg.get("hotkey", "Ctrl+F1"))
        self._update_hotkey_btn_text()

        self.mm_auto_pct_cb.toggled.connect(self._on_mem_cfg_changed)
        self.mm_auto_pct_spin.valueChanged.connect(self._on_mem_cfg_changed)
        self.mm_auto_interval_cb.toggled.connect(self._on_mem_cfg_changed)
        self.mm_auto_interval_spin.valueChanged.connect(self._on_mem_cfg_changed)
        self.mm_hotkey_cb.toggled.connect(self._on_hotkey_changed)

        self._refresh_mem_page()
        QTimer.singleShot(0, lambda: self._apply_hotkey_registration(False))
        return w

    def _load_mem_cfg(self):
        cfg = dict(MEM_CFG_DEFAULT)
        try:
            path = mem_cfg_path()
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    if isinstance(data.get("auto_pct_on"), bool):
                        cfg["auto_pct_on"] = data["auto_pct_on"]
                    if isinstance(data.get("auto_interval_on"), bool):
                        cfg["auto_interval_on"] = data["auto_interval_on"]
                    if isinstance(data.get("hotkey_on"), bool):
                        cfg["hotkey_on"] = data["hotkey_on"]
                    try:
                        cfg["auto_pct"] = max(1, min(100, int(data.get("auto_pct", cfg["auto_pct"]))))
                    except Exception:
                        pass
                    try:
                        cfg["auto_interval_min"] = max(1, min(1440, int(data.get("auto_interval_min", cfg["auto_interval_min"]))))
                    except Exception:
                        pass
                    if isinstance(data.get("hotkey"), str) and data["hotkey"]:
                        cfg["hotkey"] = data["hotkey"]
        except Exception:
            pass
        self._mem_cfg = cfg

    def _save_mem_cfg(self):
        try:
            path = mem_cfg_path()
            d = os.path.dirname(path)
            if d and not os.path.isdir(d):
                os.makedirs(d)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._mem_cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _on_mem_cfg_changed(self, *args):
        try:
            self._mem_cfg["auto_pct_on"] = bool(self.mm_auto_pct_cb.isChecked())
            self._mem_cfg["auto_pct"] = int(self.mm_auto_pct_spin.value())
            self._mem_cfg["auto_interval_on"] = bool(self.mm_auto_interval_cb.isChecked())
            self._mem_cfg["auto_interval_min"] = int(self.mm_auto_interval_spin.value())
            self._save_mem_cfg()
        except Exception:
            pass

    def _on_hotkey_changed(self, *args):
        try:
            self._mem_cfg["hotkey_on"] = bool(self.mm_hotkey_cb.isChecked())
            self._save_mem_cfg()
        except Exception:
            pass
        self._apply_hotkey_registration(True)

    @staticmethod
    def _format_hotkey(s):
        return (s or "").replace("+", " + ")

    def _update_hotkey_btn_text(self, text=None):
        try:
            if text is None:
                text = str(self._mem_cfg.get("hotkey", "Ctrl+F1"))
            self.mm_hotkey_btn.setText(self._format_hotkey(text))
        except Exception:
            pass

    def _hotkey_capture_cleanup(self):
        self._hotkey_capturing = False
        self._hotkey_pending = None
        try:
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
        except Exception:
            pass
        try:
            self.mm_hotkey_btn.setStyleSheet("")
        except Exception:
            pass

    def _begin_hotkey_capture(self, *args):
        if getattr(self, "_hotkey_capturing", False):
            return
        self._hotkey_capturing = True
        self._hotkey_pending = None
        self._hotkey_old = str(self._mem_cfg.get("hotkey", "Ctrl+F1"))
        try:
            self.mm_hotkey_btn.setText("请按快捷键…")
            self.mm_hotkey_btn.setStyleSheet(
                "QPushButton#keybtn { border: 1px solid %s; background: #16233A; }" % C_ACC)
            self.mm_hotkey_hint.setText("按下新的按键或组合键；Esc 取消，Enter 或点击空白处确认。")
            self.mm_hotkey_btn.setFocus(Qt.OtherFocusReason)
            app = QApplication.instance()
            if app is not None:
                app.installEventFilter(self)
        except Exception:
            self._finish_hotkey_capture(False)

    def _finish_hotkey_capture(self, confirm):
        if not getattr(self, "_hotkey_capturing", False):
            return
        pending = self._hotkey_pending
        old = self._hotkey_old
        self._hotkey_capture_cleanup()
        new = pending if (confirm and pending) else None
        if new and new != old:
            self._mem_cfg["hotkey"] = new
            self._save_mem_cfg()
            if self._mem_cfg.get("hotkey_on"):
                if not self._apply_hotkey_registration(True):
                    self._mem_cfg["hotkey"] = old
                    self._set_hotkey_checked(True)
                    self._apply_hotkey_registration(False)
            else:
                self._apply_hotkey_registration(False)
        else:
            self._apply_hotkey_registration(False)
        self._update_hotkey_btn_text()

    def _reset_hotkey(self, *args):
        if getattr(self, "_hotkey_capturing", False):
            self._hotkey_capture_cleanup()
        old = str(self._mem_cfg.get("hotkey", "Ctrl+F1"))
        was_on = bool(self._mem_cfg.get("hotkey_on"))
        self._mem_cfg["hotkey"] = "Ctrl+F1"
        self._save_mem_cfg()
        self._update_hotkey_btn_text()
        if was_on and old != "Ctrl+F1" and not self._apply_hotkey_registration(True):
            self._mem_cfg["hotkey"] = old
            self._set_hotkey_checked(True)
            self._apply_hotkey_registration(False)
            self._update_hotkey_btn_text()
            return
        self._apply_hotkey_registration(True)

    def eventFilter(self, obj, ev):
        if not getattr(self, "_hotkey_capturing", False):
            return super().eventFilter(obj, ev)
        et = ev.type()
        if et == QEvent.KeyPress:
            key = int(ev.key())
            if key == int(Qt.Key_Escape):
                self._finish_hotkey_capture(False)
                return True
            if key in (int(Qt.Key_Return), int(Qt.Key_Enter)):
                self._finish_hotkey_capture(True)
                return True
            if key in (int(Qt.Key_Control), int(Qt.Key_Shift), int(Qt.Key_Alt),
                       int(Qt.Key_Meta), int(Qt.Key_AltGr),
                       int(Qt.Key_Super_L), int(Qt.Key_Super_R),
                       int(Qt.Key_Hyper_L), int(Qt.Key_Hyper_R)):
                return True
            mods = int(ev.modifiers()) & (int(Qt.ShiftModifier) | int(Qt.ControlModifier)
                                          | int(Qt.AltModifier) | int(Qt.MetaModifier))
            qs = QKeySequence(mods | key)
            if qs.isEmpty() or parse_hotkey(qs) is None:
                try:
                    self.mm_hotkey_hint.setText("这个按键不支持作为全局快捷键，请换一个。")
                except Exception:
                    pass
                return True
            self._hotkey_pending = qs.toString()
            try:
                self.mm_hotkey_btn.setText(self._format_hotkey(self._hotkey_pending))
                self.mm_hotkey_hint.setText("按下新的按键或组合键；Esc 取消，Enter 或点击空白处确认。")
            except Exception:
                pass
            return True
        if et == QEvent.KeyRelease:
            return True
        if et == QEvent.MouseButtonPress:
            if obj is self.mm_hotkey_btn:
                return True
            if obj is self.mm_hotkey_reset:
                return False
            self._finish_hotkey_capture(True)
            return False
        if et == QEvent.WindowDeactivate and obj is self:
            self._finish_hotkey_capture(True)
            return False
        return super().eventFilter(obj, ev)

    def _unregister_hotkey(self):
        if getattr(self, "_hotkey_registered", False):
            try:
                u32 = ctypes.windll.user32
                u32.UnregisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int]
                u32.UnregisterHotKey(ctypes.c_void_p(int(self.winId())), HOTKEY_ID)
            except Exception:
                pass
            self._hotkey_registered = False

    def _set_hotkey_checked(self, on):
        try:
            self.mm_hotkey_cb.blockSignals(True)
            self.mm_hotkey_cb.setChecked(bool(on))
            self.mm_hotkey_cb.blockSignals(False)
            self._mem_cfg["hotkey_on"] = bool(on)
            self._save_mem_cfg()
        except Exception:
            pass

    def _apply_hotkey_registration(self, show_error=False):
        self._unregister_hotkey()
        if not self._mem_cfg.get("hotkey_on"):
            try:
                self.mm_hotkey_hint.setText("点击快捷键按钮后按下按键或组合键；Esc 取消，Enter 或点击空白处确认。")
            except Exception:
                pass
            return True
        qs = QKeySequence(str(self._mem_cfg.get("hotkey", "Ctrl+F1")))
        parsed = parse_hotkey(qs)
        if not parsed:
            try:
                self.mm_hotkey_hint.setText("这个按键不支持作为全局快捷键，请换一个。")
            except Exception:
                pass
            self._set_hotkey_checked(False)
            if show_error:
                QMessageBox.warning(self, "快捷键无效", "这个按键不支持作为全局快捷键，请换一个。")
            return False
        mods, vk = parsed
        ok = False
        try:
            u32 = ctypes.windll.user32
            u32.RegisterHotKey.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_uint]
            u32.RegisterHotKey.restype = ctypes.c_int
            ok = bool(u32.RegisterHotKey(ctypes.c_void_p(int(self.winId())), HOTKEY_ID, mods, vk))
        except Exception:
            ok = False
        if ok:
            self._hotkey_registered = True
            try:
                self.mm_hotkey_hint.setText("全局快捷键已启用：%s" % self._format_hotkey(qs.toString()))
            except Exception:
                pass
            return True
        self._hotkey_registered = False
        try:
            self.mm_hotkey_hint.setText("快捷键注册失败，可能被其他程序占用")
        except Exception:
            pass
        self._set_hotkey_checked(False)
        if show_error:
            QMessageBox.warning(self, "快捷键不可用", "这个快捷键可能已被其他程序占用，请换一个组合键。")
        return False

    def _refresh_mem_page(self):
        try:
            total, avail, load = engine.mem_status()
            if not total:
                return
            col = C_T1 if load < 75 else (C_T2 if load < 90 else C_T3)
            self.mm_pct.setText("%d%%" % load)
            self.mm_pct.setStyleSheet("color:%s;font-size:13px;font-weight:600;" % col)
            self.mm_detail.setText("可用 %s / 共 %s" % (fmt_size(avail), fmt_size(total)))
            self.mm_bar.setColor(col)
            self.mm_bar.setValue(int(load * 10))
        except Exception:
            pass

    def _default_mem_options(self):
        return {
            "do_processes": True,
            "do_sysws": True,
            "do_filecache": True,
            "do_modified": True,
            "do_standby": True,
            "do_low_standby": True,
            "do_volume": True,
            "do_registry": True,
            "do_combine": True,
        }

    def _check_auto_mem_clean(self):
        cfg = getattr(self, "_mem_cfg", None)
        if not cfg:
            return
        if not (cfg.get("auto_pct_on") or cfg.get("auto_interval_on")):
            return
        try:
            if self.mem_worker is not None and self.mem_worker.isRunning():
                return
            if self.worker is not None and self.worker.isRunning():
                return
            if self.cleaner is not None and self.cleaner.isRunning():
                return
            if self._tool_busy():
                return
        except Exception:
            return
        now = time.time()
        if now - self._mem_last_clean < 30:
            return
        total, avail, load = engine.mem_status()
        if not total:
            return
        due = False
        if cfg.get("auto_pct_on") and load >= int(cfg.get("auto_pct", 90)):
            due = True
        if cfg.get("auto_interval_on") and (now - self._mem_last_clean) >= max(1, int(cfg.get("auto_interval_min", 15))) * 60:
            due = True
        if due:
            self._start_mem_clean(self._default_mem_options(), silent=True, auto=True)

    def _start_mem_clean(self, options, silent=False, auto=False):
        try:
            if self.mem_worker is not None and self.mem_worker.isRunning():
                return
        except Exception:
            pass
        self._mem_silent = bool(silent)
        self._mem_auto = bool(auto)
        self._mem_last_clean = time.time()
        self._set_busy(True)
        self.btn_mem.setText("释放中…")
        try:
            self.mm_clean_btn.setEnabled(False)
        except Exception:
            pass
        self._set_progress(0, animate=False)
        self.mem_worker = MemWorker(options)
        self.mem_worker.progress.connect(self._on_progress)
        self.mem_worker.finished_ok.connect(self._on_mem_done)
        self.mem_worker.start()

    def nativeEvent(self, eventType, message):
        try:
            if eventType in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
                msg = _MSG.from_address(int(message))
                if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    busy = ((self.mem_worker is not None and self.mem_worker.isRunning())
                            or (self.worker is not None and self.worker.isRunning())
                            or (self.cleaner is not None and self.cleaner.isRunning())
                            or self._tool_busy())
                    if not busy:
                        self._start_mem_clean(self._default_mem_options(), silent=False, auto=False)
                    return True, 0
        except Exception:
            pass
        return super().nativeEvent(eventType, message)

    def closeEvent(self, ev):
        if getattr(self, "_hotkey_capturing", False):
            self._hotkey_capture_cleanup()
        self._unregister_hotkey()
        self._save_mem_cfg()
        super().closeEvent(ev)

    # ---------------- 磁盘健康 ----------------
    def _page_health(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_health = ElideLabel("读硬盘自带的 SMART：温度 / 通电时间 / 磨损 / 错误计数")
        self.lbl_health.setObjectName("dim")
        bar.addWidget(self.lbl_health, 1)
        self.btn_hs_refresh = QPushButton("刷新")
        self.btn_hs_refresh.setFixedWidth(64)
        self.btn_hs_refresh.clicked.connect(self._load_health)
        bar.addWidget(self.btn_hs_refresh)
        lay.addLayout(bar)

        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.viewport().setAutoFillBackground(False)
        sa.setStyleSheet("QScrollArea{background:transparent;border:none;}"
                         "QScrollArea > QWidget > QWidget{background:transparent;}")
        self.health_host = QWidget()
        self.health_box = QVBoxLayout(self.health_host)
        self.health_box.setContentsMargins(0, 0, 4, 0)
        self.health_box.setSpacing(10)
        sa.setWidget(self.health_host)
        lay.addWidget(sa, 1)
        return w

    def _load_health(self):
        if self._tool_busy():
            return
        self.lbl_health.setText("正在读取 SMART…")

        def job(emit, stop):
            try:
                disks = engine.disk_health()
            except Exception:
                disks = []
            try:
                parts = engine.partition_layout()
            except Exception:
                parts = []
            return disks, parts

        self._tool = ToolWorker(job, self)
        self._tool.done.connect(self._on_health_loaded)
        self._tool.start()

    def _on_health_loaded(self, res):
        if isinstance(res, tuple):
            self._health_data = res[0] or []
            self._health_parts = res[1] or []
        else:
            self._health_data = res or []
            self._health_parts = []
        self._fill_health()

    def _fill_health(self):
        clear_layout(self.health_box)
        disks = getattr(self, "_health_data", [])
        parts = getattr(self, "_health_parts", [])
        if not disks:
            lb = QLabel("没读到硬盘信息（部分虚拟机或老系统不支持）")
            lb.setObjectName("dim")
            self.health_box.addWidget(lb)
            self.lbl_health.setText("没有数据")
            return
        worst = 100
        for idx, d in enumerate(disks):
            my_parts = [p for p in parts if p.get("disk") == idx]
            card = DiskHealthCard(d, parts=my_parts)
            self.health_box.addWidget(card)
            worst = min(worst, card.score)
        self.health_box.addStretch(1)
        self.lbl_health.setText("%d 块硬盘 · 综合健康 %d 分" % (len(disks), worst))
        i18n.sweep(self)

    # ---------------- 深度清理 ----------------
    def _page_deep(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.lbl_deep = ElideLabel("比一键清理更狠，删掉的不能撤销；默认一项都不勾")
        self.lbl_deep.setObjectName("dim")
        bar.addWidget(self.lbl_deep, 1)
        self.btn_dp_analyze = QPushButton("分析组件存储")
        self.btn_dp_analyze.clicked.connect(self.on_deep_analyze)
        bar.addWidget(self.btn_dp_analyze)
        self.btn_dp_run = QPushButton("执行深度清理")
        self.btn_dp_run.setObjectName("danger")
        self.btn_dp_run.setCursor(Qt.PointingHandCursor)
        self.btn_dp_run.clicked.connect(self.on_deep_run)
        bar.addWidget(self.btn_dp_run)
        lay.addLayout(bar)

        self.deep_table = make_table(["", "项目", "体积", "建议", "说明与风险"], [34, 190, 80, 64])
        self.deep_table.setTextElideMode(Qt.ElideRight)
        self.deep_table.itemChanged.connect(lambda *_: self._refresh_deep_count())
        lay.addWidget(self.deep_table, 1)

        self.deep_log = self._tool_log()
        lay.addWidget(self.deep_log)
        return w

    def _ensure_deep_sizes(self, force=False):
        """后台算深度清理项体积，避免遍历 Windows.old 等大目录卡住 UI。"""
        if getattr(self, "_deep_sizes_loading", False):
            return
        if not force and getattr(self, "_deep_sizes_cache", None) is not None:
            return
        self._deep_sizes_loading = True

        def job(emit, stop):
            try:
                return engine.deep_sizes()
            except Exception:
                return {}

        self._deep_sizes_worker = ToolWorker(job, self)
        self._deep_sizes_worker.done.connect(self._on_deep_sizes)
        self._deep_sizes_worker.start()

    def _on_deep_sizes(self, sizes):
        self._deep_sizes_loading = False
        self._deep_sizes_cache = sizes or {}
        self._fill_deep()

    def _fill_deep(self):
        # 填表只读缓存，不再同步遍历目录；首次/清理后由 _ensure_deep_sizes 后台更新。
        sizes = getattr(self, "_deep_sizes_cache", None)
        if sizes is None:
            sizes = {}
        rows = engine.DEEP_TARGETS
        t = self.deep_table
        t.blockSignals(True)
        t.setRowCount(len(rows))
        _adv_col = {"推荐": C_T1, "谨慎": C_T2, "不推荐": C_T3}
        for i, (key, name, desc, risk, advice) in enumerate(rows):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Unchecked)
            chk.setData(Qt.UserRole, key)
            t.setItem(i, 0, chk)
            t.setItem(i, 1, QTableWidgetItem(name))
            sz = sizes.get(key)
            szit = QTableWidgetItem("需分析" if sz is None
                                    else ("—" if sz == 0 else fmt_size(sz)))
            szit.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            szit.setForeground(QColor(C_DIM if not sz else C_FG))
            t.setItem(i, 2, szit)
            adv = QTableWidgetItem(advice)
            adv.setForeground(QColor(_adv_col.get(advice, C_DIM)))
            adv.setTextAlignment(Qt.AlignCenter)
            t.setItem(i, 3, adv)
            note = QTableWidgetItem(desc)
            note.setForeground(QColor(C_T3 if risk >= 3 else C_T2))
            note.setToolTip(desc)
            t.setItem(i, 4, note)
            for c in range(5):
                it = t.item(i, c)
                if it:
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
        t.blockSignals(False)
        self._refresh_deep_count()
        i18n.sweep(self)

    def _refresh_deep_count(self):
        sel = self._deep_sel()
        n = len(sel)
        self.lbl_deep.setText(("已勾选 %d 项，点「执行深度清理」" % n) if n
                              else "比一键清理更狠，删掉的不能撤销；默认一项都不勾")

    def _deep_sel(self):
        out = []
        for i in range(self.deep_table.rowCount()):
            it = self.deep_table.item(i, 0)
            if it is not None and it.checkState() == Qt.Checked:
                out.append(it.data(Qt.UserRole))
        return out

    def on_deep_analyze(self):
        if self._tool_busy():
            return
        self._log_line(self.deep_log, "> Dism /Online /Cleanup-Image /AnalyzeComponentStore")
        self.btn_dp_analyze.setEnabled(False)

        def job(emit, stop):
            return engine.dism_analyze(emit, stop)

        self._tool = ToolWorker(job, self)
        self._tool.line.connect(lambda s: self._log_line(self.deep_log, s))
        self._tool.done.connect(self._on_deep_analyzed)
        self._tool.start()

    def _on_deep_analyzed(self, res):
        self.btn_dp_analyze.setEnabled(True)
        freed = res[0] if isinstance(res, tuple) else 0
        if freed:
            for i in range(self.deep_table.rowCount()):
                it = self.deep_table.item(i, 0)
                if it is not None and it.data(Qt.UserRole) == "winsxs":
                    self.deep_table.item(i, 2).setText(fmt_size(freed))
            self._log_line(self.deep_log, "可回收约 %s" % fmt_size(freed))
        self._log_line(self.deep_log, "分析结束")

    def on_deep_run(self):
        if self._tool_busy():
            return
        ids = self._deep_sel()
        if not ids:
            QMessageBox.information(self, "没有选中", "先勾选要执行的项。")
            return
        names = {k: (n, adv) for k, n, _, _, adv in engine.DEEP_TARGETS}
        lst = ""
        for k in ids:
            n, adv = names.get(k, (k, ""))
            adv_col = {"推荐": C_T1, "谨慎": C_T2, "不推荐": C_T3}.get(adv, C_DIM)
            lst += "<br>· %s <span style='color:%s'>[%s]</span>" % (n, adv_col, adv)
        box = MsgBox(self)
        box.setWindowTitle("确认深度清理")
        box.setIcon(MsgBox.Warning)
        box.setText("将执行以下操作，<b>大部分无法撤销</b>：%s<br><br>"
                    "<span style='color:#E0605E'>确认后开始，过程中不要关机。</span>" % lst)
        box.addButton("确认执行", MsgBox.DestructiveRole)
        box.addButton("取消", MsgBox.RejectRole)
        if box.exec_() != QDialog.Accepted:
            return
        self.btn_dp_run.setEnabled(False)
        self.btn_dp_analyze.setEnabled(False)
        self._log_line(self.deep_log, "开始深度清理…")

        def job(emit, stop):
            return engine.run_deep(ids, emit, lambda p, t: None, stop)

        self._tool = ToolWorker(job, self)
        self._tool.line.connect(lambda s: self._log_line(self.deep_log, s))
        self._tool.done.connect(self._on_deep_done)
        self._tool.start()

    def _on_deep_done(self, res):
        self.btn_dp_run.setEnabled(True)
        self.btn_dp_analyze.setEnabled(True)
        freed = 0
        if isinstance(res, tuple):
            freed = res[0]
        self._log_line(self.deep_log, "深度清理结束，释放 %s" % fmt_size(freed))
        self._ensure_deep_sizes(force=True)   # 清理后体积变了，后台重算

    # ---------------- 工具线程公用 ----------------
    def _tool_busy(self):
        return self._tool is not None and self._tool.isRunning()

    # ---------------- 智能分析 ----------------
    def _page_insight(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        self.insight_view = QTextBrowser()
        self.insight_view.setOpenExternalLinks(False)
        self.insight_view.setFrameShape(QFrame.NoFrame)
        lay.addWidget(self.insight_view, 1)
        return w

    # ---------------- 底栏 ----------------
    def _build_footer(self):
        lay = QHBoxLayout()
        lay.setSpacing(10)
        self.status = ElideLabel("就绪")
        self.status.setObjectName("dim")
        lay.addWidget(self.status, 2)
        self.pbar = SmoothBar(self, height=9, color=C_ACC, track="#1B2230", radius=4.5)
        self.pbar.setRange(0, 100)
        self.pbar.setMinimumWidth(150)
        self.pbar.setMaximumWidth(560)
        lay.addWidget(self.pbar, 1)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setFixedWidth(72)
        self.btn_cancel.clicked.connect(self.on_cancel)
        lay.addWidget(self.btn_cancel)

        # 右下角：Logo + 作者 + 版本
        fl = QLabel()
        fl.setFixedSize(14, 14)
        fl.setPixmap(logo_pixmap(14))
        lay.addWidget(fl)
        self.lbl_foot_author = QLabel("作者：%s · v%s" % (APP_AUTHOR, APP_VER))
        self.lbl_foot_author.setObjectName("miniFoot")
        self.lbl_foot_author.setToolTip("作者：%s　版本：v%s" % (APP_AUTHOR, APP_VER))
        lay.addWidget(self.lbl_foot_author)
        return lay

    # ==================================================================
    def _render_idle_drives(self):
        """未扫描时只画所选磁盘的容量条（不遍历任何文件）。"""
        if not hasattr(self, "drive_box"):
            return
        try:
            clear_layout(self.drive_box)
        except Exception:
            pass
        try:
            sel = self.picker.drives() if hasattr(self, "picker") else engine.fixed_drives()
        except Exception:
            sel = engine.fixed_drives()
        for L in sel:
            try:
                total, free = engine.drive_space(L)
                self.drive_box.addWidget(DriveRow(L, total, free, engine.drive_label(L)))
            except Exception:
                pass

    def _show_idle(self):
        """未扫描时的初始界面：只显示磁盘容量，不做任何遍历。"""
        self._render_idle_drives()
        self.status.setText("就绪")
        self._refresh_dup_card()
        try:
            clear_layout(self.top_box)
            self.top_hint.setText("")
            self.quick.setText("扫描后给出结论")
        except Exception:
            pass
        try:
            self.overview_note.setText(
                "还没扫描。\n选好磁盘后点「开始扫描」。")
            ph = QLabel("扫描后按占用列出前 10 项")
            ph.setObjectName("dim")
            ph.setAlignment(Qt.AlignCenter)
            ph.setStyleSheet("color:%s;font-size:12px;padding:22px 0;" % C_MUT)
            self.top_box.addWidget(ph)
        except Exception:
            pass

    def _on_lang_repaint(self):
        """语言切换后：重生成读数据生成的界面（表格、状态行、分析页）。"""
        try:
            if self.survey is not None:
                self._update_stats(self.survey)
                self._fill_target_table()
                self._fill_big()
                self._fill_insights(self.survey)
        except Exception:
            pass
        try:
            if self.dup_groups:
                self._fill_dups()
            self._refresh_dup_card()
        except Exception:
            pass
        try:
            self._fill_deep()
        except Exception:
            pass
        try:
            if getattr(self, "_health_data", None):
                self._fill_health()
        except Exception:
            pass
        try:
            self._refresh_mem_page()
        except Exception:
            pass
        try:
            self._fit_tier_names()
            self.picker._refresh_text()
            self.dup_picker._refresh_text()
        except Exception:
            pass
        # 新生成的控件也补登记，下一次切换才不会漏
        i18n.sweep(self)

    def _elevate(self):
        if relaunch_as_admin():
            QApplication.quit()
        else:
            QMessageBox.warning(self, "提权失败", "请右键程序 → 以管理员身份运行。")

    def _set_busy(self, busy):
        self.btn_scan.setEnabled(not busy)
        self.btn_clean.setEnabled(not busy and self.survey is not None)
        self.btn_mem.setEnabled(not busy)
        self.btn_report.setEnabled(not busy and self.survey is not None)
        self.btn_cancel.setVisible(busy)
        try:
            self.picker.setEnabled(not busy)
        except Exception:
            pass
        try:
            self.mn_scan.setEnabled(not busy)
            self.mn_drive.setEnabled(not busy)
            self.mn_clean.setEnabled(not busy and self.survey is not None)
            self.mn_mem_btn.setEnabled(not busy)
        except Exception:
            pass
        try:
            self.mm_clean_btn.setEnabled(not busy)
        except Exception:
            pass
        try:
            self.btn_big_all.setEnabled(not busy)
            self.btn_big_none.setEnabled(not busy)
            self.btn_big_del.setEnabled(not busy and bool(self._sel_big()))
            self.btn_detail.setEnabled(not busy)
        except Exception:
            pass
        try:
            # 重复文件有自己的线程：主扫描进行时先别让它同时开跑，避免抢磁盘
            self.btn_dup_scan.setEnabled(not busy)
            self.dup_picker.setEnabled(not busy)
            if busy:
                self.btn_dup_del.setEnabled(False)
            else:
                self.btn_dup_del.setEnabled(bool(self.dup_groups))
        except Exception:
            pass

    def _switch_page(self, idx):
        if self.stack.currentIndex() == idx:
            return
        self.stack.setCurrentIndex(idx)
        w = self.stack.currentWidget()
        self._lazy_load(idx)
        fade_in(w, 190, start=0.2)
        # 新页面从下方轻轻浮上来，和标签块的滑动呼应。
        # 疯狂切换时先停掉上一次滑入，避免多个动画同时改同一个 pos 互相打架。
        try:
            old = getattr(w, "_slide", None)
            if old is not None:
                try:
                    old.stop()
                except Exception:
                    pass
            g = w.geometry()
            base_y = g.y()
            w.move(g.x(), base_y + 9)
            a = QPropertyAnimation(w, b"pos", w)
            a.setDuration(210)
            a.setStartValue(QPoint(g.x(), base_y + 9))
            a.setEndValue(QPoint(g.x(), base_y))
            a.setEasingCurve(QEasingCurve.OutCubic)

            def settle():
                try:
                    w.move(g.x(), base_y)
                except Exception:
                    pass

            a.finished.connect(settle)
            w._slide = a
            a.start(QPropertyAnimation.DeleteWhenStopped)
        except Exception:
            pass

    # ==================================================================
    def _lazy_load(self, idx):
        """磁盘工具这几页要读系统信息（1~3 秒），第一次打开时才去读。"""
        if idx in self._loaded:
            return
        self._loaded.add(idx)
        if idx == 4:
            self._load_defrag()
        elif idx == 5:
            self._refresh_mem_page()
        elif idx == 6:
            self._load_health()
        elif idx == 7:
            self._ensure_deep_sizes()
            self._fill_deep()   # 先用缓存（可能为空）秒开，后台算完再刷新

    def _set_progress(self, v, animate=True):
        """两个进度条共用一套数值；SmoothBar 自己负责每帧插值。

        原来这里给 QProgressBar 的 value 属性挂 QPropertyAnimation，每次回调都
        stop + restart，扫描时回调比动画还密，条子根本追不上目标值。
        """
        v = max(0, min(100, int(v)))
        try:
            if animate:
                self.pbar.setValue(v)
                self.mn_pbar.setValue(v)
            else:
                self.pbar.jump(v)
                self.mn_pbar.jump(v)
        except Exception:
            pass

    def start_scan(self, rescan=False):
        if self.worker is not None and self.worker.isRunning():
            return
        engine.invalidate_drives()   # 扫描前刷新盘符缓存，确保看到当前真实配置
        drives = self.picker.drives()
        if not drives:
            QMessageBox.warning(self, "未找到磁盘", "没有检测到可扫描的内置固定磁盘。")
            return
        self._set_busy(True)
        self.status.setText(("正在按清理后的状态重新扫描 %s…" if rescan
                             else "正在扫描 %s…") % drive_text(drives))
        self._set_progress(0, animate=False)
        self.btn_scan.setText("扫描中…")
        try:
            self.mn_scan.setText("扫描中…")
        except Exception:
            pass

        # 重复文件已经是独立扫描，这里只跑缓存 / 垃圾，速度快很多
        self.worker = ScanWorker(drives, False, 1)
        self.worker.progress.connect(self._on_progress)
        self.worker.logged.connect(lambda t: self.status.setText(t))
        self.worker.finished_ok.connect(self._on_scan_done)
        self.worker.failed.connect(self._on_scan_fail)
        self.worker.start()

    def _on_progress(self, pct, text):
        self._set_progress(pct)
        if text:
            self.status.setText(text)

    def _on_scan_fail(self, tb):
        self._set_busy(False)
        self.btn_scan.setText("开始扫描")
        try:
            self.mn_scan.setText("开始扫描")
        except Exception:
            pass
        self.status.setText("扫描失败")
        QMessageBox.critical(self, "扫描出错", tb[-800:])

    def on_cancel(self):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.status.setText("正在停止…")
        if self.cleaner and self.cleaner.isRunning():
            self.cleaner.stop()
            self.status.setText("正在停止…")
        if self.mem_worker and self.mem_worker.isRunning():
            self.mem_worker.stop()
            self.status.setText("正在停止…")
        if self.dup_worker and self.dup_worker.isRunning():
            self.dup_worker.stop()
            try:
                self.lbl_dup.setText("正在停止…")
            except Exception:
                pass

    # ==================================================================
    def _on_scan_done(self, s):
        self.survey = s
        self._set_busy(False)
        self.btn_scan.setText("重新扫描")
        try:
            self.mn_scan.setText("重新扫描")
        except Exception:
            pass
        # 普通权限扫不到系统缓存，直接说清楚，别让人以为"扫不干净"
        if not is_admin():
            try:
                s.insights.insert(0, engine.Insight(
                    "info", "当前是普通权限，系统缓存扫不到",
                    "Windows 更新缓存、系统临时目录、部分日志需要管理员权限，现在显示为 0。",
                    "点右上角「普通权限」提权后重新扫描"))
            except Exception:
                pass
        self.status.setText("扫描完成 · %.1f 秒 · %s 个文件 · %s" %
                            (s.elapsed, fmt_num(s.total_files), fmt_size(s.total_bytes)))
        self._set_progress(100)
        self._update_stats(s)
        # 四张卡片依次浮现，别一下子全砸出来
        for i, m in enumerate((self.m_free, self.m_dup, self.m_files, self.m_score)):
            fade_in(m, 220, delay=i * 55, start=0.3)
        self._render_drives(s)
        self._fill_target_table()
        self._refresh_dup_card()      # 重复文件是独立结果，主扫描不覆盖它
        self._fill_big()
        self._fill_insights(s)
        self.btn_clean.setEnabled(True)
        self._sync_mini(force=True)
        # 扫描完成后后台预加载盘健康（含分区），到那页时数据已在
        self._loaded.add(6)   # 标记已加载，避免切页时重复触发
        self._load_health()

    def _update_stats(self, s):
        self.m_free.set(fmt_size(s.sum_clean),
                        "%d 项缓存，T3 另 %s" % (len([t for t in s.targets if t.tier <= 2]),
                                                 fmt_size(s.sum_t3)))
        if self.dup_done:
            self.m_dup.set(fmt_size(self.dup_wasted),
                           "%d 组 / %s 个副本" % (len(self.dup_groups),
                                                fmt_num(self.dup_files)))
        else:
            self.m_dup.set("未检测", "到「重复文件」页单独查找")
        self.m_files.set(fmt_num(s.total_files), fmt_size(s.total_bytes))
        col = C_T1 if s.score >= 85 else (C_T2 if s.score >= 60 else C_T3)
        self.m_score.v.setStyleSheet("color:%s;font-size:21px;font-weight:600;" % col)
        # 副标题说清楚这个分是怎么来的：最紧的那块盘还剩多少
        free_pct = None
        for L in s.drives:
            try:
                cap, free = engine.drive_space(L)
            except Exception:
                continue
            if cap > 0:
                p = free * 100.0 / cap
                free_pct = p if free_pct is None else min(free_pct, p)
        self.m_score.set(str(s.score),
                         ("最紧的盘剩 %.0f%%" % free_pct) if free_pct is not None
                         else "满分 100")

        for tier, (val, cnt) in self.tier_rows.items():
            items = [t for t in s.targets if t.tier == tier]
            val.setText(fmt_size(sum(t.nbytes for t in items)))
            cnt.setText("%d 项" % len(items))

        self.tier_bar.set([(s.sum_t1, C_T1), (s.sum_t2, C_T2), (s.sum_t3, C_T3)])
        self._fill_top(s)

        total_cache = s.sum_clean
        if self.dup_done and self.dup_wasted > 0 and total_cache + self.dup_wasted >= 1 * engine.GB:
            txt = ("清理缓存可释放 <b style='color:%s'>%s</b>；如再处理重复文件，"
                   "合计可回收约 <b style='color:%s'>%s</b>。"
                   % (C_T1, fmt_size(total_cache), C_T2,
                      fmt_size(total_cache + self.dup_wasted)))
        elif total_cache >= 1 * engine.GB:
            txt = ("可释放 <b style='color:%s'>%s</b>。"
                   % (C_T1, fmt_size(total_cache)))
        else:
            txt = "可清理 %s，磁盘状态良好。" % fmt_size(total_cache)
        self.quick.setText(txt)
        self.overview_note.setText(
            "%s 个文件 / %s · %.1f 秒" %
            (fmt_num(s.total_files), fmt_size(s.total_bytes), s.elapsed))

        # 完整界面按屏幕可用区域取一个紧凑的默认尺寸（不再默认 1180×790）


    def _fill_top(self, s):
        clear_layout(self.top_box)
        rows = [t for t in s.targets if t.nbytes > 0][:6]
        if not rows:
            lb = QLabel("没有发现可清理的缓存")
            lb.setObjectName("dim")
            self.top_box.addWidget(lb)
            self.top_hint.setText("")
            return
        top = max(t.nbytes for t in rows)
        self.top_hint.setText("共 %d 项" % len(s.targets))
        fm = self.fontMetrics()
        for i, t in enumerate(rows):
            line = QWidget()
            h = QHBoxLayout(line)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(8)
            idx = QLabel(str(i + 1))
            idx.setFixedWidth(12)
            idx.setStyleSheet("color:%s;font-size:11px;" % C_MUT)

            nm = QLabel(fm.elidedText(t.name, Qt.ElideRight, 132))
            nm.setStyleSheet("font-size:12px;")
            nm.setFixedWidth(132)
            nm.setToolTip(t.name)

            wrap = QWidget()
            wrap.setFixedWidth(96)
            wl = QHBoxLayout(wrap)
            wl.setContentsMargins(0, 0, 0, 0)
            wl.setSpacing(0)
            bar = MiniBar(t.nbytes / float(top), C_T1 if t.tier == 1 else
                          (C_T2 if t.tier == 2 else C_T3), 96)
            wl.addWidget(bar)
            wl.addStretch(1)

            sz = QLabel(t.size_text)
            sz.setStyleSheet("color:%s;font-size:12px;" % C_DIM)
            sz.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            sz.setFixedWidth(66)
            h.addWidget(idx)
            h.addWidget(nm)
            h.addWidget(wrap)
            h.addStretch(1)
            h.addWidget(sz)
            self.top_box.addWidget(line)

    def _render_drives(self, s):
        clear_layout(self.drive_box)
        for L in s.drives:
            total, free = engine.drive_space(L)
            self.drive_box.addWidget(DriveRow(L, total, free, engine.drive_label(L)))

    # ==================================================================
    #  可清理项按「内容类型」分组：组标题带小计，组里再标 T1/T2/T3
    # ==================================================================
    TGT_GROUPS = [
        ("浏览器", ("chrome", "edge", "firefox", "opera", "brave", "ie 缓存",
                   "网页缓存", "internet", "pwa", "浏览器")),
        ("安装包残留", engine.INSTALLER_GROUP_KEYS),
        ("应用数据", ("微信", "wechat", "qq", "钉钉", "飞书", "企业微信",
                    "onedrive", "wps", "office", "teams", "zoom", "聊天",
                    "discord", "slack", "豆包", "doubao", "夸克", "quark",
                    "bambu", "webview2")),
        ("游戏与显卡", ("steam", "epic", "nvidia", "amd", "intel", "着色",
                      "shader", "dawn", "glcache", "graphite")),
        ("开发工具", ("npm", "pip", "yarn", "pnpm", "nuget", "maven", "gradle",
                    "cargo", "go 构建", "go 编译", "cuda", "unity", "jetbrains",
                    "visual studio", "ide", "rust", "python")),
        ("影音与图片", ("媒体缓存", "adobe", "premiere", "缩略图", "媒体")),
        ("系统缓存", ("windows 更新", "传递优化", "字体", "索引", "图标",
                    "事件日志", "错误报告", "转储", "预取", "系统临时",
                    "panther", "dism", "组件安装", "驱动", "防火墙", "iis",
                    "http 错误", "升级", "旧版")),
        ("临时文件", ("临时", "temp", "tmp", "散落")),
        ("回收站", ("回收站",)),
    ]

    @classmethod
    def tgt_group(cls, name):
        low = (name or "").lower()
        for g, keys in cls.TGT_GROUPS:
            for k in keys:
                if k in low:
                    return g
        return "其他"

    def _fill_target_table(self):
        if not self.survey:
            return
        s = self.survey
        show_auto = self.cb_auto.isChecked()
        rows = [t for t in s.targets if show_auto or t.origin != "dyn"]

        # 按固定顺序分组，组内保持原来的大小排序
        order = [g for g, _ in self.TGT_GROUPS] + ["其他"]
        buckets = {g: [] for g in order}
        for t in rows:
            buckets[self.tgt_group(t.name)].append(t)

        flat = []          # (kind, payload)；group 行 payload 为 (名字, 目标列表)
        for g in order:
            items = buckets.get(g) or []
            if items:
                flat.append(("group", (g, items)))
                for t in items:
                    flat.append(("item", t))

        self._tgt_rows = [None if k == "group" else v for k, v in flat]
        tb = self.tgt_table
        tb.blockSignals(True)
        tb.setRowCount(len(flat))
        group_rows = {}
        for i, (kind, payload) in enumerate(flat):
            if kind == "group":
                gname, items = payload
                n3 = [t for t in items if t.tier == 3]
                total = sum(t.nbytes for t in items)
                txt = "▍%s    %s · %s" % (i18n.tr(gname),
                                         i18n.tr("%d 项") % len(items),
                                         fmt_size(total))
                if n3:
                    txt += " · " + i18n.tr("T3 %d 项 %s") % (
                        len(n3), fmt_size(sum(t.nbytes for t in n3)))
                gi = QTableWidgetItem(txt)
                gi.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                allon = all(getattr(t, "default_on", True) and t.tier <= 2 for t in items)
                gi.setCheckState(Qt.Checked if allon else Qt.Unchecked)
                gi.setForeground(QColor("#EDF3FF"))
                # 不用加粗：圆体没有真 Bold，合成加粗会把圆角笔画糊掉，
                # 靠字号 +1、提亮和前面的 ▍ 立区分就够了
                gi.setFont(ui_font(14.5))
                gi.setData(Qt.UserRole, "__group__")
                gi.setData(Qt.UserRole + 1, gname)
                tb.setItem(i, 0, gi)
                tb.setSpan(i, 0, 1, 5)
                group_rows[gname] = i
                continue

            t = payload
            chk = QTableWidgetItem()
            on = getattr(t, "default_on", True) and t.tier <= 2
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Checked if on else Qt.Unchecked)
            chk.setData(Qt.UserRole, t.path)
            tb.setItem(i, 0, chk)

            nm = QTableWidgetItem(t.name)
            nm.setToolTip(t.where)
            tb.setItem(i, 1, nm)

            sz = QTableWidgetItem(t.size_text)
            sz.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            sz.setForeground(QColor(C_FG))
            tb.setItem(i, 2, sz)

            tier = QTableWidgetItem("T%d" % t.tier)
            tier.setForeground(QColor({1: C_T1, 2: C_T2, 3: C_T3}.get(t.tier, C_DIM)))
            tb.setItem(i, 3, tier)

            note = QTableWidgetItem(t.note or "—")
            note.setForeground(QColor(C_DIM))
            tb.setItem(i, 4, note)

            for c in range(5):
                item = tb.item(i, c)
                if item:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        tb.blockSignals(False)
        tb.setCurrentItem(None)
        tb.clearSelection()
        self._on_tgt_item_changed()
        i18n.sweep(self)

    def _on_tgt_item_changed(self, item=None, *_):
        # 组标题的勾选框 = 整组一起改
        if item is not None and item.column() == 0 and \
                item.data(Qt.UserRole) == "__group__":
            gname = item.data(Qt.UserRole + 1)
            st = item.checkState()
            tb = self.tgt_table
            tb.blockSignals(True)
            in_group = False
            for i in range(tb.rowCount()):
                it = tb.item(i, 0)
                if it is None:
                    continue
                if it.data(Qt.UserRole) == "__group__":
                    in_group = (it.data(Qt.UserRole + 1) == gname)
                    continue
                if in_group and st != Qt.PartiallyChecked:
                    it.setCheckState(st)
            tb.blockSignals(False)

        sel = self._selected_targets()
        if sel:
            self.lbl_tgt.setText("已勾选 %d 项 · %s · 点「一键清理」只删这些" %
                                 (len(sel), fmt_size(sum(t.nbytes for t in sel))))
        else:
            self.lbl_tgt.setText("共 %d 项可清理 · 勾选后按「一键清理」" %
                                 len([x for x in getattr(self, "_tgt_rows", []) if x]))

    def _selected_targets(self):
        if not self.survey:
            return []
        rows = getattr(self, "_tgt_rows", [])
        out = []
        for i in range(self.tgt_table.rowCount()):
            it = self.tgt_table.item(i, 0)
            if it and it.checkState() == Qt.Checked and i < len(rows) and rows[i] is not None:
                out.append(rows[i])
        return out

    def _toggle_tier(self, tier):
        rows = []
        for i in range(self.tgt_table.rowCount()):
            if self.tgt_table.item(i, 3) and self.tgt_table.item(i, 3).text() == "T%d" % tier:
                rows.append(i)
        if not rows:
            return
        all_on = all(self.tgt_table.item(i, 0).checkState() == Qt.Checked for i in rows)
        self.tgt_table.blockSignals(True)
        for i in rows:
            self.tgt_table.item(i, 0).setCheckState(Qt.Unchecked if all_on else Qt.Checked)
        self.tgt_table.blockSignals(False)
        self._on_tgt_item_changed()

    # ==================================================================
    SAFE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic",
                ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".mp3",
                ".wav", ".flac", ".m4a", ".zip", ".7z", ".rar", ".iso",
                ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
                ".txt", ".md", ".epub", ".apk", ".exe", ".msi"}

    # ---------------- 重复文件：独立扫描 ----------------
    def _on_dup_drives_changed(self, sel):
        """重复文件页自己的扫描范围变了：作废上一次的重复结果。"""
        if not hasattr(self, "dup_tree"):
            return
        self.dup_done = False
        self.dup_groups = []
        self.dup_files = 0
        self.dup_wasted = 0
        self.dup_tree.blockSignals(True)
        self.dup_tree.clear()
        self.dup_tree.blockSignals(False)
        self.dup_bar.jump(0)
        self.lbl_dup.setText("扫描范围已改为 %s，点「开始查找」"
                             % self.dup_picker.describe())
        self.btn_dup_del.setEnabled(False)
        self._refresh_dup_card()

    def start_dup_scan(self):
        if self.dup_worker is not None and self.dup_worker.isRunning():
            return
        drives = self.dup_picker.drives()
        if not drives:
            QMessageBox.warning(self, "未找到磁盘", "没有检测到可扫描的内置固定磁盘。")
            return
        self.dup_done = False
        self.dup_groups = []
        self.dup_bar.jump(0)
        self.dup_tree.blockSignals(True)
        self.dup_tree.clear()
        self.dup_tree.blockSignals(False)
        self.btn_dup_scan.setText("查找中…")
        self.btn_dup_scan.setEnabled(False)
        self.btn_dup_del.setEnabled(False)
        # 两条线都吃磁盘：查重复期间先把主扫描按钮压住，避免互相拖慢
        try:
            self.btn_scan.setEnabled(False)
            self.mn_scan.setEnabled(False)
        except Exception:
            pass
        self.lbl_dup.setText("正在遍历 %s…" % drive_text(drives))
        self.dup_worker = DupWorker(drives)
        self.dup_worker.progress.connect(self._on_dup_progress)
        self.dup_worker.finished_ok.connect(self._on_dup_done)
        self.dup_worker.failed.connect(self._on_dup_fail)
        self.dup_worker.start()

    def _on_dup_progress(self, pct, text):
        self.dup_bar.setValue(pct)
        if text:
            self.lbl_dup.setText("%s · %d%%" % (text, pct))

    def _on_dup_done(self, groups, files, wasted):
        self.dup_groups = groups or []
        self.dup_files = files
        self.dup_wasted = wasted
        self.dup_done = True
        self.btn_dup_scan.setText("重新查找")
        self.btn_dup_scan.setEnabled(True)
        try:
            self.btn_scan.setEnabled(True)
            self.mn_scan.setEnabled(True)
        except Exception:
            pass
        self.dup_bar.setValue(100)
        self._fill_dups()
        self._refresh_dup_card()
        # 概览那句结论跟着重复结果一起更新
        try:
            s = self.survey
            if s and self.dup_wasted > 0 and s.sum_clean + self.dup_wasted >= 1 * engine.GB:
                self.quick.setText(
                    "清理缓存可释放 <b style='color:%s'>%s</b>；如再处理重复文件，"
                    "合计可回收约 <b style='color:%s'>%s</b>。"
                    % (C_T1, fmt_size(s.sum_clean), C_T2,
                       fmt_size(s.sum_clean + self.dup_wasted)))
        except Exception:
            pass

    def _on_dup_fail(self, tb):
        self.btn_dup_scan.setText("开始查找")
        self.btn_dup_scan.setEnabled(True)
        try:
            self.btn_scan.setEnabled(True)
            self.mn_scan.setEnabled(True)
        except Exception:
            pass
        self.lbl_dup.setText("查找失败，可以重试")
        QMessageBox.critical(self, "查找出错", tb[-800:])

    def _refresh_dup_card(self):
        """把重复文件的结果同步到概览卡片和小窗，没查过就说清楚去哪查。"""
        try:
            if self.dup_done:
                self.m_dup.set(fmt_size(self.dup_wasted),
                               "%d 组 / %s 个副本" % (len(self.dup_groups),
                                                    fmt_num(self.dup_files)))
            else:
                self.m_dup.set("未检测", "到「重复文件」页单独查找")
        except Exception:
            pass
        try:
            self._mini_set(self.mn_dup,
                           fmt_size(self.dup_wasted) if self.dup_done else "未检测")
        except Exception:
            pass

    @staticmethod
    def dup_place(path):
        """返回 (位置归属, 展示用目录名)。

        同一个模组被不同整合包各放一份很常见：内容一样，但各自都在被使用。
        归属用「整合包/实例根」或「前四层目录」算，用来判断是不是跨位置；
        展示用最后一两层目录名，让人一眼看出它在哪个文件夹里。
        """
        p = (path or "").replace("/", "\\")
        folder = os.path.dirname(p)
        segs = [x for x in folder.split("\\") if x]
        label = "\\".join(segs[-2:]) if len(segs) >= 2 else (segs[-1] if segs else "—")
        low = [x.lower() for x in segs]
        for i, x in enumerate(low):
            if x in ("mods", "instances", "saves", "shaderpacks",
                     "resourcepacks", "datapacks"):
                return "\\".join(segs[:i]).lower(), label
        key = segs[:4] if len(segs) > 4 else segs
        return "\\".join(key).lower(), label

    def _fill_dups(self):
        self.dup_tree.blockSignals(True)
        self.dup_tree.clear()
        groups = self.dup_groups or []
        if not groups:
            self.dup_tree.blockSignals(False)
            if not self.dup_done:
                msg = "还没查找：选好盘，点「开始查找」（和磁盘扫描互不影响）"
            else:
                msg = "没有发现重复文件（≥ 1 MB 且内容完全一致才算）"
            self.lbl_dup.setText(msg)
            self.btn_dup_del.setEnabled(False)
            return
        self.lbl_dup.setText("%d 组 · %s 个副本 · 可回收 %s（每组至少留一份）" %
                             (len(groups), fmt_num(self.dup_files), fmt_size(self.dup_wasted)))
        self.btn_dup_del.setEnabled(True)

        self._dup_spread = 0
        for gi, g in enumerate(groups[:600]):
            places = [self.dup_place(p) for p in g.paths]
            uniq = {k for k, _ in places}
            folders = {os.path.dirname(p).lower() for p in g.paths}
            spread = len(uniq) > 1 and len(folders) > 1
            if spread:
                self._dup_spread += 1

            top = QTreeWidgetItem(self.dup_tree)
            head = "%d 个相同文件" % len(g.paths)
            if spread:
                head += "   ⚠ 分布在 %d 个不同位置" % len(uniq)
            top.setText(0, head)
            top.setText(1, fmt_size(g.size))
            top.setText(2, "同一目录" if len(folders) <= 1
                        else i18n.tr("%d 个目录") % len(folders))
            top.setText(3, "可回收 %s" % fmt_size(g.wasted))
            top.setForeground(1, QColor(C_T2))
            top.setForeground(2, QColor(C_T3 if spread else C_DIM))
            top.setForeground(3, QColor(C_DIM))
            if spread:
                top.setToolTip(0, "这些副本来自不同目录（例如不同整合包各自的 mods）。\n"
                                  "内容一样，但各自可能都在被使用，删之前先确认。")
            # 组勾选 = 全选该组（除保留项外）
            top.setFlags(top.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsAutoTristate)
            top.setCheckState(0, Qt.Checked)

            keep_idx = 0
            for pi, p in enumerate(g.paths):
                child = QTreeWidgetItem(top)
                try:
                    mt = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
                except OSError:
                    mt = "—"
                child.setData(0, 0x0108, p)      # 原始路径：切语言后仍按路径取，不依赖显示文本
                child.setText(0, p)
                child.setText(1, fmt_size(g.size) if pi == 0 else "")
                child.setText(2, places[pi][1])
                child.setText(3, "")
                child.setToolTip(0, "%s\n最后修改：%s" % (p, mt))
                child.setToolTip(2, "位置：%s" % places[pi][1])
                child.setForeground(0, QColor(C_FG if pi else C_DIM))
                child.setForeground(2, QColor(C_DIM))
                child.setFlags(child.flags() | Qt.ItemIsUserCheckable)
                if pi == keep_idx:
                    child.setCheckState(0, Qt.Unchecked)
                    child.setData(0, 0x0109, True)   # 标记「保留」项：勾选联动靠它判断
                    # 用 %s 模板而不是直接拼接，i18n 才能按模板翻出「← KEEP」
                    child.setText(0, "%s   ← 保留" % p)
                    child.setForeground(0, QColor(C_T1))
                else:
                    ext = os.path.splitext(p)[1].lower()
                    child.setCheckState(0, Qt.Checked if ext in self.SAFE_EXT else Qt.Unchecked)
            top.setExpanded(gi < 5)
        self.dup_tree.blockSignals(False)
        i18n.sweep(self)
        if self._dup_spread:
            self.lbl_dup.setText(
                "%d 组 · %s 个副本 · 可回收 %s · 其中 %d 组分布在多个位置（删前请确认）"
                % (len(groups), fmt_num(self.dup_files), fmt_size(self.dup_wasted),
                   self._dup_spread))

    def _on_dup_item_changed(self, item, col):
        if col != 0 or getattr(self, "_dup_lock", False):
            return
        if item.parent() is None:
            self._dup_lock = True
            st = item.checkState(0)
            if st != Qt.PartiallyChecked:
                for i in range(item.childCount()):
                    ch = item.child(i)
                    if ch.data(0, 0x0109):      # 保留项不参与全选
                        continue
                    ch.setCheckState(0, st)
            self._dup_lock = False

    def _collect_dup_paths(self):
        """收集勾选的副本；每组强制至少留一份（用户全勾时自动保留最后一个）。"""
        out = []
        self._dup_kept_extra = 0
        for i in range(self.dup_tree.topLevelItemCount()):
            top = self.dup_tree.topLevelItem(i)
            picked = []
            for j in range(top.childCount()):
                ch = top.child(j)
                if ch.checkState(0) == Qt.Checked:
                    picked.append(ch.data(0, 0x0108) or ch.text(0))
            if picked and len(picked) >= top.childCount():
                picked.pop()
                self._dup_kept_extra += 1
            out.extend(picked)
        return out

    # ==================================================================
    def _fill_big(self):
        s = self.survey
        self.big_table.blockSignals(True)
        self.big_table.setRowCount(0)
        if not s:
            self.big_table.blockSignals(False)
            return
        rows = s.big_files
        safety = engine.Safety()
        self.big_table.setRowCount(len(rows))
        for i, (p, sz, mt) in enumerate(rows):
            safe = safety.check_dup_file(p)
            chk = QTableWidgetItem()
            if safe:
                chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                chk.setCheckState(Qt.Unchecked)
            else:
                chk.setFlags(Qt.ItemIsEnabled)
                chk.setToolTip("位于系统目录（Windows / Program Files / ProgramData）或是系统关键文件，"
                               "程序出于安全不会删除它")
            chk.setData(Qt.UserRole, p)
            chk.setData(Qt.UserRole + 1, 1 if safe else 0)
            self.big_table.setItem(i, 0, chk)

            a = QTableWidgetItem(fmt_size(sz))
            a.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            a.setForeground(QColor(C_T2 if safe else C_MUT))
            a.setData(Qt.UserRole, sz)
            self.big_table.setItem(i, 1, a)

            b = QTableWidgetItem(p)
            b.setToolTip(p if safe else p + "\n\n⚠ 系统目录 / 关键文件，不会被删除")
            b.setForeground(QColor(C_FG if safe else C_MUT))
            self.big_table.setItem(i, 2, b)

            try:
                c = QTableWidgetItem(time.strftime("%Y-%m-%d", time.localtime(mt)))
            except Exception:
                c = QTableWidgetItem("—")
            c.setForeground(QColor(C_DIM))
            self.big_table.setItem(i, 3, c)
        self.big_table.blockSignals(False)
        self.lbl_big.setText("≥ %s · 共 %d 个 · 勾选后点「删除选中」" %
                             (fmt_size(engine.BIG_FILE_MIN), len(rows)))
        self._refresh_big_count()

    def _check_all_big(self, on):
        self.big_table.blockSignals(True)
        for i in range(self.big_table.rowCount()):
            it = self.big_table.item(i, 0)
            if it and (it.flags() & Qt.ItemIsUserCheckable):
                it.setCheckState(Qt.Checked if on else Qt.Unchecked)
        self.big_table.blockSignals(False)
        self._refresh_big_count()

    def _sel_big(self):
        out = []
        for i in range(self.big_table.rowCount()):
            it = self.big_table.item(i, 0)
            if it and (it.flags() & Qt.ItemIsUserCheckable) and it.checkState() == Qt.Checked:
                out.append((it.data(Qt.UserRole), int(self.big_table.item(i, 1).data(Qt.UserRole) or 0)))
        return out

    def _refresh_big_count(self):
        sel = self._sel_big()
        self.btn_big_del.setEnabled(bool(sel) and not self._busying())
        total = self.big_table.rowCount()
        if sel:
            self.lbl_big.setText("已勾选 %d 个 · %s（共 %d 个）" %
                                 (len(sel), fmt_size(sum(s for _p, s in sel)), total))
        else:
            self.lbl_big.setText("≥ %s · 共 %d 个 · 勾选后点「删除选中」" %
                                 (fmt_size(engine.BIG_FILE_MIN), total))

    def _busying(self):
        return bool((self.cleaner and self.cleaner.isRunning()) or
                    (self.worker and self.worker.isRunning()))

    def on_del_big(self):
        sel = self._sel_big()
        if not sel:
            return
        paths = [p for p, _s in sel]
        total = sum(s for _p, s in sel)
        shown = ""
        for p, s in sel[:8]:
            shown += "· %s <span style='color:%s'>(%s)</span><br>" % (
                htmlmod.escape(os.path.basename(p) or p), C_MUT, fmt_size(s))
        if len(sel) > 8:
            shown += "· … 以及另外 %d 个<br>" % (len(sel) - 8)
        msg = ("将删除你勾选的 <b>%d</b> 个文件，共 <b>%s</b>：<br><br>%s<br>"
               "<span style='color:%s'>只删这些勾选项；占用中的文件自动跳过。"
               "系统目录（Windows / Program Files）里的文件会被护栏拒绝。</span>"
               % (len(sel), fmt_size(total), shown, C_T2))
        box = QMessageBox(self)
        box.setWindowTitle("确认删除大文件")
        box.setTextFormat(Qt.RichText)
        box.setText(msg)
        box.setIcon(QMessageBox.Warning)
        ok = box.addButton("删除这些文件", QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is not ok:
            return

        self._set_busy(True)
        self.status.setText("正在删除 %d 个文件…" % len(paths))
        self.cleaner = CleanWorker(None, file_paths=paths, label="大文件")
        self.cleaner.progress.connect(self._on_progress)
        self.cleaner.finished_ok.connect(self._on_del_files_done)
        self.cleaner.start()

    def _on_del_files_done(self, r):
        self._set_busy(False)
        self.pbar.setValue(100)
        self.status.setText("已释放 %s · 删除 %s 个文件" % (fmt_size(r.freed), fmt_num(r.files)))
        keep = []
        if self.survey:
            gone = set(p for (_t, _n, p, _f, _c) in getattr(r, "items", []))
            keep = [row for row in self.survey.big_files if row[0] not in gone]
            self.survey.big_files = keep
        self._fill_big()
        QMessageBox.information(
            self, "删除完成",
            "<b style='color:%s;font-size:15px'>已释放 %s</b><br><br>"
            "删除 %s 个文件%s%s。" % (C_T1, fmt_size(r.freed), fmt_num(r.files),
                                ("，%s 个被占用已跳过" % fmt_num(r.locked)) if r.locked else "",
                                ("，%s 个位于系统目录已拒绝" % fmt_num(getattr(r, "refused", 0)))
                                if getattr(r, "refused", 0) else ""))

    # ---------------- 明细对话框 ----------------
    def open_target_detail(self):
        if not self.survey:
            QMessageBox.information(self, "还没有扫描", "请先点「开始扫描」。")
            return
        row = self.tgt_table.currentRow()
        if row < 0:
            QMessageBox.information(self, "先选一项", "请先在列表里点中一行，再点「查看明细」。")
            return
        rows = getattr(self, "_tgt_rows", [])
        tgt = rows[row] if 0 <= row < len(rows) else None
        if tgt is None:
            return
        if tgt.kind not in ("dir", "file", "files"):
            QMessageBox.information(
                self, "不支持逐项删除",
                "「%s」由系统接口处理（回收站/服务/预取等），无法拆成单个文件。<br><br>"
                "在列表里勾选它，再点「一键清理」。" % tgt.name)
            return
        dlg = TargetDetailDialog(self, tgt)
        dlg.exec_()


    def _fill_insights(self, s):
        colors = {"danger": C_T3, "warn": C_T2, "good": C_T1, "info": C_ACC}
        names = {"danger": "严重", "warn": "注意", "good": "良好", "info": "提示"}
        names = {k: i18n.tr(v) for k, v in names.items()}
        parts = ["<div style='padding:2px 2px 8px 2px;color:%s;font-size:12px;'>%s</div>"
                 % (C_DIM, i18n.tr("基于扫描结果自动生成的建议，按重要性排序"))]
        for ins in s.insights:
            c = colors.get(ins.level, C_ACC)
            n = names.get(ins.level, "提示")
            parts.append(
                "<table cellspacing='0' cellpadding='0' width='100%%' "
                "style='margin-bottom:7px;'><tr>"
                "<td width='3' bgcolor='%s' style='border-radius:2px;'></td>"
                "<td bgcolor='%s' style='padding:10px 13px;border-radius:0 8px 8px 0;'>"
                "<span style='color:%s;font-size:10px;font-weight:600;'>[%s]</span> "
                "<span style='color:%s;font-size:13px;font-weight:600;'>%s</span>"
                "<div style='color:%s;font-size:12px;margin-top:3px;'>%s</div>%s"
                "</td></tr></table>" % (
                    c, C_CARD, c, n, C_FG, htmlmod.escape(i18n.tr(ins.title)),
                    C_DIM, htmlmod.escape(i18n.tr(ins.detail)),
                    ("<div style='color:%s;font-size:11.5px;margin-top:4px;'>→ %s</div>"
                     % (C_MUT, htmlmod.escape(i18n.tr(ins.action)))) if ins.action else ""))
        self.insight_view.setHtml("".join(parts))

    # ==================================================================
    def on_clean_clicked(self):
        if not self.survey:
            return
        sel = self._selected_targets()
        if not sel:
            QMessageBox.information(self, "没有选中项", "请先在「可清理项」里勾选要清理的内容。")
            return
        total = sum(t.nbytes for t in sel)
        has_t3 = any(t.tier == 3 for t in sel)
        msg = "将清理你勾选的 <b>%d 项</b>，预计释放 <b>%s</b>：<br><br>" % (len(sel), fmt_size(total))
        for t in sel[:10]:
            msg += "· %s <span style='color:%s'>%s</span><br>" % (
                htmlmod.escape(t.name), C_MUT, fmt_size(t.nbytes))
        if len(sel) > 10:
            msg += "· … 以及另外 %d 项<br>" % (len(sel) - 10)
        msg += ("<br><span style='color:%s'>只清理上面这些勾选项，"
                "重复文件和大文件不会被动到。</span><br>"
                "占用的自动跳过，不影响流程。" % C_DIM)
        if has_t3:
            msg += ("<br><span style='color:%s'>注意：包含 T3 系统级项目，"
                    "删除后可能失去旧系统回退或搜索加速能力。</span>" % C_T3)
        if not is_admin():
            msg += ("<br><br><span style='color:%s'>当前非管理员权限，"
                    "系统目录会被跳过。</span>" % C_T2)
        box = QMessageBox(self)
        box.setWindowTitle("确认清理")
        box.setTextFormat(Qt.RichText)
        box.setText(msg)
        box.setIcon(QMessageBox.Question)
        ok = box.addButton("开始清理", QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is not ok:
            return

        self._set_busy(True)
        self.btn_clean.setText("清理中…")
        self.cleaner = CleanWorker(sel)
        self.cleaner.progress.connect(self._on_progress)
        self.cleaner.item_done.connect(
            lambda n, f, c, l: self.status.setText("已清理 %s · %s" % (n, fmt_size(f))))
        self.cleaner.finished_ok.connect(self._on_clean_done)
        self.cleaner.start()

    def _on_clean_done(self, r):
        self._set_busy(False)
        self.btn_clean.setText("一键清理")
        self.pbar.setValue(100)
        self.status.setText("清理完成 · 释放 %s · %s 个文件" % (fmt_size(r.freed), fmt_num(r.files)))
        msg = ("<b style='color:%s;font-size:16px'>已释放 %s</b><br><br>"
               "清理文件 %s 个%s" % (C_T1, fmt_size(r.freed), fmt_num(r.files),
                                 ("，%s 个正在使用被跳过" % fmt_num(r.locked)) if r.locked else ""))
        QMessageBox.information(self, "清理完成", msg)
        # 不重新扫描：只把刚才清理掉的量从结果里原地扣除，界面数字直接恢复原状
        self._deduct_cleaned(r)

    def _deduct_cleaned(self, r):
        """清理完成后不再重新扫描，把已释放的量从 survey 里扣掉并刷新界面。"""
        s = self.survey
        if s is None:
            return
        cleared_names = {item[1] for item in r.items}
        for t in s.targets:
            if t.name in cleared_names:
                t.nbytes = 0
                t.nfiles = 0
        s.total_bytes = max(0, s.total_bytes - r.freed)
        s.total_files = max(0, s.total_files - r.files)
        self._update_stats(s)
        self._fill_target_table()
        self._fill_big()
        self._fill_insights(s)
        self._sync_mini(force=True)

    # ---------------- 内存清理 ----------------
    def on_mem_clicked(self):
        total, avail, load = engine.mem_status()
        if not total:
            QMessageBox.warning(self, "读取失败", "无法读取物理内存信息。")
            return
        dlg = MemCleanDialog(self, total, avail, load)
        if dlg.exec_() != QDialog.Accepted:
            return
        opts = dlg.options()
        if not any(opts.values()):
            QMessageBox.information(self, "没有选中", "至少勾选一个要清理的内存区域。")
            return
        self._start_mem_clean(opts, silent=False, auto=False)

    def _on_mem_done(self, r):
        silent = bool(getattr(self, "_mem_silent", False))
        auto = bool(getattr(self, "_mem_auto", False))
        self._set_busy(False)
        self.btn_mem.setText("清理内存")
        try:
            self.mm_clean_btn.setEnabled(True)
        except Exception:
            pass
        try:
            self._refresh_mem_page()
        except Exception:
            pass
        if r is None:
            self._set_progress(0, animate=False)
            self.status.setText("内存清理失败")
            if not silent:
                QMessageBox.warning(self, "清理失败", "内存清理过程出错，系统未受影响。")
            return
        self.pbar.setValue(100)
        self.mem_row.refresh(r)
        if auto:
            self.status.setText("自动清理完成 · 释放 %s · 占用 %d%% → %d%%"
                                % (fmt_size(r.freed), r.load_before, r.load_after))
        else:
            self.status.setText("内存清理完成 · 释放 %s · 占用 %d%% → %d%%"
                                % (fmt_size(r.freed), r.load_before, r.load_after))
        extra = []
        extra.append("已释放 %d 个进程的内存" % r.procs)
        if getattr(r, "sysws", False):
            extra.append("系统工作集已交还")
        if r.filecache:
            extra.append("系统文件缓存已裁剪")
        if getattr(r, "volume", False):
            extra.append("卷缓存已刷新")
        if getattr(r, "modified", False):
            extra.append("修改页缓存已刷回磁盘")
        extra.append("系统待机缓存已清空" if r.standby else "系统待机缓存未清空（需管理员）")
        if getattr(r, "registry", False):
            extra.append("注册表缓存已刷新")
        if getattr(r, "combine", False):
            extra.append("内存列表已合并")
        if not silent:
            msg = ("<b style='color:%s;font-size:16px'>释放 %s</b><br><br>"
                   "内存占用 %d%% → <b>%d%%</b>，可用 %s<br><br>"
                   "<span style='color:%s'>%s</span>"
                   % (C_T1, fmt_size(r.freed), r.load_before, r.load_after,
                      fmt_size(r.avail_after), C_DIM, "　·　".join(extra)))
            QMessageBox.information(self, "内存已清理", msg)
        QTimer.singleShot(1500, lambda: self._set_progress(0, animate=False))

    def on_del_dups(self):
        if not self.dup_done:
            QMessageBox.information(self, "还没查找",
                                    "先在本页选好盘，点「开始查找」找出重复文件。")
            return
        paths = self._collect_dup_paths()
        if not paths:
            QMessageBox.information(self, "没有选中", "每组的第一份被标记为「保留」，其余可勾选删除。")
            return
        total = 0
        for p in paths:
            try:
                total += os.path.getsize(p)
            except OSError:
                pass
        msg = ("将删除 <b>%d 个</b>重复副本，释放约 <b>%s</b>。<br><br>"
               "每组至少保留一份，被删除的只是内容完全相同的副本。<br>"
               "<span style='color:%s'>程序目录内的文件已默认不勾选，如需删除请逐项确认。</span>"
               % (len(paths), fmt_size(total), C_T2))
        # 跨位置的副本（典型：不同整合包各自的 mods）额外提醒一次
        spread = getattr(self, "_dup_spread", 0)
        if spread:
            msg += ("<br><br><span style='color:%s'>其中 <b>%d 组</b>分布在多个不同位置"
                    "（例如不同整合包各自的 mods），内容一样但可能各有各的用处，"
                    "删错会让某个整合包缺模组。</span>" % (C_T3, spread))
        box = QMessageBox(self)
        box.setWindowTitle("删除重复文件")
        box.setTextFormat(Qt.RichText)
        box.setText(msg)
        box.setIcon(QMessageBox.Warning)
        ok = box.addButton("删除", QMessageBox.DestructiveRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is not ok:
            return

        self._set_busy(True)
        self.btn_dup_del.setText("删除中…")
        self.cleaner = CleanWorker([], dup_paths=paths)
        self.cleaner.progress.connect(self._on_progress)
        self.cleaner.finished_ok.connect(self._on_dup_deleted)
        self.cleaner.start()

    def _on_dup_deleted(self, r):
        self._set_busy(False)
        self.btn_dup_del.setText("删除选中副本")
        QMessageBox.information(self, "完成", "已删除 %s 个文件，释放 %s。" %
                                (fmt_num(r.files), fmt_size(r.freed)))
        # 只重查重复文件，不重扫磁盘
        QTimer.singleShot(300, self.start_dup_scan)

    # ==================================================================
    def export_report(self):
        if not self.survey:
            QMessageBox.information(self, "先扫描", "请先完成一次扫描。")
            return
        from report import build_html
        base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) \
            else os.path.dirname(os.path.abspath(__file__))
        out = os.path.join(base, ("%s_%s.html" % ("Disk_Cleanup_Report" if i18n.LANG == "en" else "磁盘清理报告", time.strftime("%Y%m%d_%H%M%S"))))
        try:
            with open(out, "w", encoding="utf-8") as f:
                f.write(build_html(self.survey, APP_VER, i18n.LANG))
            QMessageBox.information(self, "已导出", "报告已保存到：\n%s" % out)
            try:
                os.startfile(out)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "导出失败", str(e))


# ======================================================================
def proc_stats():
    """返回 (工作集 MB, 峰值工作集 MB, 累计 CPU 秒)。"""
    try:
        class PMC(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_uint), ("PageFaultCount", ctypes.c_uint),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(h), ctypes.byref(pmc), pmc.cb)
        ws = pmc.WorkingSetSize / 1048576.0
        peak = pmc.PeakWorkingSetSize / 1048576.0
        cpu = 0.0
        try:
            c = ctypes.c_ulonglong(0)
            e = ctypes.c_ulonglong(0)
            k = ctypes.c_ulonglong(0)
            u = ctypes.c_ulonglong(0)
            ft = ctypes.c_ulonglong(0)
            ft2 = ctypes.c_ulonglong(0)
            ctypes.windll.kernel32.GetProcessTimes(
                ctypes.c_void_p(h), ctypes.byref(c), ctypes.byref(e),
                ctypes.byref(k), ctypes.byref(u))
            cpu = (k.value + u.value) / 1e7
        except Exception:
            pass
        return ws, peak, cpu
    except Exception:
        return 0, 0, 0


def _enable_dpi_awareness():
    """让进程真正按物理像素渲染（PerMonitorV2）。

    PyInstaller 打出来的 exe 没有 DPI manifest，默认是 unaware：125% / 150% /
    200% 缩放下 Windows 会把整个窗口当位图放大，字、线条、圆角就都糊了。
    """
    if sys.platform != "win32":
        return
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def _round_corners(win):
    """Windows 11 的 DWM 圆角（33 = DWMWA_WINDOW_CORNER_PREFERENCE，2 = ROUND）。

    不透明窗口交给 DWM 裁圆角，比整窗分层合成清晰得多，也不掉帧。
    """
    if sys.platform != "win32":
        return
    try:
        hwnd = ctypes.c_void_p(int(win.winId()))
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
    except Exception:
        pass


def main():
    if sys.platform != "win32":
        print("仅支持 Windows")
        return
    _enable_dpi_awareness()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    try:
        # 125% / 150% 这类非整数缩放不要四舍五入，否则整窗会有半像素错位
        QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    # 文本接口先打上 i18n 补丁，之后所有 setText 才会跟着语言走
    i18n.install()
    # --lang en 可以用英文启动（默认中文）
    for i, a in enumerate(sys.argv):
        if a == "--lang" and i + 1 < len(sys.argv):
            i18n.set_lang(sys.argv[i + 1])
        elif a.startswith("--lang="):
            i18n.set_lang(a.split("=", 1)[1])
    try:
        base = QStyleFactory.create("Fusion")
        app.setStyle(DarkStyle(base) if base is not None else "Fusion")
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor(C_BG))
        pal.setColor(QPalette.WindowText, QColor(C_FG))
        pal.setColor(QPalette.Base, QColor("#131A22"))
        pal.setColor(QPalette.AlternateBase, QColor(C_CARD))
        pal.setColor(QPalette.Text, QColor(C_FG))
        pal.setColor(QPalette.Button, QColor(C_BG2))
        pal.setColor(QPalette.ButtonText, QColor(C_FG))
        pal.setColor(QPalette.BrightText, QColor("#FFFFFF"))
        pal.setColor(QPalette.Highlight, QColor(C_ACC))
        pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
        pal.setColor(QPalette.ToolTipBase, QColor(C_CARD))
        pal.setColor(QPalette.ToolTipText, QColor(C_FG))
        pal.setColor(QPalette.Mid, QColor("#33404F"))
        pal.setColor(QPalette.Midlight, QColor("#2E3948"))
        pal.setColor(QPalette.Dark, QColor("#2A3441"))
        pal.setColor(QPalette.Shadow, QColor("#1A212A"))
        pal.setColor(QPalette.Light, QColor("#3A4759"))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor(C_MUT))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(C_MUT))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(C_MUT))
        app.setPalette(pal)
    except Exception:
        pass
    # 圆体：随包带一份，注册失败就退回系统雅黑（字还是能正常显示）
    fam = load_ui_font()
    global QSS
    QSS = QSS.replace("@FONT@", '"%s","Microsoft YaHei UI","Microsoft YaHei","Segoe UI"'
                      % fam)
    try:
        app.setFont(ui_font(13.5))
    except Exception:
        pass

    icon_path = res_path("icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # 建窗前整理一次内存：回收启动期临时对象并冻结长期存活的模块/标准库对象，
    # 之后每次 GC 都不用再扫描它们；同时放宽阈值，减少扫描时的回收抖动。
    engine.tune_gc()
    w = MainWindow()
    w.show()

    shot = None
    for i, a in enumerate(sys.argv):
        if a == "--shot" and i + 1 < len(sys.argv):
            shot = sys.argv[i + 1]
    tab = 0
    for i, a in enumerate(sys.argv):
        if a == "--shot-tab" and i + 1 < len(sys.argv):
            tab = int(sys.argv[i + 1])
    if shot:
        state = {"n": 0}
        shot_all = "--shot-all" in sys.argv

        def _pump(sec):
            """让事件循环真的跑起来；time.sleep 会把动画定时器一起冻住。"""
            end = time.time() + sec
            while time.time() < end:
                QApplication.processEvents()
                time.sleep(0.01)

        def grab():
            if shot_all:
                for i in range(w.stack.count()):
                    try:
                        w.nav.select(i, animate=False)
                    except Exception:
                        pass
                    _pump(0.45)
                    w.grab().save(shot.replace(".png", "_%d.png" % i))
            else:
                try:
                    w.nav.select(tab, animate=False)
                except Exception:
                    pass
                _pump(0.45)
                w.grab().save(shot)
            ws, peak, cpu = proc_stats()
            sys.stderr.write("MEM working=%.1fMB peak=%.1fMB cpu=%.1fs elapsed=%.1fs\n"
                             % (ws, peak, cpu, time.time() - T_START))
            app.quit()

        def poll():
            state["n"] += 1
            if w.survey is not None or state["n"] > 300 or "--no-scan" in sys.argv:
                QTimer.singleShot(900, grab)
            else:
                QTimer.singleShot(500, poll)

        QTimer.singleShot(1200, poll)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
