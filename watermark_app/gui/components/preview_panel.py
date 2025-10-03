#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预览面板组件 - 显示图片预览和水印效果
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from typing import Optional, Callable
import threading
import sys
from pathlib import Path

# 添加父目录到Python路径
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from core.watermark_engine import WatermarkEngine
from core.file_handler import ImageInfo


class PreviewPanel:
    """预览面板组件"""
    
    def __init__(self, parent: tk.Widget):
        self.parent = parent
        self.current_image: Optional[Image.Image] = None
        self.current_image_info: Optional[ImageInfo] = None
        self.watermarked_image: Optional[Image.Image] = None
        self.display_image: Optional[ImageTk.PhotoImage] = None
        self.zoom_factor = 1.0
        self.max_size = (600, 400)  # 预览区域最大尺寸
        self.comparison_mode = False
        
        # 水印引擎
        self.watermark_engine = WatermarkEngine()
        self.watermark_update_callback: Optional[Callable] = None
        
        # 预览模式
        self.preview_mode = tk.StringVar(value="watermark")  # "original", "watermark", "comparison"
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建控制栏
        control_frame = ttk.Frame(self.main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 预览模式选择
        mode_frame = ttk.LabelFrame(control_frame, text="预览模式", padding=5)
        mode_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(mode_frame, text="原图", variable=self.preview_mode, 
                       value="original", command=self._on_preview_mode_changed).pack(side=tk.LEFT)
        ttk.Radiobutton(mode_frame, text="水印效果", variable=self.preview_mode, 
                       value="watermark", command=self._on_preview_mode_changed).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Radiobutton(mode_frame, text="对比", variable=self.preview_mode, 
                       value="comparison", command=self._on_preview_mode_changed).pack(side=tk.LEFT, padx=(5, 0))
        
        # 缩放控制
        zoom_frame = ttk.Frame(control_frame)
        zoom_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(zoom_frame, text="缩放:").pack(side=tk.LEFT)
        
        self.zoom_var = tk.StringVar(value="适应窗口")
        zoom_combo = ttk.Combobox(zoom_frame, textvariable=self.zoom_var, 
                                 values=["25%", "50%", "75%", "100%", "125%", "150%", "200%", "适应窗口"],
                                 state="readonly", width=10)
        zoom_combo.pack(side=tk.LEFT, padx=(5, 0))
        zoom_combo.bind('<<ComboboxSelected>>', self._on_zoom_changed)
        
        # 快速预览按钮
        quick_frame = ttk.Frame(control_frame)
        quick_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(quick_frame, text="刷新预览", command=self.refresh_preview, width=10).pack(side=tk.LEFT)
        ttk.Button(quick_frame, text="适应窗口", command=self.fit_to_window, width=10).pack(side=tk.LEFT, padx=(2, 0))
        
        # 图片信息标签
        self.info_label = ttk.Label(control_frame, text="")
        self.info_label.pack(side=tk.RIGHT)
        
        # 状态标签
        self.status_label = ttk.Label(control_frame, text="", foreground="blue")
        self.status_label.pack(side=tk.RIGHT, padx=(0, 10))
        
        # 创建滚动预览区域
        canvas_frame = ttk.Frame(self.main_frame)
        canvas_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建Canvas和滚动条
        self.canvas = tk.Canvas(canvas_frame, bg='#f0f0f0', highlightthickness=0)
        
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 布局
        self.canvas.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定事件
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<B1-Motion>', self._on_canvas_drag)
        self.canvas.bind('<MouseWheel>', self._on_mouse_wheel)
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        
        # 显示默认状态
        self._show_empty_state()
    
    def set_watermark_update_callback(self, callback: Callable):
        """设置水印更新回调函数"""
        self.watermark_update_callback = callback
    
    def show_image_info(self, image_info: ImageInfo):
        """显示图片信息并加载预览"""
        try:
            self.current_image_info = image_info
            # 加载原图
            self.current_image = Image.open(image_info.path)
            
            # 更新信息标签
            width, height = self.current_image.size
            size_str = self._format_file_size(image_info.size)
            self.info_label.config(text=f"{image_info.filename} - {width}×{height} - {size_str}")
            
            # 根据当前模式更新显示
            self._update_preview_display()
            
        except Exception as e:
            print(f"加载图片失败: {e}")
            self.show_placeholder("加载失败")
    
    def update_watermark_preview(self, watermark_settings):
        """更新水印预览 - 异步处理"""
        if not self.current_image:
            return
        
        self.status_label.config(text="生成预览中...")
        
        # 在后台线程中生成水印预览
        def generate_preview():
            try:
                # 为预览生成较小尺寸的水印图片
                preview_image = self._create_preview_size_image()
                watermarked = self.watermark_engine.apply_watermark(preview_image, watermark_settings)
                
                # 在主线程中更新UI
                self.parent.after(0, lambda: self._update_watermark_result(watermarked))
                
            except Exception as e:
                print(f"生成水印预览失败: {e}")
                self.parent.after(0, lambda: self.status_label.config(text="预览失败"))
        
        threading.Thread(target=generate_preview, daemon=True).start()
    
    def _create_preview_size_image(self) -> Image.Image:
        """创建适合预览的图片尺寸"""
        if not self.current_image:
            return None
        
        # 计算预览尺寸（限制最大尺寸以提高性能）
        max_preview_size = 800
        width, height = self.current_image.size
        
        if max(width, height) > max_preview_size:
            if width > height:
                new_width = max_preview_size
                new_height = int(height * max_preview_size / width)
            else:
                new_height = max_preview_size
                new_width = int(width * max_preview_size / height)
            
            return self.current_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        else:
            return self.current_image.copy()
    
    def _update_watermark_result(self, watermarked_image: Image.Image):
        """更新水印处理结果"""
        self.watermarked_image = watermarked_image
        self.status_label.config(text="预览已更新")
        
        # 根据当前预览模式更新显示
        self._update_preview_display()
        
        # 清空状态标签
        self.parent.after(2000, lambda: self.status_label.config(text=""))
    
    def _on_preview_mode_changed(self):
        """预览模式改变事件"""
        self._update_preview_display()
    
    def _update_preview_display(self):
        """根据当前模式更新预览显示"""
        mode = self.preview_mode.get()
        
        if mode == "original":
            if self.current_image:
                self._show_single_image(self.current_image, "原图")
        elif mode == "watermark":
            if self.watermarked_image:
                self._show_single_image(self.watermarked_image, "水印效果")
            elif self.current_image:
                self._show_single_image(self.current_image, "原图 (未添加水印)")
        elif mode == "comparison":
            if self.current_image and self.watermarked_image:
                self._show_comparison_view()
            elif self.current_image:
                self._show_single_image(self.current_image, "原图 (对比模式)")
    
    def _show_single_image(self, image: Image.Image, title: str = ""):
        """显示单张图片"""
        # 清除之前的显示
        self.canvas.delete("all")
        
        # 计算显示尺寸
        display_size = self._calculate_display_size(image)
        
        if display_size[0] <= 0 or display_size[1] <= 0:
            return
        
        # 缩放图片
        display_image = image.resize(display_size, Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        self.display_image = ImageTk.PhotoImage(display_image)
        
        # 在canvas上显示
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # 计算居中位置
        x = max(0, (canvas_width - display_size[0]) // 2)
        y = max(0, (canvas_height - display_size[1]) // 2)
        
        # 添加背景方格图案（用于显示透明度效果）
        self._draw_transparency_background(x, y, display_size[0], display_size[1])
        
        # 显示图片
        self.canvas.create_image(x, y, anchor=tk.NW, image=self.display_image, tags="main_image")
        
        # 添加标题
        if title:
            self.canvas.create_text(canvas_width // 2, 10, text=title, 
                                   font=("Arial", 12, "bold"), fill="black", tags="title")
        
        # 更新滚动区域
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def _show_comparison_view(self):
        """显示对比视图"""
        if not (self.current_image and self.watermarked_image):
            return
        
        # 清空canvas
        self.canvas.delete("all")
        
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # 计算每个图片的显示区域
        available_width = (canvas_width - 30) // 2  # 留出间隔空间
        available_height = canvas_height - 80  # 留出标题和标签空间
        
        # 计算合适的显示尺寸
        original_size = self._calculate_comparison_size(self.current_image, available_width, available_height)
        watermark_size = self._calculate_comparison_size(self.watermarked_image, available_width, available_height)
        
        # 使用相同的尺寸以便对比
        display_size = (min(original_size[0], watermark_size[0]), 
                       min(original_size[1], watermark_size[1]))
        
        # 调整图片尺寸
        original_resized = self.current_image.resize(display_size, Image.Resampling.LANCZOS)
        watermark_resized = self.watermarked_image.resize(display_size, Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        self.original_photo = ImageTk.PhotoImage(original_resized)
        self.watermark_photo = ImageTk.PhotoImage(watermark_resized)
        
        # 计算位置
        x1 = (canvas_width // 4) - (display_size[0] // 2)
        x2 = (canvas_width * 3 // 4) - (display_size[0] // 2)
        y = (canvas_height - display_size[1]) // 2
        
        # 绘制背景
        self._draw_transparency_background(x1, y, display_size[0], display_size[1])
        self._draw_transparency_background(x2, y, display_size[0], display_size[1])
        
        # 显示图片
        self.canvas.create_image(x1, y, anchor=tk.NW, image=self.original_photo, tags="original")
        self.canvas.create_image(x2, y, anchor=tk.NW, image=self.watermark_photo, tags="watermark")
        
        # 添加标签
        self.canvas.create_text(x1 + display_size[0] // 2, y - 20, text="原图", 
                               font=("Arial", 12, "bold"), fill="black", tags="label")
        self.canvas.create_text(x2 + display_size[0] // 2, y - 20, text="水印效果", 
                               font=("Arial", 12, "bold"), fill="black", tags="label")
        
        # 添加分隔线
        line_x = canvas_width // 2
        self.canvas.create_line(line_x, 10, line_x, canvas_height - 10, 
                               fill="gray", width=2, dash=(5, 5), tags="separator")
    
    def _calculate_comparison_size(self, image: Image.Image, max_width: int, max_height: int) -> tuple:
        """计算对比模式下的图片尺寸"""
        original_width, original_height = image.size
        
        # 计算缩放比例
        scale_x = max_width / original_width
        scale_y = max_height / original_height
        scale = min(scale_x, scale_y, 1.0)  # 不超过原尺寸
        
        return (int(original_width * scale), int(original_height * scale))
    
    def refresh_preview(self):
        """刷新预览"""
        if self.watermark_update_callback:
            self.watermark_update_callback()
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes}B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f}KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f}MB"
    
    def _calculate_display_size(self, image: Image.Image = None):
        """计算显示尺寸"""
        if image is None:
            image = self.current_image
            
        if not image:
            return (0, 0)
        
        original_width, original_height = image.size
        canvas_width = max(self.canvas.winfo_width(), 100)
        canvas_height = max(self.canvas.winfo_height(), 100)
        
        zoom_text = self.zoom_var.get()
        
        if zoom_text == "适应窗口":
            # 计算适合窗口的缩放比例
            scale_x = (canvas_width - 40) / original_width
            scale_y = (canvas_height - 40) / original_height
            scale = min(scale_x, scale_y, 1.0)  # 不超过原尺寸
            
            display_width = int(original_width * scale)
            display_height = int(original_height * scale)
        else:
            # 按百分比缩放
            if zoom_text.endswith('%'):
                try:
                    zoom_percent = int(zoom_text[:-1])
                    scale = zoom_percent / 100.0
                except ValueError:
                    scale = 1.0
            else:
                scale = 1.0
            
            display_width = int(original_width * scale)
            display_height = int(original_height * scale)
        
        return (display_width, display_height)
    
    def _on_zoom_changed(self, event=None):
        """缩放改变事件"""
        self._update_display()
    
    def _zoom_in(self):
        """放大"""
        current_zoom = self.zoom_var.get()
        zoom_levels = ["25%", "50%", "75%", "100%", "125%", "150%", "200%"]
        
        if current_zoom in zoom_levels:
            current_index = zoom_levels.index(current_zoom)
            if current_index < len(zoom_levels) - 1:
                self.zoom_var.set(zoom_levels[current_index + 1])
                self._update_display()
    
    def _zoom_out(self):
        """缩小"""
        current_zoom = self.zoom_var.get()
        zoom_levels = ["25%", "50%", "75%", "100%", "125%", "150%", "200%"]
        
        if current_zoom in zoom_levels:
            current_index = zoom_levels.index(current_zoom)
            if current_index > 0:
                self.zoom_var.set(zoom_levels[current_index - 1])
                self._update_display()
    
    def _show_empty_state(self):
        """显示空状态"""
        self.show_placeholder("请选择图片进行预览")
    
    def _update_display(self):
        """更新显示"""
        if not self.current_image:
            return
        
        # 清除之前的显示
        self.canvas.delete("all")
        
        # 计算显示尺寸
        display_size = self._calculate_display_size()
        
        if display_size[0] <= 0 or display_size[1] <= 0:
            return
        
        # 缩放图片
        display_image = self.current_image.resize(display_size, Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        self.display_image = ImageTk.PhotoImage(display_image)
        
        # 在canvas上显示
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # 计算居中位置
        x = max(0, (canvas_width - display_size[0]) // 2)
        y = max(0, (canvas_height - display_size[1]) // 2)
        
        # 添加背景方格图案（用于显示透明度效果）
        self._draw_transparency_background(x, y, display_size[0], display_size[1])
        
        # 显示图片
        self.canvas.create_image(x, y, anchor=tk.NW, image=self.display_image, tags="main_image")
        
        # 更新滚动区域
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
    
    def _draw_transparency_background(self, x, y, width, height):
        """绘制透明度背景方格"""
        # 绘制透明度背景的方格图案
        grid_size = 10
        for i in range(0, width, grid_size):
            for j in range(0, height, grid_size):
                color = "#CCCCCC" if (i // grid_size + j // grid_size) % 2 == 0 else "#FFFFFF"
                x1, y1 = x + i, y + j
                x2, y2 = min(x + i + grid_size, x + width), min(y + j + grid_size, y + height)
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="", tags="background")
    
    def show_comparison(self, original_image: Image.Image, processed_image: Image.Image, filename: str = ""):
        """显示原图和处理后图片的对比"""
        # 创建并排对比显示
        original_width, original_height = original_image.size
        processed_width, processed_height = processed_image.size
        
        # 计算合适的显示尺寸
        max_width = (self.canvas.winfo_width() - 30) // 2  # 留出间隔空间
        max_height = self.canvas.winfo_height() - 50
        
        # 计算缩放比例
        scale1 = min(max_width / original_width, max_height / original_height, 1.0)
        scale2 = min(max_width / processed_width, max_height / processed_height, 1.0)
        scale = min(scale1, scale2)  # 使用相同缩放比例
        
        # 调整图片尺寸
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        
        original_resized = original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        processed_resized = processed_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        self.original_photo = ImageTk.PhotoImage(original_resized)
        self.processed_photo = ImageTk.PhotoImage(processed_resized)
        
        # 清空canvas
        self.canvas.delete("all")
        
        # 计算位置
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        # 左侧显示原图
        x1 = (canvas_width // 4) - (new_width // 2)
        y1 = (canvas_height - new_height) // 2
        
        # 右侧显示处理后图片
        x2 = (canvas_width * 3 // 4) - (new_width // 2)
        y2 = y1
        
        # 绘制背景
        self._draw_transparency_background(x1, y1, new_width, new_height)
        self._draw_transparency_background(x2, y2, new_width, new_height)
        
        # 显示图片
        self.canvas.create_image(x1, y1, anchor=tk.NW, image=self.original_photo, tags="original")
        self.canvas.create_image(x2, y2, anchor=tk.NW, image=self.processed_photo, tags="processed")
        
        # 添加标签
        self.canvas.create_text(x1 + new_width // 2, y1 - 15, text="原图", 
                               font=("Arial", 12, "bold"), fill="black", tags="label")
        self.canvas.create_text(x2 + new_width // 2, y2 - 15, text="水印效果", 
                               font=("Arial", 12, "bold"), fill="black", tags="label")
        
        # 添加分隔线
        line_x = canvas_width // 2
        self.canvas.create_line(line_x, 10, line_x, canvas_height - 10, 
                               fill="gray", width=2, dash=(5, 5), tags="separator")
        
        # 更新信息标签
        width, height = original_image.size
        info_text = f"{filename} - {width} x {height} - 对比模式"
        self.info_label.config(text=info_text)
    
    def toggle_comparison_mode(self):
        """切换对比模式"""
        # 这个方法可以由外部调用来切换对比显示
        # 需要保存当前的原图和处理后图片引用
        pass
    
    def get_mouse_position_on_image(self, event):
        """获取鼠标在图片上的位置"""
        # 将canvas坐标转换为图片坐标
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        
        # 找到图片在canvas上的位置
        items = self.canvas.find_overlapping(canvas_x, canvas_y, canvas_x, canvas_y)
        for item in items:
            if "main_image" in self.canvas.gettags(item):
                # 计算相对于图片的坐标
                bbox = self.canvas.bbox(item)
                if bbox:
                    img_x = canvas_x - bbox[0]
                    img_y = canvas_y - bbox[1]
                    return (int(img_x), int(img_y))
        
        return None
    
    def _on_canvas_click(self, event):
        """Canvas点击事件"""
        self.canvas.focus_set()
        self._last_x = event.x
        self._last_y = event.y
        
        # 获取鼠标在图片上的位置
        pos = self.get_mouse_position_on_image(event)
        if pos:
            print(f"点击位置: {pos}")  # 用于调试，后续可用于颜色取样等功能
    
    def _on_canvas_drag(self, event):
        """Canvas拖拽事件 - 改进的拖拽体验"""
        if hasattr(self, '_last_x') and hasattr(self, '_last_y'):
            dx = event.x - self._last_x
            dy = event.y - self._last_y
            
            # 更平滑的拖拽
            self.canvas.scan_dragto(event.x, event.y, gain=1)
            
            self._last_x = event.x
            self._last_y = event.y
    
    def _on_mouse_wheel(self, event):
        """鼠标滚轮事件 - 改进的缩放功能"""
        # 如果当前是适应窗口模式，先切换到实际尺寸
        current_zoom = self.zoom_var.get()
        
        if current_zoom == "适应窗口":
            self.zoom_var.set("100%")
        
        # 实现缩放功能
        if event.delta > 0:
            self._zoom_in()
        else:
            self._zoom_out()
    
    def add_zoom_indicator(self):
        """添加缩放指示器"""
        # 在canvas上显示当前缩放比例
        zoom_text = self.zoom_var.get()
        if zoom_text != "适应窗口":
            self.canvas.create_text(10, 10, text=f"缩放: {zoom_text}", 
                                   font=("Arial", 10), fill="black", 
                                   anchor=tk.NW, tags="zoom_indicator")
    
    def save_current_view(self, filename: str):
        """保存当前预览视图为图片"""
        if self.current_image:
            try:
                # 获取当前显示的图片
                display_size = self._calculate_display_size()
                if display_size[0] > 0 and display_size[1] > 0:
                    display_image = self.current_image.resize(display_size, Image.Resampling.LANCZOS)
                    display_image.save(filename)
                    return True
            except Exception as e:
                print(f"保存预览失败: {e}")
        return False
    
    def show_image(self, image_path: str):
        """显示图片"""
        try:
            # 加载图片
            self.current_image = Image.open(image_path)
            
            # 更新信息标签
            width, height = self.current_image.size
            self.info_label.config(text=f"{width} x {height}")
            
            # 刷新显示
            self._update_display()
            
        except Exception as e:
            print(f"加载图片失败: {e}")
            self.show_placeholder("加载失败")
    
    def show_processed_image(self, image: Image.Image, filename: str = ""):
        """显示处理后的图片"""
        self.current_image = image.copy()
        
        # 更新信息标签
        width, height = image.size
        info_text = f"{width} x {height}"
        if filename:
            info_text = f"{filename} - {info_text}"
        self.info_label.config(text=info_text)
        
        # 刷新显示
        self._update_display()
    
    def show_placeholder(self, text: str):
        """显示占位符文本"""
        self.current_image = None
        self.canvas.delete("all")
        
        # 在canvas中心显示文本
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width > 1 and canvas_height > 1:
            self.canvas.create_text(
                canvas_width // 2, canvas_height // 2,
                text=text, font=("Arial", 14), fill="#666666"
            )
        
        self.info_label.config(text="")
    
    def clear(self):
        """清空预览"""
        self.current_image = None
        self.watermarked_image = None
        self.canvas.delete("all")
        self.info_label.config(text="")
        self.status_label.config(text="")
        self._show_empty_state()
    
    def fit_to_window(self):
        """适应窗口大小"""
        self.zoom_var.set("适应窗口")
        self._update_preview_display()
    
    def actual_size(self):
        """实际尺寸显示"""
        self.zoom_var.set("100%")
        self._update_preview_display()
    
    def _on_canvas_configure(self, event):
        """Canvas配置事件"""
        # 当canvas大小改变时重新计算显示
        if self.zoom_var.get() == "适应窗口":
            self._update_preview_display()