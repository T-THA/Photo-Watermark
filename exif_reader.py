#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EXIF信息读取模块
"""

import exifread
from datetime import datetime
import os


def get_capture_date(image_path):
    """
    从图片EXIF信息中获取拍摄时间
    
    Args:
        image_path (str): 图片文件路径
        
    Returns:
        str: 格式化后的拍摄日期 "YYYY-MM-DD"，如果无法获取则返回None
    """
    try:
        with open(image_path, 'rb') as f:
            tags = exifread.process_file(f, details=False)
            
        # 尝试获取拍摄时间
        datetime_tag = None
        for tag in ['EXIF DateTimeOriginal', 'Image DateTime']:
            if tag in tags:
                datetime_tag = tags[tag]
                break
                
        if datetime_tag:
            # 将字符串转换为日期对象，再格式化为需要的格式
            datetime_str = str(datetime_tag)
            # 处理不同的日期格式
            if ':' in datetime_str and ' ' in datetime_str:
                date_part = datetime_str.split(' ')[0]
                if ':' in date_part:
                    # 格式: YYYY:MM:DD
                    parts = date_part.split(':')
                    return f"{parts[0]}-{parts[1]}-{parts[2]}"
            
        return None
    except Exception as e:
        print(f"读取EXIF信息时出错 {image_path}: {e}")
        return None


def is_image_file(file_path):
    """
    判断文件是否为图片文件
    
    Args:
        file_path (str): 文件路径
        
    Returns:
        bool: 是否为支持的图片文件格式
    """
    image_extensions = {'.jpg', '.jpeg', '.png', '.tiff', '.tif'}
    _, ext = os.path.splitext(file_path.lower())
    return ext in image_extensions