# 🖼️ 图片水印工具

一款用于在本地批量为图片添加文字/简单水印的轻量化工具，包含图形化预览界面（Tkinter）与命令行工具。支持实时预览、缩放、拖拽平移与交互式水印定位，且可打包为 Windows 可执行文件。

---

## 🔍 主要功能

- 实时预览水印效果（可选显示/隐藏）
- 支持字体、字号、颜色、位置、像素偏移等参数
- 预览画布支持缩放（百分比 / 适应窗口）与拖拽平移
- 可在预览中交互式拖动水印并保存偏移
- 支持批量处理与命令行接口
- 提供 PyInstaller 打包示例，支持生成 Windows 可执行文件

---

## 📁 仓库结构（简要）

- core：水印引擎与文件处理逻辑
- gui：Tkinter GUI 组件（预览、设置、导出面板等）
- utils：命令行工具、EXIF 读取等辅助脚本
- tests：单元测试
- watermark_app：程序入口与打包配置

---

## ⚙️ 先决条件

- Python 3.8+
- Windows（开发/打包在 Windows 下进行更为方便）
- 建议使用虚拟环境

---

## 🚀 本地运行（Windows 推荐）

1. 克隆仓库并进入项目根目录：

```bash
1. git clone <repo-url>
1. cd <repo-root>
```

1. 建议创建并激活虚拟环境（Windows 示例）：

```powershell
1. python -m venv .venv
1. .\.venv\Scripts\activate
```

1. 安装依赖：

```bash
1. pip install -r watermark_app/requirements.txt
# 或项目根的 requirements.txt（若存在）
```

1. 运行 GUI（开发模式）：

```bash
1. python watermark_app/main.py
```

或直接使用仓库提供的启动脚本：

```powershell
1. start.bat
```

---

## 💻 命令行用法（示例）

仓库 utils 下包含命令行脚本示例。示例：

```bash
python utils/cli.py <输入路径> --font-size 30 --font-color white --position bottom-right
```

使用 `--help` 查看完整选项：

```bash
python utils/cli.py --help
```

---

## 📦 打包为 Windows 可执行文件（PyInstaller）

1. 安装 PyInstaller：

```bash
1. pip install pyinstaller
```

1. 使用仓库内的 spec 文件（推荐，确保资源被包含）：

```bash
1. cd watermark_app
1. pyinstaller main.spec
```

1. 单文件打包（可选）：

```bash
1. pyinstaller --onefile --name watermark_app main.py
```

构建产物通常位于 `watermark_app/dist/`。注意：Windows 下可能需要额外包含字体、图标等资源，并确保运行时依赖（如 C++ Redistributable）已安装。

---

## 📄 许可

详见仓库根目录 LICENSE 文件。
本项目采用 MIT 许可证。
