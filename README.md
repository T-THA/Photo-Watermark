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
│   └── main.py             # 主程序入口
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
│   └── usage.md            # 使用说明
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

## 使用方法

1. 在项目根目录下创建 `images` 文件夹，并将需要添加水印的图片放入其中
2. 运行以下命令处理图片：
   ```bash
   # 处理images目录中的所有图片
   python core/main.py images
   
   # 指定字体大小、颜色和位置
   python core/main.py images -s 36 -c white -p bottom-right
   
   # 处理单个图片文件
   python core/main.py images/sample.jpg -s 24 -c "#FF0000" -p center
   ```
3. 处理后的图片将保存在 `watermark` 目录中

## 命令行参数

- `input_path`: 图片文件路径或包含图片的目录路径
- `-s, --font-size`: 字体大小 (默认: 30)
- `-c, --font-color`: 字体颜色，可以是颜色名称("red", "blue")或十六进制值("#FF0000") (默认: "white")
- `-p, --position`: 水印位置，可选值: top-left, top-right, bottom-left, bottom-right, center (默认: bottom-right)

## 运行测试

```bash
python -m unittest tests/test_exif_reader.py
python -m unittest tests/test_watermark.py
```