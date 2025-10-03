#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证器模块 - 提供各种输入验证功能
"""
import re
import os
from pathlib import Path
from typing import List, Tuple, Optional, Union
from PIL import Image


class FileValidator:
    """文件相关验证器"""
    
    # 支持的图片格式
    SUPPORTED_FORMATS = {
        '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'
    }
    
    # 最大文件尺寸 (bytes)
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
    
    @classmethod
    def is_image_file(cls, file_path: Union[str, Path]) -> bool:
        """
        检查文件是否为支持的图片格式
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否为支持的图片格式
        """
        if not file_path:
            return False
        
        path = Path(file_path)
        return path.suffix.lower() in cls.SUPPORTED_FORMATS
    
    @classmethod
    def validate_image_file(cls, file_path: Union[str, Path]) -> Tuple[bool, str]:
        """
        验证图片文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not file_path:
            return False, "文件路径为空"
        
        path = Path(file_path)
        
        # 检查文件是否存在
        if not path.exists():
            return False, "文件不存在"
        
        # 检查是否为文件
        if not path.is_file():
            return False, "路径不是文件"
        
        # 检查文件格式
        if not cls.is_image_file(path):
            return False, f"不支持的文件格式，支持的格式: {', '.join(cls.SUPPORTED_FORMATS)}"
        
        # 检查文件大小
        if path.stat().st_size > cls.MAX_FILE_SIZE:
            return False, f"文件过大，最大支持 {cls.MAX_FILE_SIZE // (1024*1024)}MB"
        
        # 尝试打开图片文件验证完整性
        try:
            with Image.open(path) as img:
                img.verify()
            return True, ""
        except Exception as e:
            return False, f"图片文件损坏或格式不正确: {str(e)}"
    
    @classmethod
    def validate_image_files(cls, file_paths: List[Union[str, Path]]) -> Tuple[List[str], List[str]]:
        """
        批量验证图片文件
        
        Args:
            file_paths: 文件路径列表
            
        Returns:
            Tuple[List[str], List[str]]: (有效文件列表, 错误信息列表)
        """
        valid_files = []
        errors = []
        
        for file_path in file_paths:
            is_valid, error_msg = cls.validate_image_file(file_path)
            if is_valid:
                valid_files.append(str(file_path))
            else:
                errors.append(f"{file_path}: {error_msg}")
        
        return valid_files, errors
    
    @classmethod
    def validate_directory(cls, dir_path: Union[str, Path]) -> Tuple[bool, str]:
        """
        验证目录
        
        Args:
            dir_path: 目录路径
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not dir_path:
            return False, "目录路径为空"
        
        path = Path(dir_path)
        
        # 检查目录是否存在
        if not path.exists():
            return False, "目录不存在"
        
        # 检查是否为目录
        if not path.is_dir():
            return False, "路径不是目录"
        
        # 检查是否有写入权限
        if not os.access(path, os.W_OK):
            return False, "目录没有写入权限"
        
        return True, ""
    
    @classmethod
    def get_images_from_directory(cls, dir_path: Union[str, Path], recursive: bool = False) -> List[str]:
        """
        从目录中获取图片文件列表
        
        Args:
            dir_path: 目录路径
            recursive: 是否递归扫描子目录
            
        Returns:
            List[str]: 图片文件路径列表
        """
        images = []
        path = Path(dir_path)
        
        if not path.exists() or not path.is_dir():
            return images
        
        try:
            if recursive:
                for ext in cls.SUPPORTED_FORMATS:
                    images.extend(path.rglob(f"*{ext}"))
                    images.extend(path.rglob(f"*{ext.upper()}"))
            else:
                for ext in cls.SUPPORTED_FORMATS:
                    images.extend(path.glob(f"*{ext}"))
                    images.extend(path.glob(f"*{ext.upper()}"))
            
            # 验证每个文件并返回有效的
            valid_images = []
            for img_path in images:
                if cls.validate_image_file(img_path)[0]:
                    valid_images.append(str(img_path))
            
            return sorted(valid_images)
        
        except Exception:
            return []


class WatermarkValidator:
    """水印相关验证器"""
    
    # 文字长度限制
    MAX_TEXT_LENGTH = 500
    MIN_TEXT_LENGTH = 1
    
    # 字体大小限制
    MIN_FONT_SIZE = 8
    MAX_FONT_SIZE = 500
    
    # 透明度限制
    MIN_OPACITY = 0
    MAX_OPACITY = 100
    
    # 旋转角度限制
    MIN_ROTATION = -360
    MAX_ROTATION = 360
    
    # 有效位置
    VALID_POSITIONS = {
        'top-left', 'top-center', 'top-right',
        'center-left', 'center', 'center-right',
        'bottom-left', 'bottom-center', 'bottom-right'
    }
    
    # 有效颜色格式
    COLOR_PATTERN = re.compile(r'^#[0-9A-Fa-f]{6}$|^#[0-9A-Fa-f]{3}$|^[a-zA-Z]+$')
    
    @classmethod
    def validate_text(cls, text: str) -> Tuple[bool, str]:
        """
        验证水印文本
        
        Args:
            text: 水印文本
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not text or not text.strip():
            return False, "水印文本不能为空"
        
        if len(text) < cls.MIN_TEXT_LENGTH:
            return False, f"水印文本长度不能少于{cls.MIN_TEXT_LENGTH}个字符"
        
        if len(text) > cls.MAX_TEXT_LENGTH:
            return False, f"水印文本长度不能超过{cls.MAX_TEXT_LENGTH}个字符"
        
        return True, ""
    
    @classmethod
    def validate_font_size(cls, font_size: Union[int, str]) -> Tuple[bool, str]:
        """
        验证字体大小
        
        Args:
            font_size: 字体大小
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            size = int(font_size)
            if size < cls.MIN_FONT_SIZE:
                return False, f"字体大小不能小于{cls.MIN_FONT_SIZE}"
            if size > cls.MAX_FONT_SIZE:
                return False, f"字体大小不能大于{cls.MAX_FONT_SIZE}"
            return True, ""
        except (ValueError, TypeError):
            return False, "字体大小必须是有效的数字"
    
    @classmethod
    def validate_opacity(cls, opacity: Union[int, float, str]) -> Tuple[bool, str]:
        """
        验证透明度
        
        Args:
            opacity: 透明度值
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            op = float(opacity)
            if op < cls.MIN_OPACITY:
                return False, f"透明度不能小于{cls.MIN_OPACITY}"
            if op > cls.MAX_OPACITY:
                return False, f"透明度不能大于{cls.MAX_OPACITY}"
            return True, ""
        except (ValueError, TypeError):
            return False, "透明度必须是有效的数字"
    
    @classmethod
    def validate_rotation(cls, rotation: Union[int, float, str]) -> Tuple[bool, str]:
        """
        验证旋转角度
        
        Args:
            rotation: 旋转角度
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            angle = float(rotation)
            if angle < cls.MIN_ROTATION:
                return False, f"旋转角度不能小于{cls.MIN_ROTATION}度"
            if angle > cls.MAX_ROTATION:
                return False, f"旋转角度不能大于{cls.MAX_ROTATION}度"
            return True, ""
        except (ValueError, TypeError):
            return False, "旋转角度必须是有效的数字"
    
    @classmethod
    def validate_position(cls, position: str) -> Tuple[bool, str]:
        """
        验证位置
        
        Args:
            position: 位置字符串
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not position:
            return False, "位置不能为空"
        
        if position not in cls.VALID_POSITIONS:
            return False, f"无效的位置，支持的位置: {', '.join(cls.VALID_POSITIONS)}"
        
        return True, ""
    
    @classmethod
    def validate_color(cls, color: str) -> Tuple[bool, str]:
        """
        验证颜色
        
        Args:
            color: 颜色字符串
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not color:
            return False, "颜色不能为空"
        
        # 检查是否为有效的颜色格式
        if cls.COLOR_PATTERN.match(color) or color.lower() in ['white', 'black', 'red', 'green', 'blue', 'yellow', 'cyan', 'magenta']:
            return True, ""
        
        return False, "颜色格式无效，支持RGB十六进制(#RRGGBB)或颜色名称"
    
    @classmethod
    def validate_font_file(cls, font_path: Union[str, Path]) -> Tuple[bool, str]:
        """
        验证字体文件
        
        Args:
            font_path: 字体文件路径
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not font_path:
            return True, ""  # 字体文件是可选的
        
        path = Path(font_path)
        
        if not path.exists():
            return False, "字体文件不存在"
        
        if not path.is_file():
            return False, "字体路径不是文件"
        
        # 检查字体文件扩展名
        valid_extensions = {'.ttf', '.otf', '.ttc'}
        if path.suffix.lower() not in valid_extensions:
            return False, f"不支持的字体格式，支持的格式: {', '.join(valid_extensions)}"
        
        return True, ""


