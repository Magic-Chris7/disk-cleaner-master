# -*- coding: utf-8 -*-
"""
中英文切换。

思路：不改调用点，直接给 Qt 的 setText / setToolTip 打补丁——
控件拿到的永远是中文原文，补丁把它换成当前语言再交给 Qt；
同时把中文原文记在控件上，切语言时按原文重新翻一遍即可。

以中文原文为键的另一个好处：源码里读得到的文案就是词典的键，
加新文案时忘了加条目，界面上也只是显示中文，不会崩。
"""

import re
import sys

LANG = "zh"
LABELS = {"zh": "中", "en": "EN"}

# 词典：中文原文 -> 英文。含 %s / %d 的条目按模板匹配（顺序无关）。
from tr_dict import TR  # noqa: E402  （放在这里，i18n 的其余部分不依赖它）

# 后缀规则：中文里的「X 缓存 / X 日志」这类组合，英文是后缀，可以自动生成
SUFFIX = [
    ("缓存目录", " cache dir"),
    ("缓存", " cache"),
    ("日志目录", " log dir"),
    ("日志", " logs"),
    ("临时文件", " temp files"),
    ("临时目录", " temp dir"),
    ("转储文件", " dump files"),
    ("转储", " dump"),
    ("安装包", " installers"),
    ("着色器缓存", " shader cache"),
    ("索引", " index"),
]

_TMPL = []
_CACHE = {}
_ready = False


_CJK = re.compile(r"[\u4e00-\u9fff]")
_PH = re.compile(r"%[-+0-9.]*[sdif]")
_PH_KEEP = re.compile(r"(%[-+0-9.]*[sdif])")


def _split_tpl(s):
    """按 %s / %d / %.1f 这类占位符切开。"""
    parts = _PH.split(s)
    return parts, len(parts) - 1


def _rebuild(tpl, vals):
    out = []
    it = iter(vals)
    for piece in _PH_KEEP.split(tpl):
        if _PH.fullmatch(piece or ""):
            try:
                v = next(it)
            except StopIteration:
                v = ""
            # 占位符吃进来的如果是中文短语（「健康」「微信」），单独再翻一次：
            # 「%s 分」→「%s」时 %s≈健康，不翻就会拼出「健康 92」；
            # 「%s 缓存」同理。递归有 _CACHE 兜底，且短词不会再次命中带占位符的模板。
            if isinstance(v, str) and _CJK.search(v):
                v2 = tr(v)
                if v2 != v:
                    v = v2
            out.append(str(v))
        else:
            out.append(piece)
    # 英文模板里写成 %% 的百分号，在这里还原
    return "".join(out).replace("%%", "%")


def _prepare():
    global _ready
    if _ready:
        return
    for zh, en in TR.items():
        if _PH.search(zh):
            # 模板里的 %% 到运行时只剩一个 %，这里先换成哨兵再转义
            parts, n = _split_tpl(zh.replace("%%", "\x00"))
            # 用 (.*?) 逐个咬住占位符，^...$ 整体锚定，避免只翻一半
            body = "(.*?)".join(re.escape(p) for p in parts)
            body = body.replace(re.escape("\x00"), "%")
            try:
                rx = re.compile("^" + body + "$", re.S)
            except re.error:
                continue
            _TMPL.append((len(zh), rx, en))
    _TMPL.sort(key=lambda x: -x[0])
    _ready = True


def tr(s):
    """把一段中文换成当前语言。找不到就原样返回。"""
    if LANG == "zh" or not s or not isinstance(s, str):
        return s
    hit = _CACHE.get(s)
    if hit is not None:
        return hit
    _prepare()
    out = TR.get(s)
    if out is None:
        for _, rx, en in _TMPL:
            m = rx.match(s)
            if m:
                out = _rebuild(en, m.groups())
                break
    if out is None:
        # 后缀规则兜底：只处理短的、明显是名词短语的串
        if len(s) <= 24 and not s.startswith("http"):
            for zh, en in SUFFIX:
                if s.endswith(zh) and len(s) > len(zh):
                    head = s[:-len(zh)].strip()
                    if _CJK.search(head):
                        continue
                    out = head + en
                    break
    if out is None or out == s:
        out = s
        _CACHE[s] = s
    else:
        if len(_CACHE) < 6000:
            _CACHE[s] = out
    return out


