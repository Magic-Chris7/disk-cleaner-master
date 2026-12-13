# -*- coding: utf-8 -*-
"""磁盘清理大师 v3.1 正式版 打包配置（完整模块，不剔除任何 Qt/Python 组件）"""
import os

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
print("=== full build, binaries: %d ===" % len(a.binaries))

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="磁盘清理大师 v3.1",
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
