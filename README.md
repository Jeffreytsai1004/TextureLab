# TextureLab - Texture channel compositing tool

一个用于将独立的纹理通道（R、G、B、A）合成为完整RGB或RGBA贴图的Windows桌面应用程序。

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## 功能特性

### 核心功能
- ✅ 支持分别导入R、G、B、A通道的源图像文件
- ✅ 每个通道可选择从源图像的R/G/B/A任意通道提取数据，或使用灰度值
- ✅ 支持通道反转选项
- ✅ 实时预览合成结果
- ✅ 支持多种输出格式：PNG、TGA、TIFF、EXR、BMP、JPEG、PSD
- ✅ 支持批量处理模式
- ✅ 支持拖拽导入图像
- ✅ 记住上次使用的设置和路径（JSON配置文件持久化）

### 界面设计
- 🎨 现代化深色主题GUI界面（CustomTkinter）
- 📁 左侧四个通道输入区域，每个包含：
  - 文件选择按钮及路径显示
  - 通道来源下拉菜单（R/G/B/A/灰度）
  - 反转复选框
  - 缩略图预览
- 🖼️ 右侧预览区域：
  - 显示合成后的贴图
  - 支持缩放查看
  - 显示图像尺寸和通道信息
- ⚙️ 底部输出设置区域：
  - 格式选择下拉菜单
  - 分辨率设置（宽×高）
  - 输出路径选择
  - 单张/批量导出按钮
- 📋 顶部菜单栏：文件操作、批量模式切换、帮助文档

## 安装

### 环境要求
- Python 3.8 或更高版本
- Windows 10/11 操作系统

### 安装依赖

```bash
# 克隆或下载项目后，进入项目目录
cd TextureLab

# 安装依赖
pip install -r requirements.txt
```

### 依赖说明

| 包名 | 用途 | 必需 |
|------|------|------|
| customtkinter | 现代化GUI框架 | ✅ |
| Pillow | 基础图像处理 | ✅ |
| opencv-python | 高精度图像处理 | ✅ |
| numpy | 数组操作 | ✅ |
| tkinterdnd2 | 拖拽支持 | ✅ |
| imageio | EXR格式支持 | ⭕ 推荐 |
| psd-tools | PSD格式读取 | ⭕ 可选 |

## 使用方法

### 启动应用

```bash
python main.py
```

### 基本工作流程

1. **导入通道图像**
   - 点击各通道区域的"Select File"按钮
   - 或直接拖拽图像文件到对应通道区域

2. **配置通道设置**
   - 从下拉菜单选择要提取的源通道（R/G/B/A/灰度）
   - 勾选"反转"选项可反转通道值

3. **设置输出参数**
   - 选择输出格式
   - 设置输出分辨率
   - 选择保存路径

4. **导出结果**
   - 点击"导出"按钮保存单张图像
   - 或切换到批量模式处理多组图像

### 批量处理

1. 点击菜单栏的"批量模式"按钮
2. 点击"扫描目录"选择包含通道图像的文件夹
3. 程序会自动识别符合命名规则的图像组：
   - 后缀模式：`texture_R.png`, `texture_G.png`, `texture_B.png`, `texture_A.png`
   - 前缀模式：`R_texture.png`, `G_texture.png`, `B_texture.png`, `A_texture.png`
4. 确认待处理列表后点击"开始处理"

## 项目结构

```
TextureLab/
├── main.py                    # 主程序入口
├── requirements.txt           # 依赖列表
├── README.md                  # 项目说明
├── config.json               # 配置文件（自动生成）
├── core/                     # 核心处理模块
│   ├── __init__.py
│   ├── image_processor.py    # 图像处理核心
│   └── batch_processor.py    # 批量处理模块
├── ui/                       # 用户界面模块
│   ├── __init__.py
│   └── main_window.py        # 主窗口界面
└── utils/                    # 工具模块
    ├── __init__.py
    └── config_manager.py     # 配置管理
```

## 支持的图像格式

### 输入格式
- PNG (`.png`)
- JPEG (`.jpg`, `.jpeg`)
- TGA (`.tga`)
- TIFF (`.tiff`, `.tif`)
- BMP (`.bmp`)
- EXR (`.exr`) - 需要 imageio
- PSD (`.psd`) - 需要 psd-tools
- HDR (`.hdr`)

### 输出格式
- PNG - 8位，支持Alpha
- TGA - 8位，支持Alpha
- TIFF - 16位，支持Alpha
- EXR - 32位浮点，支持Alpha
- BMP - 8位，不支持Alpha
- JPEG - 8位，不支持Alpha
- PSD - 导出为TIFF格式

## 配置文件

应用程序会在以下位置创建配置文件：
- Windows: `%APPDATA%/TextureLab/config.json`

配置文件保存内容：
- 上次使用的输入/输出目录
- 输出格式和分辨率设置
- 各通道的源通道和反转设置
- 窗口位置和大小
- 最近打开的文件列表

## 开发说明

### 技术栈
- **GUI框架**: CustomTkinter (基于Tkinter的现代化UI库)
- **图像处理**: Pillow + OpenCV
- **高精度格式**: imageio (EXR), psd-tools (PSD)

### 代码规范
- 使用面向对象设计
- 类和方法命名遵循PEP 8规范
- 界面文本使用中文
- 日志输出使用英文
- 支持UTF-8编码

## 常见问题

### Q: 拖拽功能不工作？
A: 确保已安装 `tkinterdnd2` 包。某些情况下可能需要以管理员权限运行。

### Q: EXR格式无法读取？
A: 请安装 `imageio` 包：`pip install imageio`

### Q: PSD文件预览不正确？
A: 请安装 `psd-tools` 包：`pip install psd-tools`

### Q: 图像合成后颜色不正确？
A: 检查各通道的"来源"设置，确保选择了正确的源通道。

## 许可证

MIT License

## 更新日志

### v1.0.0
- 初始版本发布
- 完整的通道合成功能
- 批量处理支持
- 现代化深色主题界面