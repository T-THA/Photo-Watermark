#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水印处理模块
"""

import os
# 添加上级目录到sys.path以便正确导入模块
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image, ImageDraw, ImageFont
from utils.exif_reader import get_capture_date, is_image_file


def add_watermark(image_path, text, font_size=30, font_color="white", position="bottom-right"):
    """
    在图片上添加文字水印
    
    Args:
        image_path (str): 图片文件路径
        text (str): 水印文字
        font_size (int): 字体大小
        font_color (str): 字体颜色
        position (str): 水印位置
        
    Returns:
        PIL.Image: 添加水印后的图片对象
    """
    # 打开图片
    image = Image.open(image_path).convert("RGBA")
    
    # 创建水印图层
    txt_layer = Image.new('RGBA', image.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(txt_layer)
    
    # 尝试使用系统字体，如果失败则使用默认字体
    font = None
    try:
        # 在不同系统上尝试不同的字体
        if os.name == 'nt':  # Windows
            # 尝试多种Windows字体
            windows_fonts = [
                "simhei.ttf",      # 黑体（中文支持）
                "msyh.ttc",        # 微软雅黑（中文支持）
                "arial.ttf",       # Arial
                "calibri.ttf"     # Calibri
            ]
            for font_name in windows_fonts:
                try:
                    font = ImageFont.truetype(font_name, font_size)
                    break
                except:
                    continue
        else:  # Unix-like systems (macOS, Linux)
            # 尝试多种Unix字体
            unix_fonts = [
                "PingFang.ttc",           # macOS苹方字体（中文支持）
                "Heiti SC.ttc",           # macOS黑体-简（中文支持）
                "DejaVuSans.ttf",         # Debian/Ubuntu等系统常用
                "Arial.ttf",              # Arial字体
                "LiberationSans.ttf",     # Fedora等系统常用
                "NotoSansCJK-Regular.ttc" # Google思源黑体（中文支持）
            ]
            for font_name in unix_fonts:
                try:
                    font = ImageFont.truetype(font_name, font_size)
                    break
                except:
                    continue
    except:
        pass
    
    # 如果无法加载指定字体，则使用默认字体
    if font is None:
        font = ImageFont.load_default()
    
    # 获取文字尺寸
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
    except:
        # 兼容旧版本Pillow
        try:
            text_width, text_height = draw.textsize(text, font=font)
        except:
            # 如果都无法获取文字尺寸，使用默认值估算
            # 假设平均字符宽度为字体大小的0.6倍
            text_width = int(font_size * len(text) * 0.6)
            text_height = font_size
    
    # 根据位置参数计算水印位置
    margin = 10  # 边距
    if position == "top-left":
        x, y = margin, margin
    elif position == "top-right":
        x, y = image.width - text_width - margin, margin
    elif position == "bottom-left":
        x, y = margin, image.height - text_height - margin
    elif position == "bottom-right":
        x, y = image.width - text_width - margin, image.height - text_height - margin
    elif position == "center":
        x, y = (image.width - text_width) // 2, (image.height - text_height) // 2
    else:
        x, y = image.width - text_width - margin, image.height - text_height - margin
    
    # 绘制文字水印
    draw.text((x, y), text, font=font, fill=font_color)
    
    # 合并图层
    watermarked = Image.alpha_composite(image, txt_layer)
    
    return watermarked.convert("RGB")


def process_images(input_path, font_size=30, font_color="white", position="bottom-right"):
    """
    处理指定路径下的所有图片，使用拍摄日期作为水印文字
    
    Args:
        input_path (str): 输入路径（文件或目录）
        font_size (int): 字体大小
        font_color (str): 字体颜色
        position (str): 水印位置
    """
    # 确定处理的文件列表
    if os.path.isfile(input_path):
        # 单个文件
        files = [input_path]
        base_dir = os.path.dirname(input_path)
    else:
        # 目录中的所有文件
        files = [os.path.join(input_path, f) for f in os.listdir(input_path)]
        base_dir = input_path
    
    # 创建输出目录 - 优化目录结构
    # 如果是处理单个文件，输出到watermark目录
    # 如果是处理目录，输出到同级目录下的{目录名}_watermark
    if os.path.isfile(input_path):
        output_dir = os.path.join(os.path.dirname(base_dir), "watermark")
    else:
        dir_name = os.path.basename(os.path.normpath(input_path))
        output_dir = os.path.join(base_dir, f"{dir_name}_watermark")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 处理每个图片文件
    processed_count = 0
    for file_path in files:
        if not is_image_file(file_path):
            continue
            
        # 获取拍摄日期
        capture_date = get_capture_date(file_path)
        
        # 如果无法获取拍摄日期，使用默认文本
        if not capture_date:
            capture_date = "1970-01-01"
            print(f"警告: 无法从 {file_path} 获取拍摄时间，使用默认日期")
            
        try:
            # 添加水印
            watermarked_image = add_watermark(
                file_path, 
                capture_date, 
                font_size=font_size, 
                font_color=font_color, 
                position=position
            )
            
            # 保存处理后的图片
            filename = os.path.basename(file_path)
            name, ext = os.path.splitext(filename)
            output_path = os.path.join(output_dir, f"{name}_watermark{ext}")
            
            watermarked_image.save(output_path)
            print(f"已处理: {file_path} -> {output_path}")
            processed_count += 1
            
        except Exception as e:
            print(f"处理 {file_path} 时出错: {e}")
    
    print(f"共处理 {processed_count} 张图片")


def process_images_with_custom_text(input_path, text, font_size=30, font_color="white", position="bottom-right"):
    """
    使用自定义文本处理指定路径下的所有图片
    
    Args:
        input_path (str): 输入路径（文件或目录）
        text (str): 自定义水印文本
        font_size (int): 字体大小
        font_color (str): 字体颜色
        position (str): 水印位置
    """
    # 确定处理的文件列表
    if os.path.isfile(input_path):
        # 单个文件
        files = [input_path]
        base_dir = os.path.dirname(input_path)
    else:
        # 目录中的所有文件
        files = [os.path.join(input_path, f) for f in os.listdir(input_path)]
        base_dir = input_path
    
    # 创建输出目录 - 优化目录结构
    # 如果是处理单个文件，输出到watermark目录
    # 如果是处理目录，输出到同级目录下的{目录名}_watermark
    if os.path.isfile(input_path):
        output_dir = os.path.join(os.path.dirname(base_dir), "watermark")
    else:
        dir_name = os.path.basename(os.path.normpath(input_path))
        output_dir = os.path.join(base_dir, f"{dir_name}_watermark")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # 处理每个图片文件
    processed_count = 0
    for file_path in files:
        if not is_image_file(file_path):
            continue
            
        try:
            # 添加水印
            watermarked_image = add_watermark(
                file_path, 
                text, 
                font_size=font_size, 
                font_color=font_color, 
                position=position
            )
            
            # 保存处理后的图片
            filename = os.path.basename(file_path)
            name, ext = os.path.splitext(filename)
            output_path = os.path.join(output_dir, f"{name}_watermark{ext}")
            
            watermarked_image.save(output_path)
            print(f"已处理: {file_path} -> {output_path}")
            processed_count += 1
            
        except Exception as e:
            print(f"处理 {file_path} 时出错: {e}")
    
    print(f"共处理 {processed_count} 张图片")