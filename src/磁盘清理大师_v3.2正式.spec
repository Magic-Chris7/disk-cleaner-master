# -*- coding: utf-8 -*-
"""磁盘清理大师 v3.2 正式版 打包配置（体积优化 + 字体子集）"""
import os

BAD = {
    # 软件 OpenGL 后备（程序从不创建 QOpenGLWidget/QOpenGLContext）
    "opengl32sw.dll",
    # QML / Quick 全家桶（程序只用 QtWidgets 自绘）
    "qt5quick.dll", "qt5qml.dll", "qt5qmlmodels.dll",
    "qt5dbus.dll", "qt5websockets.dll", "qt5network.dll",
    # libcrypto/libssl 被 Python 标准库 _hashlib.pyd / _ssl.pyd 依赖，必须保留
    "qt5svg.dll",
    # 依附于上述模块的插件
    "qwebgl.dll", "qtuiotouchplugin.dll", "qxdgdesktopportal.dll",
    "qsvg.dll", "qsvgicon.dll",
    # 不用的图片格式（程序图标为 ICO，其余均为自绘）
    "qwebp.dll", "qtiff.dll", "qjpeg.dll", "qicns.dll",
    "qgif.dll", "qtga.dll", "qwbmp.dll",
    # 无界面平台插件（Windows 窗口程序只用 qwindows）
    "qminimal.dll", "qoffscreen.dll",
    # ANGLE 三件套：qwindows.dll 只按需 LoadLibrary（不在其导入表），
    # 本程序纯 QWidget 自绘、零 OpenGL/QQuick 代码，永远不会触发加载，可安全删除
    "libglesv2.dll", "libegl.dll", "d3dcompiler_47.dll",
}


def _base(p):
    return os.path.basename(p.replace("\\", "/")).lower()


blocked = {}
a = Analysis(
    ["app.py"],
    pathex=[os.path.dirname(os.path.abspath(SPEC))],
    binaries=[],
    datas=[("icon.ico", "."), ("fonts/HarmonyOS_Sans_SC_Regular.ttf", "fonts")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)
for b in a.binaries:
    if _base(b[0]) in BAD or _base(b[0]).endswith(".qm"):
        blocked[_base(b[0])] = blocked.get(_base(b[0]), 0) + 1
a.binaries = [b for b in a.binaries if _base(b[0]) not in BAD and not _base(b[0]).endswith(".qm")]

# PyQt5 hook 会把 Qt translations 里的 *.qm 作为 datas 收集进来；
# 本程序自研 i18n（不用 QTranslator），这些翻译文件完全用不到，一并剔除
_qm_dropped = 0
_datas_kept = []
for item in a.datas:
    src = item[0]
    if src.lower().endswith(".qm"):
        _qm_dropped += 1
    else:
        _datas_kept.append(item)
a.datas = _datas_kept
print("=== dropped .qm datas: %d ===" % _qm_dropped)
print("=== EXCLUDED from binary ===")
for k in sorted(blocked):
    print("  ", k)
print("=== remaining binaries: %d ===" % len(a.binaries))

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="磁盘清理大师 v3.2",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="icon.ico",
    version="version_info.txt",
    uac_admin=True,
)
