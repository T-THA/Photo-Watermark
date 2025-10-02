#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证器模块 - 输入验证和数据校验
"""

import os
import re
from typing import List, Optional, Tuple, Dict, Any
from pathlib import Path


class FileValidator:
    """文件验证器"""
    
    @staticmethod
    def validate_image_file(file_path: str) -> Dict[str, Any]:
        """验证图片文件"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # 检查文件是否存在
        if not os.path.exists(file_path):
            result['valid'] = False
            result['errors'].append("文件不存在")
            return result
        
        # 检查是否是文件
        if not os.path.isfile(file_path):
            result['valid'] = False
            result['errors'].append("路径不是文件")
            return result
        
        # 检查文件扩展名
        supported_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        file_ext = Path(file_path).suffix.lower()
        if file_ext not in supported_extensions:
            result['valid'] = False
            result['errors'].append(f"不支持的文件格式: {file_ext}")
            return result
        
        # 检查文件大小
        try:
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                result['valid'] = False
                result['errors'].append("文件为空")
            elif file_size > 100 * 1024 * 1024:  # 100MB
                result['warnings'].append("文件较大，处理可能较慢")
        except Exception as e:
            result['warnings'].append(f"无法获取文件大小: {e}")
        
        return result
    
    @staticmethod
    def validate_directory(dir_path: str, check_writable: bool = False) -> Dict[str, Any]:
        """验证目录"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # 检查目录是否存在
        if not os.path.exists(dir_path):
            result['valid'] = False
            result['errors'].append("目录不存在")
            return result
        
        # 检查是否是目录
        if not os.path.isdir(dir_path):
            result['valid'] = False
            result['errors'].append("路径不是目录")
            return result
        
        # 检查读取权限
        if not os.access(dir_path, os.R_OK):
            result['valid'] = False
            result['errors'].append("目录没有读取权限")
            return result
        
        # 检查写入权限
        if check_writable and not os.access(dir_path, os.W_OK):
            result['valid'] = False
            result['errors'].append("目录没有写入权限")
            return result
        
        return result


class WatermarkValidator:
    """水印配置验证器"""
    
    @staticmethod
    def validate_text(text: str) -> Dict[str, Any]:
        """验证水印文本"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not text or not text.strip():
            result['valid'] = False
            result['errors'].append("水印文本不能为空")
            return result
        
        if len(text) > 500:
            result['valid'] = False
            result['errors'].append("水印文本长度不能超过500个字符")
        
        # 检查特殊字符
        if any(ord(char) > 127 for char in text):
            result['warnings'].append("包含非ASCII字符，某些字体可能无法正确显示")
        
        return result
    
    @staticmethod
    def validate_font_size(size: int) -> Dict[str, Any]:
        """验证字体大小"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not isinstance(size, int):
            result['valid'] = False
            result['errors'].append("字体大小必须是整数")
            return result
        
        if size < 8:
            result['valid'] = False
            result['errors'].append("字体大小不能小于8")
        elif size > 200:
            result['valid'] = False
            result['errors'].append("字体大小不能大于200")
        elif size < 12:
            result['warnings'].append("字体较小，可能不易阅读")
        elif size > 100:
            result['warnings'].append("字体较大，可能影响图片效果")
        
        return result
    
    @staticmethod
    def validate_color(color: str) -> Dict[str, Any]:
        """验证颜色值"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not color or not color.strip():
            result['valid'] = False
            result['errors'].append("颜色不能为空")
            return result
        
        color = color.strip().lower()
        
        # 预定义颜色
        valid_colors = {
            'white', 'black', 'red', 'green', 'blue', 
            'yellow', 'cyan', 'magenta', 'gray', 'grey'
        }
        
        # 检查是否是预定义颜色
        if color in valid_colors:
            return result
        
        # 检查十六进制颜色
        if color.startswith('#'):
            hex_color = color[1:]
            if len(hex_color) == 6 and all(c in '0123456789abcdef' for c in hex_color):
                return result
            else:
                result['valid'] = False
                result['errors'].append("无效的十六进制颜色格式，应为 #RRGGBB")
        else:
            result['valid'] = False
            result['errors'].append(f"无效的颜色值: {color}")
        
        return result
    
    @staticmethod
    def validate_position(position: str) -> Dict[str, Any]:
        """验证位置"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        valid_positions = {
            'top-left', 'top-center', 'top-right',
            'center-left', 'center', 'center-right',
            'bottom-left', 'bottom-center', 'bottom-right'
        }
        
        if position not in valid_positions:
            result['valid'] = False
            result['errors'].append(f"无效的位置: {position}")
        
        return result
    
    @staticmethod
    def validate_opacity(opacity: int) -> Dict[str, Any]:
        """验证透明度"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not isinstance(opacity, int):
            result['valid'] = False
            result['errors'].append("透明度必须是整数")
            return result
        
        if opacity < 0 or opacity > 100:
            result['valid'] = False
            result['errors'].append("透明度必须在0-100之间")
        elif opacity < 20:
            result['warnings'].append("透明度较低，水印可能不够明显")
        
        return result