class ExportValidator:
    """导出相关验证器"""
    
    # 支持的导出格式
    SUPPORTED_FORMATS = {'JPEG', 'PNG', 'BMP', 'TIFF', 'WEBP'}
    
    # 质量范围
    MIN_QUALITY = 1
    MAX_QUALITY = 100
    
    # 尺寸限制
    MIN_SIZE = 1
    MAX_SIZE = 10000
    
    # 有效的命名规则
    VALID_NAMING_RULES = {'keep', 'suffix', 'prefix', 'template'}
    
    # 有效的调整模式
    VALID_RESIZE_MODES = {'keep', 'width', 'height', 'percent', 'custom'}
    
    @classmethod
    def validate_format(cls, format_name: str) -> Tuple[bool, str]:
        """
        验证导出格式
        
        Args:
            format_name: 格式名称
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not format_name:
            return False, "导出格式不能为空"
        
        if format_name.upper() not in cls.SUPPORTED_FORMATS:
            return False, f"不支持的导出格式，支持的格式: {', '.join(cls.SUPPORTED_FORMATS)}"
        
        return True, ""
    
    @classmethod
    def validate_quality(cls, quality: Union[int, str]) -> Tuple[bool, str]:
        """
        验证质量设置
        
        Args:
            quality: 质量值
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            q = int(quality)
            if q < cls.MIN_QUALITY:
                return False, f"质量不能小于{cls.MIN_QUALITY}"
            if q > cls.MAX_QUALITY:
                return False, f"质量不能大于{cls.MAX_QUALITY}"
            return True, ""
        except (ValueError, TypeError):
            return False, "质量必须是有效的数字"
    
    @classmethod
    def validate_naming_rule(cls, naming_rule: str) -> Tuple[bool, str]:
        """
        验证命名规则
        
        Args:
            naming_rule: 命名规则
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not naming_rule:
            return False, "命名规则不能为空"
        
        if naming_rule not in cls.VALID_NAMING_RULES:
            return False, f"无效的命名规则，支持的规则: {', '.join(cls.VALID_NAMING_RULES)}"
        
        return True, ""
    
    @classmethod
    def validate_resize_mode(cls, resize_mode: str) -> Tuple[bool, str]:
        """
        验证调整模式
        
        Args:
            resize_mode: 调整模式
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not resize_mode:
            return False, "调整模式不能为空"
        
        if resize_mode not in cls.VALID_RESIZE_MODES:
            return False, f"无效的调整模式，支持的模式: {', '.join(cls.VALID_RESIZE_MODES)}"
        
        return True, ""
    
    @classmethod
    def validate_size(cls, size: Union[int, str], name: str = "尺寸") -> Tuple[bool, str]:
        """
        验证尺寸
        
        Args:
            size: 尺寸值
            name: 尺寸名称
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        try:
            s = int(size)
            if s < cls.MIN_SIZE:
                return False, f"{name}不能小于{cls.MIN_SIZE}"
            if s > cls.MAX_SIZE:
                return False, f"{name}不能大于{cls.MAX_SIZE}"
            return True, ""
        except (ValueError, TypeError):
            return False, f"{name}必须是有效的数字"
    
    @classmethod
    def validate_custom_name(cls, custom_name: str) -> Tuple[bool, str]:
        """
        验证自定义文件名
        
        Args:
            custom_name: 自定义文件名
            
        Returns:
            Tuple[bool, str]: (是否有效, 错误信息)
        """
        if not custom_name:
            return False, "自定义文件名不能为空"
        
        # 检查文件名是否包含非法字符
        invalid_chars = set('<>:"/\\|?*')
        if any(char in custom_name for char in invalid_chars):
            return False, f"文件名包含非法字符: {', '.join(invalid_chars)}"
        
        return True, ""


def validate_all_inputs(watermark_config, export_settings, file_paths) -> Tuple[bool, List[str]]:
    """
    验证所有输入参数
    
    Args:
        watermark_config: 水印配置
        export_settings: 导出设置
        file_paths: 文件路径列表
        
    Returns:
        Tuple[bool, List[str]]: (是否全部有效, 错误信息列表)
    """
    errors = []
    
    # 验证文件
    if not file_paths:
        errors.append("请选择要处理的图片文件")
    else:
        valid_files, file_errors = FileValidator.validate_image_files(file_paths)
        if file_errors:
            errors.extend(file_errors)
    
    # 验证水印配置
    if watermark_config:
        # 验证水印文字
        is_valid, error = WatermarkValidator.validate_text(watermark_config.text)
        if not is_valid:
            errors.append(f"水印文本错误: {error}")
        
        # 验证字体大小
        is_valid, error = WatermarkValidator.validate_font_size(watermark_config.font_size)
        if not is_valid:
            errors.append(f"字体大小错误: {error}")
        
        # 验证透明度
        is_valid, error = WatermarkValidator.validate_opacity(watermark_config.opacity)
        if not is_valid:
            errors.append(f"透明度错误: {error}")
        
        # 验证位置
        is_valid, error = WatermarkValidator.validate_position(watermark_config.position)
        if not is_valid:
            errors.append(f"位置错误: {error}")
        
        # 验证颜色
        is_valid, error = WatermarkValidator.validate_color(watermark_config.font_color)
        if not is_valid:
            errors.append(f"颜色错误: {error}")
        
        # 验证字体文件
        if hasattr(watermark_config, 'font_file') and watermark_config.font_file:
            is_valid, error = WatermarkValidator.validate_font_file(watermark_config.font_file)
            if not is_valid:
                errors.append(f"字体文件错误: {error}")
    
    # 验证导出设置
    if export_settings:
        # 验证输出目录
        is_valid, error = FileValidator.validate_directory(export_settings.output_dir)
        if not is_valid:
            errors.append(f"输出目录错误: {error}")
        
        # 验证格式
        is_valid, error = ExportValidator.validate_format(export_settings.format)
        if not is_valid:
            errors.append(f"导出格式错误: {error}")
        
        # 验证质量
        is_valid, error = ExportValidator.validate_quality(export_settings.quality)
        if not is_valid:
            errors.append(f"质量设置错误: {error}")
        
        # 验证命名规则
        is_valid, error = ExportValidator.validate_naming_rule(export_settings.naming_rule)
        if not is_valid:
            errors.append(f"命名规则错误: {error}")
        
        # 如果启用了调整大小，验证相关参数
        if hasattr(export_settings, 'resize_enabled') and export_settings.resize_enabled:
            is_valid, error = ExportValidator.validate_resize_mode(export_settings.resize_mode)
            if not is_valid:
                errors.append(f"调整模式错误: {error}")
    
    return len(errors) == 0, errors