#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
命令行参数解析模块
"""

import argparse


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="图片水印添加工具 - 从EXIF信息中提取拍摄时间并添加为水印",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python main.py /path/to/images
  python main.py /path/to/images -s 36 -c white -p bottom-right
  python main.py /path/to/images -s 24 -c "#FF0000" -p center
        """
    )
    
    parser.add_argument(
        "input_path",
        help="图片文件路径或包含图片的目录路径"
    )
    
    parser.add_argument(
        "-s", "--font-size",
        type=int,
        default=30,
        help="字体大小 (默认: 30)"
    )
    
    parser.add_argument(
        "-c", "--font-color",
        default="white",
        help='字体颜色，可以是颜色名称("red", "blue")或十六进制值("#FF0000") (默认: "white")'
    )
    
    parser.add_argument(
        "-p", "--position",
        choices=["top-left", "top-right", "bottom-left", "bottom-right", "center"],
        default="bottom-right",
        help="水印位置 (默认: bottom-right)"
    )
    
    return parser.parse_args()