# ---------------------------------------------------------------- 补丁
_PATCHED = False


def _wrap_text(cls, name="setText"):
    orig = getattr(cls, name, None)
    if orig is None:
        return

    def wrapper(self, text, *a, **kw):
        if isinstance(text, str):
            try:
                self._zh_text = text
            except Exception:
                pass
            text = tr(text)
        return orig(self, text, *a, **kw)

    setattr(cls, name, wrapper)


def _wrap_tip():
    from PyQt5.QtWidgets import QWidget
    orig = QWidget.setToolTip

    def wrapper(self, text, *a, **kw):
        if isinstance(text, str):
            try:
                self._zh_tip = text
            except Exception:
                pass
            text = tr(text)
        return orig(self, text, *a, **kw)

    QWidget.setToolTip = wrapper


def install():
    """给 Qt 的文本接口打补丁（进程内只装一次）。"""
    global _PATCHED
    if _PATCHED:
        return
    from PyQt5.QtWidgets import QAbstractButton, QLabel, QLineEdit, QAction
    _wrap_text(QLabel)
    _wrap_text(QAbstractButton)
    _wrap_text(QLineEdit, "setPlaceholderText")
    _wrap_tip()
    if QAction is not None:
        _wrap_text(QAction)

    # 表格 / 树的单元项：原文记在 UserRole+7 里，切语言时按列重设
    from PyQt5.QtWidgets import QTableWidgetItem, QTreeWidgetItem
    for cls in (QTableWidgetItem, QTreeWidgetItem):
        orig = cls.setText
        if cls is QTableWidgetItem:
            def wrapper(self, text, _o=orig):
                if isinstance(text, str):
                    self.setData(0x0107, text)
                    text = tr(text)
                _o(self, text)
        else:
            def wrapper(self, col, text, _o=orig):
                if isinstance(text, str):
                    self.setData(col, 0x0107, text)
                    text = tr(text)
                _o(self, col, text)
        cls.setText = wrapper
    _PATCHED = True


def _retranslate_widgets():
    from PyQt5.QtWidgets import QApplication
    for w in QApplication.allWidgets():
        zh = getattr(w, "_zh_text", None)
        if isinstance(zh, str):
            try:
                w.setText(zh)       # 补丁会按新语言重翻
            except Exception:
                pass
        zh = getattr(w, "_zh_tip", None)
        if isinstance(zh, str):
            try:
                w.setToolTip(zh)
            except Exception:
                pass


def _retranslate_items():
    from PyQt5.QtWidgets import (QApplication, QTableWidget, QTreeWidget,
                                 QTableWidgetItem, QTreeWidgetItem)
    for w in QApplication.allWidgets():
        if isinstance(w, QTableWidget):
            # 列头是 setHorizontalHeaderLabels 建的，不走 setText 补丁，
            # 所以要单独在这里按登记的中文原文重翻一遍。
            for c in range(w.columnCount()):
                hit = w.horizontalHeaderItem(c)
                if hit is None:
                    continue
                zh = hit.data(0x0107)
                if not isinstance(zh, str):
                    zh = hit.text()          # 兜底：把当前文字当原文登记
                    if zh and _CJK.search(zh):
                        hit.setData(0x0107, zh)
                if isinstance(zh, str) and zh:
                    hit.setText(zh)
            for r in range(w.rowCount()):
                for c in range(w.columnCount()):
                    it = w.item(r, c)
                    if it is not None:
                        zh = it.data(0x0107)
                        if isinstance(zh, str):
                            it.setText(zh)
        elif isinstance(w, QTreeWidget):
            hdr = w.headerItem()
            if hdr is not None:
                for c in range(w.columnCount()):
                    zh = hdr.data(c, 0x0107)
                    if not isinstance(zh, str):
                        zh = hdr.text(c)
                        if zh and _CJK.search(zh):
                            hdr.setData(c, 0x0107, zh)
                    if isinstance(zh, str) and zh:
                        hdr.setText(c, zh)
            stack = [w.topLevelItem(i) for i in range(w.topLevelItemCount())]
            while stack:
                it = stack.pop()
                for c in range(w.columnCount()):
                    zh = it.data(c, 0x0107)
                    if isinstance(zh, str):
                        it.setText(c, zh)
                for i in range(it.childCount()):
                    stack.append(it.child(i))


