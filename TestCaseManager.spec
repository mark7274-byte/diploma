# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('C:\\Users\\asana\\Desktop\\beta_diploma\\styles.qss', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\ai_config.json', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\en.json', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\ru.json', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\styles_light.qss', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\logo_icon.png', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\logo_tcm.png', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\logo_text.png', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\turso_config.json', '.'), ('C:\\Users\\asana\\Desktop\\beta_diploma\\icons', 'icons')]
binaries = []
hiddenimports = []
tmp_ret = collect_all('libsql')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('sqlite3')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['C:\\Users\\asana\\Desktop\\beta_diploma\\app.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='TestCaseManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='TestCaseManager',
)
