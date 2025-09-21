#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
水印处理模块
"""

import os
from PIL import Image, ImageDraw, ImageFont
from exif_reader import get_capture_date, is_image_file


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
    try:
        # 在不同系统上尝试不同的字体
        if os.name == 'nt':  # Windows
            font = ImageFont.truetype("arial.ttf", font_size)
        else:  # Unix-like systems
            font = ImageFont.truetype("DejaVuSans.ttf", font_size)
    except:
        # 如果无法加载指定字体，则使用默认字体
        font = ImageFont.load_default()
    
    # 获取文字尺寸
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
    except:
        # 兼容旧版本Pillow
        text_width, text_height = draw.textsize(text, font=font)
    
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
    处理指定路径下的所有图片
    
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
    
    # 创建输出目录
    output_dir = os.path.join(base_dir, f"{os.path.basename(base_dir)}_watermark")
    os.makedirs(output_dir, exist_ok=True)
    
    # 处理每个图片文件
    processed_count = 0
    for file_path in files:
        if not is_image_file(file_path):
            continue
            
        # 获取拍摄日期
        capture_date = get_capture_date(file_path)
        if not capture_date:
            print(f"警告: 无法从 {file_path} 获取拍摄时间，跳过处理")
            continue
            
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