_HOOKS = []


def on_change(fn):
    """注册语言切换后的刷新回调（重建表格内容之类）。"""
    if fn not in _HOOKS:
        _HOOKS.append(fn)



def sweep(root):
    """把「构造时就带着中文」的控件补登记一遍。

    Qt 的 QLabel("中文") / QPushButton("中文") 走的是 C++ 构造函数，不会经过
    setText，所以补丁抓不到。等界面搭完扫一遍，把原文记进 _zh_text，
    切语言时才能翻得回来。
    """
    if root is None:
        return
    from PyQt5.QtWidgets import (QWidget, QLabel, QAbstractButton, QTableWidget,
                                 QTreeWidget, QMenu)
    try:
        widgets = [root] + root.findChildren(QWidget)
    except Exception:
        return
    for w in widgets:
        try:
            if isinstance(w, (QLabel, QAbstractButton)) and not hasattr(w, "_zh_text"):
                t = w.text()
                if t and _CJK.search(t):
                    w.setText(t)
            if not hasattr(w, "_zh_tip"):
                tip = w.toolTip()
                if tip and _CJK.search(tip):
                    w.setToolTip(tip)
            if isinstance(w, QTableWidget):
                for c in range(w.columnCount()):
                    it = w.horizontalHeaderItem(c)
                    if it is not None and it.data(0x0107) is None:
                        txt = it.text()
                        if txt and _CJK.search(txt):
                            it.setText(txt)
                for r in range(w.rowCount()):
                    for c in range(w.columnCount()):
                        it = w.item(r, c)
                        if it is None or it.data(0x0107) is not None:
                            continue
                        txt = it.text()
                        if txt and _CJK.search(txt):
                            it.setText(txt)
            elif isinstance(w, QTreeWidget):
                hdr = w.headerItem()
                if hdr is not None:
                    for c in range(w.columnCount()):
                        if hdr.data(c, 0x0107) is None:
                            txt = hdr.text(c)
                            if txt and _CJK.search(txt):
                                hdr.setText(c, txt)
                stack = [w.topLevelItem(i) for i in range(w.topLevelItemCount())]
                while stack:
                    it = stack.pop()
                    for c in range(w.columnCount()):
                        if it.data(c, 0x0107) is None:
                            txt = it.text(c)
                            if txt and _CJK.search(txt):
                                it.setText(c, txt)
                    for i in range(it.childCount()):
                        stack.append(it.child(i))
            elif isinstance(w, QMenu):
                for act in w.actions():
                    if getattr(act, "_zh_text", None) is None:
                        txt = act.text()
                        if txt and _CJK.search(txt):
                            act.setText(txt)
        except Exception:
            continue


def set_lang(code):
    global LANG
    code = "en" if str(code).lower().startswith("en") else "zh"
    if code == LANG:
        return
    LANG = code
    _CACHE.clear()
    try:
        _retranslate_widgets()
        _retranslate_items()
    except Exception:
        pass
    for fn in list(_HOOKS):
        try:
            fn()
        except Exception:
            pass


def label():
    return LABELS["en" if LANG == "en" else "zh"]