class ExportValidator:
    """导出设置验证器"""
    
    @staticmethod
    def validate_output_directory(output_dir: str, input_paths: List[str]) -> Dict[str, Any]:
        """验证输出目录"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not output_dir or not output_dir.strip():
            result['valid'] = False
            result['errors'].append("输出目录不能为空")
            return result
        
        # 检查路径合法性
        try:
            Path(output_dir).resolve()
        except Exception:
            result['valid'] = False
            result['errors'].append("输出目录路径无效")
            return result
        
        # 如果目录不存在，检查父目录是否可写
        if not os.path.exists(output_dir):
            parent_dir = os.path.dirname(output_dir)
            if parent_dir and not os.access(parent_dir, os.W_OK):
                result['valid'] = False
                result['errors'].append("无法在指定位置创建输出目录")
                return result
        else:
            # 目录存在，检查写入权限
            if not os.access(output_dir, os.W_OK):
                result['valid'] = False
                result['errors'].append("输出目录没有写入权限")
                return result
        
        # 检查是否与输入文件在同一目录
        output_abs = os.path.abspath(output_dir)
        for input_path in input_paths:
            input_abs = os.path.abspath(os.path.dirname(input_path))
            if output_abs == input_abs:
                result['warnings'].append("输出目录与原图片目录相同，可能覆盖原文件")
                break
        
        return result
    
    @staticmethod
    def validate_quality(quality: int) -> Dict[str, Any]:
        """验证JPEG质量"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not isinstance(quality, int):
            result['valid'] = False
            result['errors'].append("质量值必须是整数")
            return result
        
        if quality < 1 or quality > 100:
            result['valid'] = False
            result['errors'].append("质量值必须在1-100之间")
        elif quality < 60:
            result['warnings'].append("质量较低，可能影响图片效果")
        
        return result
    
    @staticmethod
    def validate_filename_template(template: str) -> Dict[str, Any]:
        """验证文件名模板"""
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        if not template or not template.strip():
            result['valid'] = False
            result['errors'].append("文件名模板不能为空")
            return result
        
        # 检查无效字符
        invalid_chars = r'[<>:"/\\|?*]'
        if re.search(invalid_chars, template):
            result['valid'] = False
            result['errors'].append("文件名模板包含无效字符")
        
        # 检查变量
        valid_variables = {'filename', 'date', 'time', 'datetime'}
        import string
        try:
            # 尝试解析模板中的变量
            formatter = string.Formatter()
            variables_used = [field_name for _, field_name, _, _ in formatter.parse(template) if field_name]
            
            for var in variables_used:
                if var not in valid_variables:
                    result['warnings'].append(f"未知的模板变量: {var}")
        except Exception:
            result['warnings'].append("模板格式可能有问题")
        
        return result