# 图片水印添加工具

一个基于Python的命令行工具，可以从图片的EXIF信息中提取拍摄时间，并将其作为水印添加到图片上。

## 功能特点

- 自动读取图片的EXIF信息，提取拍摄时间
- 在图片上添加日期水印
- 支持自定义水印字体大小、颜色和位置
- 支持处理单个图片文件或整个目录
- 支持多种图片格式（JPEG, PNG, TIFF等）

## 目录结构

```
.
├── core/                   # 核心程序目录
│   ├── main.py             # 主程序入口
│   └── add_custom_watermark.py  # 自定义水印文本工具
├── utils/                  # 工具模块目录
│   ├── cli.py              # 命令行参数解析模块
│   ├── exif_reader.py      # EXIF信息读取模块
│   └── watermark.py        # 水印处理模块
├── tests/                  # 测试文件目录
│   ├── test_exif_reader.py # EXIF信息读取模块测试
│   └── test_watermark.py   # 水印处理模块测试
├── images/                 # 存放原始图片文件（用户创建）
├── watermark/              # 存放处理后的图片文件（自动生成）
├── docs/                   # 项目文档
│   ├── usage.md            # 使用说明
│   ├── prd.md              # 产品需求文档
│   └── work_plan.md        # 工作计划文档
├── requirements.txt        # 项目依赖
├── README.md               # 项目说明文档
└── LICENSE                 # 许可证文件
```

## 安装要求

- Python 3.6+
- Pillow库
- exifread库

## 安装步骤

1. 克隆或下载本项目
2. 安装依赖包：
   ```bash
   pip install -r requirements.txt
   ```

## 命令行程序使用方法

### 基本语法

```bash
python core/main.py <输入路径> [选项]
```

### 参数说明

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| 输入路径 | 字符串 | 是 | 图片文件路径或包含图片的目录路径 |
| -s, --font-size | 整数 | 否 | 字体大小，默认30 |
| -c, --font-color | 字符串 | 否 | 字体颜色，默认"white" |
| -p, --position | 枚举 | 否 | 水印位置，默认"bottom-right" |

### 位置选项

- `top-left`: 左上角
- `top-right`: 右上角
- `bottom-left`: 左下角
- `bottom-right`: 右下角
- `center`: 居中

### 使用示例

1. 处理images目录中的所有图片：
   ```bash
   python core/main.py images
   ```

2. 指定字体大小、颜色和位置：
   ```bash
   python core/main.py images -s 36 -c white -p bottom-right
   ```

3. 处理单个图片文件：
   ```bash
   python core/main.py images/sample.jpg -s 24 -c "#FF0000" -p center
   ```

4. 使用自定义水印文本（需要交互输入）：
   ```bash
   python core/add_custom_watermark.py images -s 40 -c blue -p center
   ```

## 输出目录结构

根据输入类型，程序会自动创建相应的输出目录：

1. 处理单个文件时：输出到项目根目录下的 `watermark` 目录
2. 处理目录时：输出到与输入目录同级的 `{目录名}_watermark` 目录

例如：
- 处理 `images/sample.jpg` → 输出到 `watermark/sample_watermark.jpg`
- 处理 `images/` 目录 → 输出到 `images_watermark/` 目录

## 运行测试

```bash
python -m unittest tests/test_exif_reader.py
python -m unittest tests/test_watermark.py
```