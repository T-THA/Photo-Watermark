# 使用说明

## 目录结构

项目具有以下目录结构：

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

## 准备工作

1. 将需要添加水印的图片放入 `images` 目录中
2. 确保已安装所有依赖项：
   ```
   pip install -r requirements.txt
   ```

## 使用方法

### 处理整个目录

处理 `images` 目录中的所有图片：

```bash
python core/main.py images
```

这将处理 `images` 目录中的所有图片，并将添加水印后的图片保存到 `images_watermark` 目录中。

### 处理单个文件

处理单个图片文件：

```bash
python core/main.py images/sample.jpg
```

这将处理指定的图片文件，并将添加水印后的图片保存到 `watermark` 目录中。

### 自定义水印参数

可以使用以下参数自定义水印：

- `-s` 或 `--font-size`：设置字体大小（默认为30）
- `-c` 或 `--font-color`：设置字体颜色（可以是颜色名称如"red"或十六进制值如"#FF0000"，默认为"white"）
- `-p` 或 `--position`：设置水印位置（可选值：top-left、top-right、bottom-left、bottom-right、center，默认为bottom-right）

示例：

```bash
python core/main.py images -s 36 -c red -p bottom-right
```

## 输出结果

处理后的图片将根据输入类型保存到不同目录：

1. 处理单个文件时：输出到项目根目录下的 `watermark` 目录
2. 处理目录时：输出到与输入目录同级的 `{目录名}_watermark` 目录

例如：
- 处理 `images/sample.jpg` → 输出到 `watermark/sample_watermark.jpg`
- 处理 `images/` 目录 → 输出到 `images_watermark/` 目录

## 运行测试

项目包含单元测试，可以使用以下命令运行：

```bash
# 运行EXIF读取模块测试
python -m unittest tests/test_exif_reader.py

# 运行水印处理模块测试
python -m unittest tests/test_watermark.py

# 运行所有测试
python -m unittest discover tests
```