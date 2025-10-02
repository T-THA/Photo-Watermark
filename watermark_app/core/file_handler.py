#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件处理模块 - 处理图片文件的导入、导出和格式转换
"""

import os
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any, Callable
from PIL import Image
from dataclasses import dataclass
from datetime import datetime

# 添加父目录到Python路径以导入原项目的工具模块
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from utils.exif_reader import is_image_file
except ImportError:
    # 如果无法导入，提供一个简单的替代实现
    def is_image_file(file_path: str) -> bool:
        """简单的图片文件检查实现"""
        if not os.path.isfile(file_path):
            return False
        
        supported_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        file_ext = Path(file_path).suffix.lower()
        return file_ext in supported_extensions


@dataclass
class ImageInfo:
    """图片信息数据类"""
    path: str
    filename: str
    size: int  # 文件大小（字节）
    dimensions: tuple  # (width, height)
    format: str
    mode: str
    has_exif: bool = False


@dataclass
class ExportSettings:
    """导出设置数据类"""
    output_dir: str
    format: str = "JPEG"  # JPEG, PNG
    quality: int = 95  # JPEG质量 (1-100)
    naming_rule: str = "suffix"  # "keep", "prefix", "suffix", "template"
    prefix: str = "wm_"
    suffix: str = "_watermarked"
    template: str = "{filename}_{date}_{time}"
    resize_enabled: bool = False
    resize_mode: str = "keep"  # "keep", "width", "height", "percent", "custom"
    target_width: int = 1920
    target_height: int = 1080
    resize_percent: float = 100.0
    keep_aspect_ratio: bool = True


class FileHandler:
    """文件处理器"""
    
    def __init__(self):
        self.supported_formats = {
            '.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'
        }
        self.image_list: List[ImageInfo] = []
        self.progress_callback: Optional[Callable] = None
    
    def set_progress_callback(self, callback: Callable[[int, int, str], None]):
        """设置进度回调函数"""
        self.progress_callback = callback
    
    def scan_directory(self, directory: str, recursive: bool = False) -> List[str]:
        """
        扫描目录中的图片文件
        
        Args:
            directory: 目录路径
            recursive: 是否递归扫描子目录
            
        Returns:
            图片文件路径列表
        """
        image_files = []
        
        if recursive:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    file_path = os.path.join(root, file)
                    if is_image_file(file_path):
                        image_files.append(file_path)
        else:
            for file in os.listdir(directory):
                file_path = os.path.join(directory, file)
                if os.path.isfile(file_path) and is_image_file(file_path):
                    image_files.append(file_path)
        
        return sorted(image_files)
    
    def add_images(self, file_paths: List[str]) -> List[ImageInfo]:
        """
        添加图片到处理列表
        
        Args:
            file_paths: 图片文件路径列表
            
        Returns:
            成功添加的图片信息列表
        """
        added_images = []
        
        for file_path in file_paths:
            try:
                if not is_image_file(file_path):
                    continue
                
                # 检查文件是否已存在
                if any(img.path == file_path for img in self.image_list):
                    continue
                
                # 获取图片信息
                image_info = self._get_image_info(file_path)
                if image_info:
                    self.image_list.append(image_info)
                    added_images.append(image_info)
                    
            except Exception as e:
                print(f"添加图片 {file_path} 失败: {e}")
        
        return added_images
    
    def remove_images(self, indices: List[int]):
        """移除指定索引的图片"""
        # 按倒序删除，避免索引变化问题
        for index in sorted(indices, reverse=True):
            if 0 <= index < len(self.image_list):
                del self.image_list[index]
    
    def clear_images(self):
        """清空图片列表"""
        self.image_list.clear()
    
    def get_image_list(self) -> List[ImageInfo]:
        """获取当前图片列表"""
        return self.image_list.copy()
    
    def export_images(self, processed_images: List[Image.Image], 
                     settings: ExportSettings) -> Dict[str, Any]:
        """
        导出处理后的图片
        
        Args:
            processed_images: 处理后的图片列表
            settings: 导出设置
            
        Returns:
            导出结果统计
        """
        if len(processed_images) != len(self.image_list):
            raise ValueError("处理后的图片数量与原图片列表不匹配")
        
        # 确保输出目录存在
        os.makedirs(settings.output_dir, exist_ok=True)
        
        results = {
            'success_count': 0,
            'failed_count': 0,
            'failed_files': [],
            'output_files': []
        }
        
        total_count = len(processed_images)
        
        for i, (processed_img, original_info) in enumerate(zip(processed_images, self.image_list)):
            try:
                # 通知进度
                if self.progress_callback:
                    self.progress_callback(i + 1, total_count, f"导出 {original_info.filename}")
                
                # 生成输出文件名
                output_filename = self._generate_filename(original_info, settings)
                output_path = os.path.join(settings.output_dir, output_filename)
                
                # 处理图片尺寸调整
                final_image = self._resize_image(processed_img, settings) if settings.resize_enabled else processed_img
                
                # 保存图片
                save_kwargs = {}
                if settings.format.upper() == 'JPEG':
                    save_kwargs['quality'] = settings.quality
                    save_kwargs['optimize'] = True
                elif settings.format.upper() == 'PNG':
                    save_kwargs['optimize'] = True
                
                final_image.save(output_path, format=settings.format, **save_kwargs)
                
                results['success_count'] += 1
                results['output_files'].append(output_path)
                
            except Exception as e:
                print(f"导出 {original_info.filename} 失败: {e}")
                results['failed_count'] += 1
                results['failed_files'].append(original_info.filename)
        
        return results
    
    def _get_image_info(self, file_path: str) -> Optional[ImageInfo]:
        """获取图片详细信息"""
        try:
            with Image.open(file_path) as img:
                file_stat = os.stat(file_path)
                
                return ImageInfo(
                    path=file_path,
                    filename=os.path.basename(file_path),
                    size=file_stat.st_size,
                    dimensions=img.size,
                    format=img.format or "Unknown",
                    mode=img.mode,
                    has_exif=hasattr(img, '_getexif') and img._getexif() is not None
                )
        except Exception as e:
            print(f"获取图片信息失败 {file_path}: {e}")
            return None
    
    def _generate_filename(self, image_info: ImageInfo, settings: ExportSettings) -> str:
        """生成输出文件名"""
        name, ext = os.path.splitext(image_info.filename)
        
        # 确定输出格式的扩展名
        if settings.format.upper() == 'JPEG':
            output_ext = '.jpg'
        elif settings.format.upper() == 'PNG':
            output_ext = '.png'
        else:
            output_ext = ext
        
        if settings.naming_rule == "keep":
            output_name = name
        elif settings.naming_rule == "prefix":
            output_name = f"{settings.prefix}{name}"
        elif settings.naming_rule == "suffix":
            output_name = f"{name}{settings.suffix}"
        elif settings.naming_rule == "template":
            # 模板变量替换
            now = datetime.now()
            variables = {
                'filename': name,
                'date': now.strftime('%Y%m%d'),
                'time': now.strftime('%H%M%S'),
                'datetime': now.strftime('%Y%m%d_%H%M%S')
            }
            output_name = settings.template.format(**variables)
        else:
            output_name = f"{name}{settings.suffix}"
        
        # 检查文件名冲突
        base_name = output_name
        counter = 1
        while os.path.exists(os.path.join(settings.output_dir, f"{output_name}{output_ext}")):
            output_name = f"{base_name}_{counter}"
            counter += 1
        
        return f"{output_name}{output_ext}"
    
    def _resize_image(self, image: Image.Image, settings: ExportSettings) -> Image.Image:
        """调整图片尺寸"""
        if not settings.resize_enabled:
            return image
        
        current_width, current_height = image.size
        
        if settings.resize_mode == "keep":
            return image
        elif settings.resize_mode == "width":
            if settings.keep_aspect_ratio:
                ratio = settings.target_width / current_width
                new_height = int(current_height * ratio)
                new_size = (settings.target_width, new_height)
            else:
                new_size = (settings.target_width, current_height)
        elif settings.resize_mode == "height":
            if settings.keep_aspect_ratio:
                ratio = settings.target_height / current_height
                new_width = int(current_width * ratio)
                new_size = (new_width, settings.target_height)
            else:
                new_size = (current_width, settings.target_height)
        elif settings.resize_mode == "percent":
            scale = settings.resize_percent / 100.0
            new_width = int(current_width * scale)
            new_height = int(current_height * scale)
            new_size = (new_width, new_height)
        elif settings.resize_mode == "custom":
            if settings.keep_aspect_ratio:
                # 计算适合的尺寸
                width_ratio = settings.target_width / current_width
                height_ratio = settings.target_height / current_height
                ratio = min(width_ratio, height_ratio)
                new_width = int(current_width * ratio)
                new_height = int(current_height * ratio)
                new_size = (new_width, new_height)
            else:
                new_size = (settings.target_width, settings.target_height)
        else:
            return image
        
        # 使用高质量重采样
        return image.resize(new_size, Image.Resampling.LANCZOS)
    
    def validate_output_directory(self, output_dir: str, input_paths: List[str]) -> Dict[str, Any]:
        """
        验证输出目录
        
        Returns:
            验证结果字典
        """
        result = {
            'valid': True,
            'warnings': [],
            'errors': []
        }
        
        # 检查目录是否存在
        if not os.path.exists(output_dir):
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception as e:
                result['valid'] = False
                result['errors'].append(f"无法创建输出目录: {e}")
                return result
        
        # 检查写入权限
        if not os.access(output_dir, os.W_OK):
            result['valid'] = False
            result['errors'].append("输出目录没有写入权限")
            return result
        
        # 检查是否与输入文件在同一目录（警告）
        output_dir_abs = os.path.abspath(output_dir)
        for input_path in input_paths:
            input_dir_abs = os.path.abspath(os.path.dirname(input_path))
            if output_dir_abs == input_dir_abs:
                result['warnings'].append("输出目录与原图片目录相同，可能覆盖原文件")
                break
        
        return result