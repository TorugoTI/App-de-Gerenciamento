# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_submodules

datas = [('ui/assets', 'ui/assets')]
if os.path.exists('config/firebase_public.json'):
    datas.append(('config/firebase_public.json', 'config'))

hiddenimports = ['keyring.backends.Windows'] + collect_submodules('ui')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'keyring.backends.Windows',
        'ui.codigo_recuperacao',
        'ui.login',
        'ui.menu',
        'ui.util',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['firebase_admin', 'google', 'pyrebase', 'tests', 'admin'],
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
    name='PetShopControl',
    icon='icone.ico',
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
)