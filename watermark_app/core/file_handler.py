#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件处理模块 - 负责图片文件的管理、缩略图生成和导出
"""

import os
import io
import hashlib
from pathlib import Path
from PIL import Image, ImageTk
from typing import List, Optional, Callable, Dict, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import json


@dataclass
class ImageInfo:
    """图片信息数据类"""
    path: str
    filename: str
    size: Tuple[int, int]
    file_size: int
    format: str
    thumbnail: Optional[ImageTk.PhotoImage] = None
    thumbnail_data: Optional[bytes] = None
    selected: bool = False


@dataclass
class ExportSettings:
    """导出设置数据类"""
    output_dir: str
    format: str = "JPEG"
    quality: int = 95
    naming_rule: str = "keep"  # keep, prefix, suffix, template
    prefix: str = ""
    suffix: str = "_watermark"
    template: str = "{filename}_{datetime}"
    resize_enabled: bool = False
    resize_mode: str = "keep"  # keep, width, height, percent, custom
    target_width: int = 1920
    target_height: int = 1080
    resize_percent: float = 100.0
    keep_aspect_ratio: bool = True


def is_image_file(file_path: str) -> bool:
    """检查文件是否为支持的图片格式"""
    try:
        with Image.open(file_path) as img:
            return True
    except:
        return False


class FileHandler:
    """文件处理器"""
    
    def __init__(self):
        self.image_list: List[ImageInfo] = []
        self.supported_formats = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif', '.webp'}
        self.thumbnail_size = (120, 120)
        self.progress_callback: Optional[Callable] = None
    
    def set_progress_callback(self, callback: Callable[[int, int, str], None]):
        """设置进度回调函数"""
        self.progress_callback = callback
    
    def add_images(self, file_paths: List[str]) -> List[ImageInfo]:
        """添加图片到列表"""
        added_images = []
        
        for file_path in file_paths:
            if self._is_already_added(file_path):
                continue
            
            try:
                image_info = self._create_image_info(file_path)
                if image_info:
                    self.image_list.append(image_info)
                    added_images.append(image_info)
            except Exception as e:
                print(f"添加图片失败 {file_path}: {e}")
        
        return added_images
    
    def remove_image(self, index: int) -> bool:
        """移除指定索引的图片"""
        if 0 <= index < len(self.image_list):
            del self.image_list[index]
            return True
        return False
    
    def clear_images(self):
        """清空图片列表"""
        self.image_list.clear()
    
    def get_image_list(self) -> List[ImageInfo]:
        """获取图片列表"""
        return self.image_list.copy()
    
    def get_image_info(self, index: int) -> Optional[ImageInfo]:
        """获取指定索引的图片信息"""
        if 0 <= index < len(self.image_list):
            return self.image_list[index]
        return None
    
    def scan_directory(self, directory: str, recursive: bool = True) -> List[str]:
        """扫描目录中的图片文件"""
        image_files = []
        directory_path = Path(directory)
        
        if not directory_path.exists() or not directory_path.is_dir():
            return image_files
        
        try:
            if recursive:
                # 递归扫描
                for file_path in directory_path.rglob('*'):
                    if file_path.is_file() and self._is_supported_format(file_path):
                        image_files.append(str(file_path))
            else:
                # 只扫描当前目录
                for file_path in directory_path.iterdir():
                    if file_path.is_file() and self._is_supported_format(file_path):
                        image_files.append(str(file_path))
        except Exception as e:
            print(f"扫描目录失败 {directory}: {e}")
        
        return sorted(image_files)
    
    def generate_thumbnail(self, image_path: str, size: Tuple[int, int] = None) -> Optional[ImageTk.PhotoImage]:
        """生成缩略图"""
        if size is None:
            size = self.thumbnail_size
        
        try:
            with Image.open(image_path) as img:
                # 创建缩略图
                img.thumbnail(size, Image.Resampling.LANCZOS)
                
                # 转换为PhotoImage
                return ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"生成缩略图失败 {image_path}: {e}")
            return None
    
    def generate_thumbnail_data(self, image_path: str, size: Tuple[int, int] = None) -> Optional[bytes]:
        """生成缩略图数据（用于存储）"""
        if size is None:
            size = self.thumbnail_size

        try:
            with Image.open(image_path) as img:
                # 创建缩略图
                img.thumbnail(size, Image.Resampling.LANCZOS)
                # 转换为RGB（JPEG不支持透明通道）
                if img.mode in ("RGBA", "LA"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1])
                    img = background
                else:
                    img = img.convert("RGB")
                # 转换为字节数据
                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=85)
                return buffer.getvalue()
        except Exception as e:
            print(f"生成缩略图数据失败 {image_path}: {e}")
            return None
    
    def export_images(self, processed_images: List[Image.Image], 
                     export_settings: ExportSettings) -> Dict[str, Any]:
        """导出处理后的图片"""
        results = {
            'success_count': 0,
            'failed_count': 0,
            'failed_files': [],
            'exported_files': []
        }
        
        # 确保输出目录存在
        output_dir = Path(export_settings.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        total_count = len(processed_images)
        
        for i, (image, image_info) in enumerate(zip(processed_images, self.image_list)):
            try:
                # 调用进度回调
                if self.progress_callback:
                    self.progress_callback(i + 1, total_count, image_info.filename)
                
                # 生成输出文件名
                output_filename = self._generate_output_filename(image_info, export_settings)
                output_path = output_dir / output_filename
                
                # 处理图片尺寸调整
                final_image = self._resize_image(image, export_settings)
                
                # 保存图片
                save_kwargs = {}
                if export_settings.format.upper() == 'JPEG':
                    save_kwargs['quality'] = export_settings.quality
                    save_kwargs['optimize'] = True
                elif export_settings.format.upper() == 'PNG':
                    save_kwargs['optimize'] = True
                
                final_image.save(str(output_path), format=export_settings.format, **save_kwargs)
                
                results['success_count'] += 1
                results['exported_files'].append(str(output_path))
                
            except Exception as e:
                print(f"导出图片失败 {image_info.filename}: {e}")
                results['failed_count'] += 1
                results['failed_files'].append(image_info.filename)
        
        return results
    
    def get_selection_info(self) -> Dict[str, Any]:
        """获取选择状态信息"""
        total_count = len(self.image_list)
        selected_count = sum(1 for img in self.image_list if img.selected)
        
        return {
            'total_count': total_count,
            'selected_count': selected_count,
            'has_selection': selected_count > 0
        }
    
    def select_all(self):
        """全选图片"""
        for image_info in self.image_list:
            image_info.selected = True
    
    def select_none(self):
        """取消所有选择"""
        for image_info in self.image_list:
            image_info.selected = False
    
    def invert_selection(self):
        """反选"""
        for image_info in self.image_list:
            image_info.selected = not image_info.selected
    
    def set_selection(self, index: int, selected: bool):
        """设置指定图片的选择状态"""
        if 0 <= index < len(self.image_list):
            self.image_list[index].selected = selected
    
    def _create_image_info(self, file_path: str) -> Optional[ImageInfo]:
        """创建图片信息对象"""
        try:
            path_obj = Path(file_path)
            if not path_obj.exists():
                return None
            
            # 获取文件基本信息
            file_size = path_obj.stat().st_size
            filename = path_obj.name
            
            # 获取图片信息
            with Image.open(file_path) as img:
                size = img.size
                format_name = img.format or "Unknown"
            
            # 生成缩略图
            thumbnail = self.generate_thumbnail(file_path)
            thumbnail_data = self.generate_thumbnail_data(file_path)
            
            return ImageInfo(
                path=str(file_path),
                filename=filename,
                size=size,
                file_size=file_size,
                format=format_name,
                thumbnail=thumbnail,
                thumbnail_data=thumbnail_data
            )
            
        except Exception as e:
            print(f"创建图片信息失败 {file_path}: {e}")
            return None
    
    def _is_already_added(self, file_path: str) -> bool:
        """检查文件是否已经添加"""
        abs_path = os.path.abspath(file_path)
        return any(os.path.abspath(img.path) == abs_path for img in self.image_list)
    
    def _is_supported_format(self, file_path: Path) -> bool:
        """检查是否为支持的格式"""
        return file_path.suffix.lower() in self.supported_formats
    
    def _generate_output_filename(self, image_info: ImageInfo, settings: ExportSettings) -> str:
        """生成输出文件名"""
        base_name = Path(image_info.filename).stem
        extension = f".{settings.format.lower()}"
        
        if settings.format.upper() == "JPEG":
            extension = ".jpg"
        
        if settings.naming_rule == "keep":
            return f"{base_name}{extension}"
        elif settings.naming_rule == "prefix":
            return f"{settings.prefix}{base_name}{extension}"
        elif settings.naming_rule == "suffix":
            return f"{base_name}{settings.suffix}{extension}"
        elif settings.naming_rule == "template":
            # 处理模板变量
            template = settings.template
            now = datetime.now()
            
            replacements = {
                '{filename}': base_name,
                '{date}': now.strftime('%Y%m%d'),
                '{time}': now.strftime('%H%M%S'),
                '{datetime}': now.strftime('%Y%m%d_%H%M%S')
            }
            
            for placeholder, value in replacements.items():
                template = template.replace(placeholder, value)
            
            return f"{template}{extension}"
        
        return f"{base_name}{extension}"
    
    def _resize_image(self, image: Image.Image, settings: ExportSettings) -> Image.Image:
        """调整图片尺寸"""
        if not settings.resize_enabled or settings.resize_mode == "keep":
            return image
        
        original_size = image.size
        
        if settings.resize_mode == "width":
            # 按宽度调整
            if settings.keep_aspect_ratio:
                ratio = settings.target_width / original_size[0]
                new_height = int(original_size[1] * ratio)
                new_size = (settings.target_width, new_height)
            else:
                new_size = (settings.target_width, original_size[1])
        
        elif settings.resize_mode == "height":
            # 按高度调整
            if settings.keep_aspect_ratio:
                ratio = settings.target_height / original_size[1]
                new_width = int(original_size[0] * ratio)
                new_size = (new_width, settings.target_height)
            else:
                new_size = (original_size[0], settings.target_height)
        
        elif settings.resize_mode == "percent":
            # 按百分比调整
            scale = settings.resize_percent / 100.0
            new_width = int(original_size[0] * scale)
            new_height = int(original_size[1] * scale)
            new_size = (new_width, new_height)
        
        elif settings.resize_mode == "custom":
            # 自定义尺寸
            if settings.keep_aspect_ratio:
                # 保持宽高比，选择较小的缩放比例
                width_ratio = settings.target_width / original_size[0]
                height_ratio = settings.target_height / original_size[1]
                ratio = min(width_ratio, height_ratio)
                
                new_width = int(original_size[0] * ratio)
                new_height = int(original_size[1] * ratio)
                new_size = (new_width, new_height)
            else:
                new_size = (settings.target_width, settings.target_height)
        
        else:
            return image
        
        # 执行调整
        return image.resize(new_size, Image.Resampling.LANCZOS)