#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EXIF信息读取模块测试
"""

import unittest
import os
import sys

# 添加项目根目录到sys.path以便正确导入模块
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.exif_reader import get_capture_date, is_image_file


class TestExifReader(unittest.TestCase):
    """EXIF信息读取模块测试类"""

    def test_is_image_file(self):
        """测试图片文件判断功能"""
        # 测试支持的图片格式
        self.assertTrue(is_image_file("test.jpg"))
        self.assertTrue(is_image_file("test.jpeg"))
        self.assertTrue(is_image_file("test.png"))
        self.assertTrue(is_image_file("test.tiff"))
        self.assertTrue(is_image_file("test.tif"))
        
        # 测试不支持的格式
        self.assertFalse(is_image_file("test.txt"))
        self.assertFalse(is_image_file("test.pdf"))
        
        # 测试大小写不敏感
        self.assertTrue(is_image_file("test.JPG"))
        self.assertTrue(is_image_file("test.JPEG"))
        self.assertTrue(is_image_file("test.PNG"))


if __name__ == '__main__':
    unittest.main()