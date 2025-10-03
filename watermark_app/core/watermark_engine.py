#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水印处理引擎 - 核心水印添加逻辑
重构自命令行版本，适配GUI架构
"""

import os
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass

# 添加父目录到Python路径以导入原项目的工具模块
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from utils.exif_reader import get_capture_date
except ImportError:
    # 如果无法导入，提供一个简单的替代实现
    def get_capture_date(image_path: str) -> Optional[str]:
        """简单的日期获取实现"""
        try:
            from PIL import Image
            from PIL.ExifTags import DATETIME, DATETIMEORIGINAL, DATETIME_DIGITIZED
            
            with Image.open(image_path) as img:
                exif = img._getexif()
                if exif:
                    # 尝试获取拍摄日期
                    for tag_id in [DATETIMEORIGINAL, DATETIME_DIGITIZED, DATETIME]:
                        if tag_id in exif:
                            return exif[tag_id]
            return None
        except:
            return None


@dataclass
class WatermarkConfig:
    """水印配置数据类"""
    text: str = "Sample Watermark"
    font_size: int = 30
    font_color: str = "white"
    position: str = "bottom-right"
    opacity: int = 80  # 0-100
    x_offset: int = 10
    y_offset: int = 10
    rotation: float = 0.0  # 旋转角度
    
    # 高级选项
    font_family: str = "default"
    bold: bool = False
    italic: bool = False
    shadow: bool = False
    shadow_color: str = "black"
    shadow_offset: Tuple[int, int] = (2, 2)


class WatermarkEngine:
    """水印处理引擎"""
    
    def __init__(self):
        self.supported_positions = [
            "top-left", "top-center", "top-right",
            "center-left", "center", "center-right", 
            "bottom-left", "bottom-center", "bottom-right"
        ]
        self._font_cache = {}
    
    def create_watermark(self, image: Image.Image, config: WatermarkConfig) -> Image.Image:
        """
        在图片上创建水印
        
        Args:
            image: PIL图片对象
            config: 水印配置
            
        Returns:
            添加水印后的图片对象
        """
        # 确保图片是RGBA模式以支持透明度
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        
        # 创建水印图层
        watermark_layer = Image.new('RGBA', image.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(watermark_layer)
        
        # 获取字体
        font = self._get_font(config.font_family, config.font_size, config.bold, config.italic)
        
        # 计算文字尺寸
        text_bbox = draw.textbbox((0, 0), config.text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        
        # 计算位置
        x, y = self._calculate_position(
            image.size, (text_width, text_height), 
            config.position, config.x_offset, config.y_offset
        )
        
        # 处理颜色和透明度
        color = self._parse_color(config.font_color)
        alpha = int(255 * config.opacity / 100)
        text_color = color + (alpha,)
        
        # 绘制阴影（如果启用）
        if config.shadow:
            shadow_color = self._parse_color(config.shadow_color)
            shadow_alpha = int(alpha * 0.8)  # 阴影稍微透明一些
            shadow_color_rgba = shadow_color + (shadow_alpha,)
            
            shadow_x = x + config.shadow_offset[0]
            shadow_y = y + config.shadow_offset[1]
            draw.text((shadow_x, shadow_y), config.text, font=font, fill=shadow_color_rgba)
        
        # 绘制主文字
        draw.text((x, y), config.text, font=font, fill=text_color)
        
        # 如果有旋转，处理旋转
        if config.rotation != 0:
            watermark_layer = watermark_layer.rotate(config.rotation, expand=True)
            # 重新计算位置以保持中心对齐
            new_width, new_height = watermark_layer.size
            offset_x = (image.width - new_width) // 2
            offset_y = (image.height - new_height) // 2
            
            # 创建新的图层来放置旋转后的水印
            rotated_layer = Image.new('RGBA', image.size, (255, 255, 255, 0))
            rotated_layer.paste(watermark_layer, (offset_x, offset_y), watermark_layer)
            watermark_layer = rotated_layer
        
        # 合并图层
        result = Image.alpha_composite(image, watermark_layer)
        return result.convert("RGB")
    
    def create_watermark_from_exif(self, image_path: str, config: WatermarkConfig) -> Optional[Image.Image]:
        """
        从图片EXIF信息创建水印
        
        Args:
            image_path: 图片文件路径
            config: 水印配置（文本会被EXIF日期覆盖）
            
        Returns:
            添加水印后的图片对象，失败返回None
        """
        try:
            # 获取EXIF日期
            capture_date = get_capture_date(image_path)
            if not capture_date:
                print(f"无法获取图片 {image_path} 的EXIF日期信息")
                return None
            
            # 创建新的配置，使用EXIF日期作为水印文本
            exif_config = WatermarkConfig(
                text=f"拍摄时间: {capture_date}",
                font_size=config.font_size,
                font_color=config.font_color,
                position=config.position,
                opacity=config.opacity,
                x_offset=config.x_offset,
                y_offset=config.y_offset,
                rotation=config.rotation,
                font_family=config.font_family,
                bold=config.bold,
                italic=config.italic,
                shadow=config.shadow,
                shadow_color=config.shadow_color,
                shadow_offset=config.shadow_offset
            )
            
            # 加载图片并添加水印
            with Image.open(image_path) as img:
                return self.create_watermark(img, exif_config)
                
        except Exception as e:
            print(f"从EXIF创建水印失败: {e}")
            return None
    
    def _get_font(self, font_family: str, size: int, bold: bool = False, italic: bool = False):
        """获取字体对象，带缓存，修复default字体大小和样式问题"""
        cache_key = f"{font_family}_{size}_{bold}_{italic}"
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]
        font = None
        # default特殊处理
        if font_family in ["default", "默认"] or not font_family:
            # load_default()不支持大小，需用truetype加载常用字体
            try:
                # 优先用Arial
                font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)
            except Exception:
                font = ImageFont.load_default()
        else:
            # 其它字体直接用路径加载
            try:
                # 仅英文常用字体支持粗体/斜体
                basename = os.path.basename(font_family).lower()
                if basename.startswith("arial"):
                    if bold and italic:
                        font_path = "C:/Windows/Fonts/arialbi.ttf"
                    elif bold:
                        font_path = "C:/Windows/Fonts/arialbd.ttf"
                    elif italic:
                        font_path = "C:/Windows/Fonts/ariali.ttf"
                    else:
                        font_path = font_family
                    font = ImageFont.truetype(font_path, size)
                else:
                    font = ImageFont.truetype(font_family, size)
            except Exception:
                font = ImageFont.load_default()
        self._font_cache[cache_key] = font
        return font
    
    def _calculate_position(self, image_size: Tuple[int, int], text_size: Tuple[int, int], 
                           position: str, x_offset: int, y_offset: int) -> Tuple[int, int]:
        """计算水印位置"""
        img_width, img_height = image_size
        text_width, text_height = text_size
        
        # Determine anchor (base) position for the preset
        if position == "top-left":
            anchor_x, anchor_y = 0, 0
            h_align = 'left'; v_align = 'top'
        elif position == "top-center":
            anchor_x, anchor_y = (img_width - text_width) // 2, 0
            h_align = 'center'; v_align = 'top'
        elif position == "top-right":
            anchor_x, anchor_y = img_width - text_width, 0
            h_align = 'right'; v_align = 'top'
        elif position == "center-left":
            anchor_x, anchor_y = 0, (img_height - text_height) // 2
            h_align = 'left'; v_align = 'center'
        elif position == "center":
            anchor_x, anchor_y = (img_width - text_width) // 2, (img_height - text_height) // 2
            h_align = 'center'; v_align = 'center'
        elif position == "center-right":
            anchor_x, anchor_y = img_width - text_width, (img_height - text_height) // 2
            h_align = 'right'; v_align = 'center'
        elif position == "bottom-left":
            anchor_x, anchor_y = 0, img_height - text_height
            h_align = 'left'; v_align = 'bottom'
        elif position == "bottom-center":
            anchor_x, anchor_y = (img_width - text_width) // 2, img_height - text_height
            h_align = 'center'; v_align = 'bottom'
        else:
            anchor_x, anchor_y = img_width - text_width, img_height - text_height
            h_align = 'right'; v_align = 'bottom'

        # Apply offsets: for left/center/top anchors offsets are added, for right/bottom anchors offsets are subtracted (margin)
        if h_align == 'right':
            x = anchor_x - x_offset
        else:
            x = anchor_x + x_offset

        if v_align == 'bottom':
            y = anchor_y - y_offset
        else:
            y = anchor_y + y_offset

        return (max(0, int(x)), max(0, int(y)))
    
    def _parse_color(self, color_str: str) -> Tuple[int, int, int]:
        """解析颜色字符串为RGB元组"""
        if color_str.startswith('#'):
            # 十六进制颜色
            hex_color = color_str[1:]
            if len(hex_color) == 6:
                return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        # 预定义颜色名称
        color_map = {
            'white': (255, 255, 255),
            'black': (0, 0, 0),
            'red': (255, 0, 0),
            'green': (0, 255, 0),
            'blue': (0, 0, 255),
            'yellow': (255, 255, 0),
            'cyan': (0, 255, 255),
            'magenta': (255, 0, 255),
            'gray': (128, 128, 128),
            'grey': (128, 128, 128)
        }
        
        return color_map.get(color_str.lower(), (255, 255, 255))
    
    def get_text_size(self, text: str, config: WatermarkConfig) -> Tuple[int, int]:
        """获取文本渲染尺寸"""
        font = self._get_font(config.font_family, config.font_size, config.bold, config.italic)
        
        # 创建临时图像来计算文字尺寸
        temp_img = Image.new('RGB', (1, 1))
        draw = ImageDraw.Draw(temp_img)
        
        bbox = draw.textbbox((0, 0), text, font=font)
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        return (width, height)