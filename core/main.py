#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片水印添加工具主程序
从图片EXIF信息中提取拍摄时间并添加为水印
"""

import os
import sys

# 添加上级目录到sys.path以便正确导入模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.cli import parse_arguments
from utils.watermark import process_images


def main():
    """主函数"""
    # 解析命令行参数
    args = parse_arguments()
    
    # 检查输入路径是否存在
    if not os.path.exists(args.input_path):
        print(f"错误: 路径 '{args.input_path}' 不存在")
        sys.exit(1)
    
    # 显示处理参数
    print(f"开始处理: {args.input_path}")
    print(f"字体大小: {args.font_size}")
    print(f"字体颜色: {args.font_color}")
    print(f"水印位置: {args.position}")
    print("-" * 40)
    
    try:
        # 处理图片
        process_images(
            input_path=args.input_path,
            font_size=args.font_size,
            font_color=args.font_color,
            position=args.position
        )
        print("-" * 40)
        print("处理完成！")
    except Exception as e:
        print(f"处理过程中出现错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()