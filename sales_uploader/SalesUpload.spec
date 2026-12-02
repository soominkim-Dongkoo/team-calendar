# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
# pywin32 DLL 은 빌드에 쓰는 인터프리터의 것과 같은 버전이어야 한다.
# 경로를 하드코딩하면 venv 로 빌드할 때 win32api.pyd 와 DLL 버전이 엇갈려
# "DLL load failed while importing win32api" 가 난다.
import os, sysconfig
_pw32 = os.path.join(sysconfig.get_paths()['purelib'], 'pywin32_system32')
binaries = [(os.path.join(_pw32, 'pythoncom311.dll'), '.'),
            (os.path.join(_pw32, 'pywintypes311.dll'), '.')]
hiddenimports = ['win32com', 'win32com.client', 'pywintypes', 'pythoncom']
tmp_ret = collect_all('win32com')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['c:\\Users\\DKBIO\\Desktop\\경영기획팀\\AI\\Claude\\team-calendar\\sales_uploader\\upload_sales.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=['c:\\Users\\DKBIO\\Desktop\\경영기획팀\\AI\\Claude\\team-calendar\\sales_uploader'],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['pandas', 'numpy', 'PIL', 'matplotlib', 'scipy', 'xlwings', 'sqlalchemy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SalesUpload',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['c:\\Users\\DKBIO\\Desktop\\경영기획팀\\AI\\Claude\\team-calendar\\sales_uploader\\icon.ico'],
)
