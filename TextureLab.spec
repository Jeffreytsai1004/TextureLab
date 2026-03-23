# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for TextureLab
Texture channel compositing tool
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, collect_dynamic_libs

block_cipher = None

# 收集customtkinter的数据文件（主题等）
customtkinter_datas = collect_data_files('customtkinter')

# 收集tkinterdnd2的数据文件和动态库
# tkinterdnd2需要特殊处理，因为它包含平台特定的DLL
try:
    import tkinterdnd2
    tkdnd_path = os.path.dirname(tkinterdnd2.__file__)
    tkinterdnd2_datas = [(tkdnd_path, 'tkinterdnd2')]
except ImportError:
    tkinterdnd2_datas = []
    print("Warning: tkinterdnd2 not found")

# 收集imageio的数据文件（用于EXR支持）
try:
    imageio_datas = collect_data_files('imageio')
except Exception:
    imageio_datas = []

# 收集psd_tools的数据文件
try:
    psd_tools_datas = collect_data_files('psd_tools')
except Exception:
    psd_tools_datas = []

# 合并所有数据文件
datas = customtkinter_datas + tkinterdnd2_datas + imageio_datas + psd_tools_datas

# 添加应用程序图标
datas += [('icons/TextureLab.ico', 'icons')]

# 隐式导入的模块
hiddenimports = [
    'customtkinter',
    'tkinterdnd2',
    'tkinterdnd2.TkinterDnD',
    'PIL',
    'PIL._tkinter_finder',
    'PIL.Image',
    'PIL.ImageTk',
    'cv2',
    'numpy',
    'numpy._core',
    'numpy._core._methods',
    'numpy.lib',
    'numpy.lib.format',
    'core',
    'core.image_processor',
    'ui',
    'ui.main_window',
    'utils',
    'utils.config_manager',
]

# 可选依赖（如果安装了则包含）
try:
    import imageio
    hiddenimports.append('imageio')
    hiddenimports += collect_submodules('imageio')
except ImportError:
    pass

try:
    import psd_tools
    hiddenimports.append('psd_tools')
    hiddenimports += collect_submodules('psd_tools')
except ImportError:
    pass

# 收集子模块
hiddenimports += collect_submodules('customtkinter')
hiddenimports += collect_submodules('PIL')
hiddenimports += collect_submodules('cv2')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TextureLab',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 设置为False以隐藏控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icons/TextureLab.ico',  # 应用程序图标
)