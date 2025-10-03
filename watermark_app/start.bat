@echo off
:: WaterMark Pro 启动脚本 (Windows)
:: 自动检查Python环境和依赖包

echo WaterMark Pro - 图片水印添加工具
echo ================================

:: 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7或更高版本
    pause
    exit /b 1
)

echo 检查Python环境... ✓

:: 检查依赖包
echo 检查依赖包...
python -c "import PIL" >nul 2>&1
if errorlevel 1 (
    echo 安装Pillow库...
    pip install Pillow>=9.0.0
)

python -c "import exifread" >nul 2>&1
if errorlevel 1 (
    echo 安装exifread库...
    pip install exifread>=2.3.2
)

echo 依赖包检查完成 ✓

:: 启动应用程序
echo 启动WaterMark Pro...
cd /d "%~dp0"
python main.py

if errorlevel 1 (
    echo.
    echo 程序启动失败，按任意键查看详细错误信息...
    pause
    python test_app.py
    pause
)