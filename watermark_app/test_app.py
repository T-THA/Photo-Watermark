#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WaterMark Pro 功能测试脚本
测试核心组件的基本功能
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.watermark_engine import WatermarkEngine, WatermarkConfig
from core.file_handler import FileHandler
from PIL import Image
import tempfile

def test_watermark_engine():
    """测试水印引擎功能"""
    print("🧪 测试水印引擎...")
    
    try:
        # 创建测试图片
        test_image = Image.new('RGB', (800, 600), color='white')
        
        # 创建水印配置
        config = WatermarkConfig(
            text="测试水印 Test Watermark",
            font_size=40,
            font_color="red",
            position="bottom-right",
            opacity=80
        )
        
        # 创建水印引擎
        engine = WatermarkEngine()
        
        # 添加水印
        result = engine.create_watermark(test_image, config)
        
        if result:
            print("✅ 水印引擎测试成功")
            return True
        else:
            print("❌ 水印引擎测试失败")
            return False
            
    except Exception as e:
        print(f"❌ 水印引擎测试异常: {e}")
        return False

def test_file_handler():
    """测试文件处理器功能"""
    print("🧪 测试文件处理器...")
    
    try:
        # 创建文件处理器
        handler = FileHandler()
        
        # 测试支持的格式检查
        test_files = [
            "test.jpg",
            "test.png", 
            "test.gif",
            "test.txt"  # 不支持的格式
        ]
        
        supported_count = 0
        for file in test_files:
            if handler.is_supported_format(file):
                supported_count += 1
        
        if supported_count == 3:  # 应该支持jpg, png, gif
            print("✅ 文件格式检查测试成功")
            return True
        else:
            print(f"❌ 文件格式检查测试失败，支持{supported_count}个格式，预期3个")
            return False
            
    except Exception as e:
        print(f"❌ 文件处理器测试异常: {e}")
        return False

def test_config_validation():
    """测试配置验证功能"""
    print("🧪 测试配置验证...")
    
    try:
        from utils.validators import WatermarkValidator
        
        # 测试文本验证
        text_valid, _ = WatermarkValidator.validate_text("测试文本")
        text_invalid, _ = WatermarkValidator.validate_text("")
        
        # 测试字体大小验证
        size_valid, _ = WatermarkValidator.validate_font_size(30)
        size_invalid, _ = WatermarkValidator.validate_font_size(1000)
        
        # 测试透明度验证
        opacity_valid, _ = WatermarkValidator.validate_opacity(80)
        opacity_invalid, _ = WatermarkValidator.validate_opacity(150)
        
        # 测试位置验证
        pos_valid, _ = WatermarkValidator.validate_position("bottom-right")
        pos_invalid, _ = WatermarkValidator.validate_position("invalid-position")
        
        if (text_valid and not text_invalid and 
            size_valid and not size_invalid and
            opacity_valid and not opacity_invalid and
            pos_valid and not pos_invalid):
            print("✅ 配置验证测试成功")
            return True
        else:
            print("❌ 配置验证测试失败")
            return False
            
    except Exception as e:
        print(f"❌ 配置验证测试异常: {e}")
        return False

def test_basic_import():
    """测试基本模块导入"""
    print("🧪 测试模块导入...")
    
    try:
        # 测试核心模块导入
        from core.watermark_engine import WatermarkEngine, WatermarkConfig
        from core.file_handler import FileHandler, ImageInfo, ExportSettings
        from gui.main_window import MainWindow
        from gui.components.watermark_panel import WatermarkPanel
        from gui.components.preview_panel import PreviewPanel
        from gui.components.image_list import ImageListWidget
        from gui.components.export_panel import ExportPanel
        from config.settings import AppSettings
        from utils.validators import FileValidator, WatermarkValidator
        
        print("✅ 模块导入测试成功")
        return True
        
    except ImportError as e:
        print(f"❌ 模块导入测试失败: {e}")
        return False
    except Exception as e:
        print(f"❌ 模块导入测试异常: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始WaterMark Pro功能测试...\n")
    
    test_results = []
    
    # 运行各项测试
    test_results.append(("模块导入", test_basic_import()))
    test_results.append(("文件处理器", test_file_handler()))
    test_results.append(("配置验证", test_config_validation()))
    test_results.append(("水印引擎", test_watermark_engine()))
    
    # 输出测试结果
    print("\n📊 测试结果汇总:")
    print("-" * 40)
    
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name:<12} {status}")
        if result:
            passed += 1
    
    print("-" * 40)
    print(f"总计: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！项目核心功能正常。")
        return True
    else:
        print("⚠️  部分测试失败，请检查相关模块。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)