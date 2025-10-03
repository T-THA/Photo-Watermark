#!/bin/bash
# WaterMark Pro 启动脚本 (Linux/Mac)
# 自动检查Python环境和依赖包

echo "WaterMark Pro - 图片水印添加工具"
echo "================================"

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    if ! command -v python &> /dev/null; then
        echo "错误: 未找到Python，请先安装Python 3.7或更高版本"
        exit 1
    else
        PYTHON_CMD="python"
    fi
else
    PYTHON_CMD="python3"
fi

echo "检查Python环境... ✓"

# 检查依赖包
echo "检查依赖包..."

if ! $PYTHON_CMD -c "import PIL" &> /dev/null; then
    echo "安装Pillow库..."
    $PYTHON_CMD -m pip install "Pillow>=9.0.0"
fi

if ! $PYTHON_CMD -c "import exifread" &> /dev/null; then
    echo "安装exifread库..."
    $PYTHON_CMD -m pip install "exifread>=2.3.2"
fi

echo "依赖包检查完成 ✓"

# 启动应用程序
echo "启动WaterMark Pro..."
cd "$(dirname "$0")"
$PYTHON_CMD main.py

if [ $? -ne 0 ]; then
    echo ""
    echo "程序启动失败，运行测试脚本检查问题..."
    $PYTHON_CMD test_app.py
    read -p "按Enter键退出..."
fi