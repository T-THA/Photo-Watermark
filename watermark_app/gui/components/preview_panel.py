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
        # base image used for preview (resized copy of current_image so original and watermarked are same scale)
        self.preview_base_image: Optional[Image.Image] = None
        self.display_image: Optional[ImageTk.PhotoImage] = None
        self.zoom_factor = 1.0
        self.max_size = (600, 400)  # 预览区域最大尺寸
        self.comparison_mode = False
        
        # 水印引擎
        self.watermark_engine = WatermarkEngine()
        self.watermark_update_callback: Optional[Callable] = None
        
        # 预览模式 -> 改为是否显示水印
        self.show_watermark_var = tk.BooleanVar(value=True)
        
        self._create_widgets()
    
    def _create_widgets(self):
        """创建组件"""
        # 创建主框架
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建控制栏
        control_frame = ttk.Frame(self.main_frame)
        control_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 预览显示水印开关（替换原来的原图/水印/对比选项）
        mode_frame = ttk.LabelFrame(control_frame, text="预览选项", padding=5)
        mode_frame.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Checkbutton(mode_frame, text="显示水印", variable=self.show_watermark_var,
                       command=self._on_show_watermark_changed).pack(side=tk.LEFT)
        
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
        
        self.v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=self.v_scrollbar.set, xscrollcommand=self.h_scrollbar.set)
        
        # 布局
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        
        # 绑定事件
        self.canvas.bind('<Button-1>', self._on_canvas_click)
        self.canvas.bind('<B1-Motion>', self._on_canvas_drag)
        self.canvas.bind('<MouseWheel>', self._on_mouse_wheel)
        self.canvas.bind('<Configure>', self._on_canvas_configure)
        self.canvas.bind('<ButtonRelease-1>', self._on_canvas_release)
        
        # 显示默认状态
        self._show_empty_state()
    
    def set_watermark_update_callback(self, callback: Callable):
        """设置水印更新回调函数。回调应触发 preview_panel.update_watermark_preview(config) 在主线程中。"""
        self.watermark_update_callback = callback
    
    def show_image_info(self, image_info: ImageInfo):
        """显示图片信息并加载预览"""
        try:
            self.current_image_info = image_info
            # 加载原图
            self.current_image = Image.open(image_info.path)
            # 生成用于预览的基准图（确保原图与水印使用相同缩放）
            self.preview_base_image = self._create_preview_size_image()
            
            # 更新信息标签
            width, height = self.current_image.size
            # image_info.size is (width, height); use file_size for byte size
            size_str = self._format_file_size(image_info.file_size)
            self.info_label.config(text=f"{image_info.filename} - {width}×{height} - {size_str}")
            
            # 根据当前模式更新显示
            self._update_preview_display()
            
        except Exception as e:
            print(f"加载图片失败: {e}")
            self.show_placeholder("加载失败")
    
    def update_watermark_preview(self, watermark_settings):
        """更新水印预览 - 异步处理。接收来自主窗口的WatermarkConfig实例"""
        if not self.current_image:
            return
        # clear transient drag state so a fresh preset/config is applied cleanly
        for attr in ['_dragging_watermark', '_drag_start_canvas_pos', '_drag_orig_disp_pos', '_drag_scale', '_drag_preview_cfg', '_drag_text_size', '_drag_start_offsets', '_drag_img_canvas_origin', '_pending_drag_offsets']:
            if hasattr(self, attr):
                try:
                    delattr(self, attr)
                except Exception:
                    # best-effort removal; ignore if unable
                    pass
        import copy
        # keep an immutable reference to the source config (do not rely on caller to keep object stable)
        # store a shallow copy as canonical last settings
        self._last_watermark_settings = copy.copy(watermark_settings)
        # prepare scaled config for preview image so offsets and font size match preview scale
        preview_image = self.preview_base_image if self.preview_base_image is not None else self._create_preview_size_image()
        scale_preview = 1.0
        try:
            scale_preview = float(preview_image.size[0]) / float(self.current_image.size[0])
        except Exception:
            scale_preview = 1.0
        # use deepcopy to ensure preview config is independent from external config
        try:
            self._last_watermark_settings_preview = copy.deepcopy(self._last_watermark_settings)
        except Exception:
            self._last_watermark_settings_preview = copy.copy(self._last_watermark_settings)
        # scale font size and offsets for preview
        try:
            self._last_watermark_settings_preview.font_size = max(1, round(watermark_settings.font_size * scale_preview))
            self._last_watermark_settings_preview.x_offset = round(watermark_settings.x_offset * scale_preview)
            self._last_watermark_settings_preview.y_offset = round(watermark_settings.y_offset * scale_preview)
        except Exception:
            pass
        
        self.status_label.config(text="生成预览中...")
 
        # Immediately update overlay handles so preset changes snap instantly
        try:
            # remove old handles
            self.canvas.delete("watermark_box")
            self.canvas.delete("watermark_handles")
            # draw handles using preview-scaled settings if available (avoid using stale original-scale offsets)
            preview_cfg = getattr(self, '_last_watermark_settings_preview', None)
            draw_cfg = preview_cfg if preview_cfg is not None else getattr(self, '_last_watermark_settings', None)
            if draw_cfg and self.show_watermark_var.get():
                self._draw_watermark_handles(draw_cfg)
        except Exception:
            pass

        # 在后台线程中生成水印预览
        def generate_preview():
            try:
                preview_image = self.preview_base_image if self.preview_base_image is not None else self._create_preview_size_image()
                # Use scaled preview config when rendering preview
                cfg_preview = getattr(self, '_last_watermark_settings_preview', watermark_settings)
                watermarked = self.watermark_engine.create_watermark(preview_image, cfg_preview)
                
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
        
        # 根据当前预览选项更新显示
        self._update_preview_display()
        
        # 清空状态标签
        self.parent.after(2000, lambda: self.status_label.config(text=""))
    
    def _on_show_watermark_changed(self):
        """显示水印开关改变事件"""
        # 如果打开显示水印且已经加载图片，直接触发回调（由主窗口传入，调用update_watermark_preview）
        if self.show_watermark_var.get():
            if self.watermark_update_callback:
                try:
                    self.watermark_update_callback()
                except Exception:
                    # 回退到内部更新（如果没有回调，PreviewPanel 也能自己调用watermark engine，但主窗口更适合提供设置）
                    pass
        else:
            # 清除已生成的水印结果
            self.watermarked_image = None
            self._update_preview_display()
    
    def _on_preview_mode_changed(self):
        """兼容旧名的方法（保持不破坏外部调用）"""
        self._update_preview_display()
    
    def _update_preview_display(self):
        """根据当前选项更新预览显示"""
        # determine which image to display
        to_display = None
        title = ""
        if self.show_watermark_var.get() and self.watermarked_image:
            to_display = self.watermarked_image
            title = "水印效果"
        elif self.preview_base_image:
            to_display = self.preview_base_image
            title = "原图"
        elif self.current_image:
            to_display = self.current_image
            title = "原图"

        if to_display:
            # show image then draw watermark handles if applicable
            self._show_single_image(to_display, title)
            # remove old handles
            self.canvas.delete("watermark_box")
            self.canvas.delete("watermark_handles")
            # draw handles using preview-scaled settings if available (prefer preview copy)
            preview_cfg = getattr(self, '_last_watermark_settings_preview', None)
            draw_cfg = preview_cfg if preview_cfg is not None else getattr(self, '_last_watermark_settings', None)
            if draw_cfg and self.show_watermark_var.get():
                self._draw_watermark_handles(draw_cfg)
        else:
            self._show_empty_state()
    
    def refresh_preview(self):
        """刷新预览"""
        if self.show_watermark_var.get() and self.watermark_update_callback:
            self.watermark_update_callback()
        else:
            self._update_preview_display()
    
    def _format_file_size(self, size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes < 1024:
            return f"{size_bytes}B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f}KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f}MB"
    
    def _calculate_comparison_size(self, image: Image.Image, max_width: int, max_height: int) -> tuple:
        """计算对比模式下的图片尺寸（保留以防未来需要）"""
        original_width, original_height = image.size
        
        # 计算缩放比例
        scale_x = max_width / original_width
        scale_y = max_height / original_height
        scale = min(scale_x, scale_y, 1.0)  # 不超过原尺寸
        
        return (int(original_width * scale), int(original_height * scale))
    
    def _show_single_image(self, image: Image.Image, title: str = ""):
        """显示单张图片"""
        # 保存当前视图比例（scroll fractions）以在重绘后恢复
        try:
            cur_x = self.canvas.xview()[0]
            cur_y = self.canvas.yview()[0]
        except Exception:
            cur_x = 0.0
            cur_y = 0.0

        # 检查重绘前内容是否完全适配到canvas（即居中显示）
        try:
            old_bbox = self.canvas.bbox('all')
            if old_bbox:
                ominx, ominy, omaxx, omaxy = old_bbox
                old_content_w = omaxx - ominx
                old_content_h = omaxy - ominy
                old_canvas_w = self.canvas.winfo_width()
                old_canvas_h = self.canvas.winfo_height()
                was_centered = not (old_content_w > old_canvas_w or old_content_h > old_canvas_h)
            else:
                was_centered = False
        except Exception:
            was_centered = False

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
        
        # 在canvas上显示 - 将图片放置在一个 content 区域内，其 origin 固定为 (0,0)
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        # content size should be at least canvas size so scrollregion coordinates are stable
        content_w = max(display_size[0], canvas_width)
        content_h = max(display_size[1], canvas_height)

        # 计算图片在 content 内的居中位置（相对于 content 原点）
        img_x = (content_w - display_size[0]) // 2
        img_y = (content_h - display_size[1]) // 2

        # 添加背景方格图案（用于显示透明度效果），位置基于 content 原点
        self._draw_transparency_background(img_x, img_y, display_size[0], display_size[1])

        # 显示图片（在 content 坐标系内），image 的位置稳定且与 scrollregion 对齐
        self.canvas.create_image(img_x, img_y, anchor=tk.NW, image=self.display_image, tags="main_image")

        # 添加标题
        if title:
            self.canvas.create_text(canvas_width // 2, 10, text=title, 
                                   font=("Arial", 12, "bold"), fill="black", tags="title")
        
        # 更新滚动区域：确保 scrollregion 至少覆盖 canvas 大小，
        # 这样当图片较小时，滚动区域不会变小导致点击滚动条把视图重置到左上角
        try:
            canvas_w = self.canvas.winfo_width()
            canvas_h = self.canvas.winfo_height()
            content_w = max(display_size[0], canvas_w)
            content_h = max(display_size[1], canvas_h)
            # 设置从 (0,0) 到内容区域
            self.canvas.configure(scrollregion=(0, 0, content_w, content_h))

            # enable/disable scrollbars so clicks won't move view when content fits
            try:
                if display_size[0] <= canvas_w:
                    self.h_scrollbar.config(state='disabled')
                else:
                    self.h_scrollbar.config(state='normal')

                if display_size[1] <= canvas_h:
                    self.v_scrollbar.config(state='disabled')
                else:
                    self.v_scrollbar.config(state='normal')
            except Exception:
                pass

            # 如果内容大于canvas，恢复之前的视图fraction；否则保持居中（image 已按中心放置）
            if display_size[0] > canvas_w or display_size[1] > canvas_h:
                try:
                    # 如果之前是居中的（内容fit于canvas），在放大后保持居中 -> 将视图移动到中间（0.5）
                    if was_centered:
                        if display_size[0] > canvas_w:
                            # move so that image center aligns with canvas center
                            # compute scrollable width and set fraction accordingly
                            scroll_w = max(1, content_w - canvas_w)
                            img_center = img_x + display_size[0] / 2.0
                            target_vx = (img_center - canvas_w / 2.0) / scroll_w
                            self.canvas.xview_moveto(min(max(target_vx, 0.0), 1.0))
                        if display_size[1] > canvas_h:
                            scroll_h = max(1, content_h - canvas_h)
                            img_center_y = img_y + display_size[1] / 2.0
                            target_vy = (img_center_y - canvas_h / 2.0) / scroll_h
                            self.canvas.yview_moveto(min(max(target_vy, 0.0), 1.0))
                    else:
                        # 否则恢复之前的视图fraction以保持视口位置
                        self.canvas.xview_moveto(cur_x)
                        self.canvas.yview_moveto(cur_y)
                except Exception:
                    pass
        except Exception:
            pass
    
    def _calculate_display_size(self, image: Image.Image = None):
        """计算显示尺寸"""
        if image is None:
            image = self.current_image
            
        if not image:
            return (0, 0)

        # 如果存在 preview_base_image，则在显示原图或水印预览时使用 preview_base_image 的尺寸
        if self.preview_base_image is not None and image in (self.current_image, self.watermarked_image, self.preview_base_image):
            original_width, original_height = self.preview_base_image.size
        else:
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
        """更新显示（对外可能调用）"""
        self._update_preview_display()
    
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
    
    def _draw_watermark_handles(self, config):
        """在canvas上根据 config 绘制水印边框和角点（display coordinates）"""
        try:
            # prefer preview-scaled config for bbox if available
            cfg_for_bbox = getattr(self, '_last_watermark_settings_preview', config)
            bbox = self._get_watermark_bbox(cfg_for_bbox)
            if not bbox:
                return
            # bbox returned are coords relative to image top-left (image-space)
            img_rel_x, img_rel_y, w, h = bbox
            # find image canvas position and display scale
            items = self.canvas.find_withtag('main_image')
            img_canvas_x = 0
            img_canvas_y = 0
            scale, left, top, disp = self._get_display_transform()
            if items:
                try:
                    ibbox = self.canvas.bbox(items[0])
                    if ibbox:
                        img_canvas_x, img_canvas_y = ibbox[0], ibbox[1]
                except Exception:
                    img_canvas_x, img_canvas_y = 0, 0

            # convert image-space rel coords to display pixels
            disp_rel_x = float(img_rel_x * scale)
            disp_rel_y = float(img_rel_y * scale)
            disp_w = float(w * scale)
            disp_h = float(h * scale)

            x = float(img_canvas_x + disp_rel_x)
            y = float(img_canvas_y + disp_rel_y)
            # rectangle (canvas expects numbers; use int for coordinates)
            self.canvas.create_rectangle(int(x), int(y), int(x + disp_w), int(y + disp_h), outline="#0078D7", width=2, tags="watermark_box")
            # corner handles (small filled circles)
            r = max(4, int(min(disp_w, disp_h) * 0.06))
            corners = [(x, y), (x + disp_w, y), (x, y + disp_h), (x + disp_w, y + disp_h)]
            for cx, cy in corners:
                self.canvas.create_oval(int(cx - r), int(cy - r), int(cx + r), int(cy + r), fill="#0078D7", outline="", tags="watermark_handles")
        except Exception as e:
            print(f"绘制水印框失败: {e}")
    
    def show_comparison(self, original_image: Image.Image, processed_image: Image.Image, filename: str = ""):
        """显示原图和处理后图片的对比（保留接口）"""
        # 兼容旧接口，生成对比视图
        # 调整为默认显示处理后图片在可用时
        if processed_image:
            self._show_single_image(processed_image, filename)
        elif original_image:
            self._show_single_image(original_image, filename)
        
        width, height = original_image.size if original_image else (0, 0)
        info_text = f"{filename} - {width} x {height} - 对比模式"
        self.info_label.config(text=info_text)
    
    def toggle_comparison_mode(self):
        """切换对比模式（占位，保留接口）"""
        pass
    
    def get_mouse_position_on_image(self, event):
        """获取鼠标在图片上的位置"""
        # 将canvas坐标转换为图片坐标（返回 image-space 坐标）
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)

        # 找到图片在canvas上的位置
        items = self.canvas.find_overlapping(canvas_x, canvas_y, canvas_x, canvas_y)
        for item in items:
            if "main_image" in self.canvas.gettags(item):
                # 计算相对于图片在canvas上的显示坐标（display pixels）
                bbox = self.canvas.bbox(item)
                if bbox and self.preview_base_image:
                    disp_x = float(canvas_x - bbox[0])
                    disp_y = float(canvas_y - bbox[1])
                    # determine actual displayed size from canvas bbox (accounts for zoom and scrolling)
                    disp_w = float(bbox[2] - bbox[0])
                    disp_h = float(bbox[3] - bbox[1])
                    img_w, img_h = self.preview_base_image.size
                    # compute scale from displayed width to image width
                    scale = (disp_w / float(img_w)) if img_w else 1.0
                    if not scale:
                        return None
                    # 将 display-space 转换为 image-space (float)
                    img_x = disp_x / scale
                    img_y = disp_y / scale
                    return (float(img_x), float(img_y))

        return None
    
    def _on_canvas_click(self, event):
        """Canvas点击事件"""
        self.canvas.focus_set()
        # Prepare for panning by scan_mark; only used if not starting watermark drag
        self._panning = False
        
        # 获取鼠标在图片上的位置
        pos = self.get_mouse_position_on_image(event)
        if pos:
            print(f"点击位置: {pos}")  # 用于调试，后续可用于颜色取样等功能
        
        # 检测是否点击在水印区域以开始拖拽水印
        self._dragging_watermark = False
        try:
            if self.show_watermark_var.get() and hasattr(self, '_last_watermark_settings') and self._last_watermark_settings and pos and self.preview_base_image:
                # 检测点击是否在水印框（display-relative coords)
                bbox = self._get_watermark_bbox(self._last_watermark_settings_preview)
                if bbox:
                    bx, by, bw, bh = bbox
                    if bx <= pos[0] <= bx + bw and by <= pos[1] <= by + bh:
                        # 开始拖拽水印 - store display-space origins so mouse movement maps 1:1
                        preview_cfg = getattr(self, '_last_watermark_settings_preview', self._last_watermark_settings)
                        img_w, img_h = self.preview_base_image.size
                        text_w, text_h = self.watermark_engine.get_text_size(preview_cfg.text, preview_cfg)
                        # original watermark image-space top-left
                        orig_x, orig_y = self.watermark_engine._calculate_position((img_w, img_h), (text_w, text_h), preview_cfg.position, preview_cfg.x_offset, preview_cfg.y_offset)
                        # get display transform (uses actual canvas bbox)
                        scale, left, top, disp = self._get_display_transform()
                        # orig display coords relative to image top-left
                        orig_disp_x = float(orig_x * scale)
                        orig_disp_y = float(orig_y * scale)
                        # store start canvas mouse pos
                        canvas_x = float(self.canvas.canvasx(event.x))
                        canvas_y = float(self.canvas.canvasy(event.y))
                        self._drag_start_canvas_pos = (canvas_x, canvas_y)
                        self._drag_orig_disp_pos = (orig_disp_x, orig_disp_y)
                        self._drag_scale = float(scale)
                        self._drag_preview_cfg = preview_cfg
                        self._drag_text_size = (float(text_w), float(text_h))
                        self._drag_start_offsets = (int(preview_cfg.x_offset), int(preview_cfg.y_offset))
                        # store image canvas origin for converting canvas coords to image-relative display coords
                        items = self.canvas.find_withtag('main_image')
                        img_canvas_x, img_canvas_y = (0.0, 0.0)
                        if items:
                            try:
                                ibbox = self.canvas.bbox(items[0])
                                if ibbox:
                                    img_canvas_x, img_canvas_y = float(ibbox[0]), float(ibbox[1])
                            except Exception:
                                pass
                        self._drag_img_canvas_origin = (img_canvas_x, img_canvas_y)
                        self._dragging_watermark = True
                        return
            # 如果没有点击到水印，则进入平移模式
            # 记录用于基于像素的平移起点和当前视图（fraction）以便稳定平移
            try:
                # only enable panning if content is larger than canvas
                bbox = self.canvas.bbox('all')
                if bbox:
                    minx, miny, maxx, maxy = bbox
                    content_w = maxx - minx
                    content_h = maxy - miny
                    canvas_w = self.canvas.winfo_width()
                    canvas_h = self.canvas.winfo_height()
                    if content_w > canvas_w or content_h > canvas_h:
                        # store pan start using canvas.scan_mark for robust dragging behavior
                        try:
                            # scan_mark expects widget coords
                            self.canvas.scan_mark(event.x, event.y)
                        except Exception:
                            pass
                        self._panning = True
                    else:
                        self._panning = False
                else:
                    self._panning = False
            except Exception:
                self._panning = False
        except Exception as e:
            print(f"检测水印点击失败: {e}")
    
    def _on_canvas_drag(self, event):
        """Canvas拖拽事件 - 改进的拖拽体验"""
        if hasattr(self, '_dragging_watermark') and self._dragging_watermark:
            # 拖拽水印：计算新的位置并通过回调传递像素偏移
            try:
                # Use display-space dragging for 1:1 mouse->handle movement
                canvas_x = float(self.canvas.canvasx(event.x))
                canvas_y = float(self.canvas.canvasy(event.y))
                start_cx, start_cy = getattr(self, '_drag_start_canvas_pos', (canvas_x, canvas_y))
                dx_disp = canvas_x - start_cx
                dy_disp = canvas_y - start_cy

                # new display top-left
                orig_disp_x, orig_disp_y = getattr(self, '_drag_orig_disp_pos', (0.0, 0.0))
                new_disp_x = orig_disp_x + dx_disp
                new_disp_y = orig_disp_y + dy_disp

                # convert display to image-space using stored scale
                scale = float(getattr(self, '_drag_scale', 1.0))
                if not scale:
                    return
                new_img_x = float(new_disp_x) / scale
                new_img_y = float(new_disp_y) / scale

                # clamp within preview image bounds
                img_w, img_h = self.preview_base_image.size
                text_w, text_h = self._drag_text_size
                new_img_x = max(0.0, min(new_img_x, float(img_w - text_w)))
                new_img_y = max(0.0, min(new_img_y, float(img_h - text_h)))

                # compute new offsets for preview (preview image-space)
                preview_img_size = (self.preview_base_image.size[0], self.preview_base_image.size[1])
                new_x_off_preview, new_y_off_preview = self._compute_offsets_from_new_pos(self._last_watermark_settings_preview.position, preview_img_size, (text_w, text_h), new_img_x, new_img_y)
                # store preview offsets (keep as ints for engine)
                self._last_watermark_settings_preview.x_offset = int(round(new_x_off_preview))
                self._last_watermark_settings_preview.y_offset = int(round(new_y_off_preview))
                # redraw watermark handles only for smooth interactive feedback (avoid regenerating image)
                try:
                    self.canvas.delete("watermark_box")
                    self.canvas.delete("watermark_handles")
                    self._draw_watermark_handles(self._last_watermark_settings_preview)
                except Exception as e:
                    print(f"拖拽时更新边框失败: {e}")

                # compute original (full-size) offsets to notify external callback on release
                try:
                    scale_preview = 1.0
                    if self.current_image and self.preview_base_image:
                        scale_preview = float(self.preview_base_image.size[0]) / float(self.current_image.size[0])
                    orig_x_off = int(round(new_x_off_preview / scale_preview)) if scale_preview else int(round(new_x_off_preview))
                    orig_y_off = int(round(new_y_off_preview / scale_preview)) if scale_preview else int(round(new_y_off_preview))
                except Exception:
                    orig_x_off, orig_y_off = int(round(new_x_off_preview)), int(round(new_y_off_preview))
                self._pending_drag_offsets = (orig_x_off, orig_y_off)
            except Exception as e:
                print(f"拖拽处理中失败: {e}")
            return
        # else perform panning if enabled (implement stable pixel -> fraction mapping)
        if getattr(self, '_panning', False):
            try:
                # use canvas.scan_dragto for smooth/platform-consistent panning
                # scan_dragto expects canvas coordinates
                self.canvas.scan_dragto(event.x, event.y, gain=1)
            except Exception:
                pass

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
        """显示图片（通过路径）"""
        try:
            # 加载图片
            self.current_image = Image.open(image_path)
            self.preview_base_image = self._create_preview_size_image()
            
            # 更新信息标签
            width, height = self.current_image.size
            self.info_label.config(text=f"{width} x {height}")
            
            # 刷新显示
            self._update_display()
            
        except Exception as e:
            print(f"加载图片失败: {e}")
            self.show_placeholder("加载失败")
    
    def show_processed_image(self, image: Image.Image, filename: str = ""):
        """直接显示处理后的图片（用于从外部传入已处理的图片）"""
        self.current_image = image.copy()
        # regenerate preview base image to match this current image
        self.preview_base_image = self._create_preview_size_image()
        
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
        self.preview_base_image = None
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
    
    def set_drag_callback(self, callback: Callable[[int, int], None]):
        """设置水印拖拽回调：回调接收 (x_offset, y_offset) 以像素为单位。"""
        self._drag_callback = callback

    # helper to compute watermark bbox given config
    def _get_watermark_bbox(self, config) -> Optional[tuple]:
        """返回基于 preview_base_image 的水印 bbox (x, y, w, h) 或 None"""
        if not self.preview_base_image or not config or not getattr(config, 'text', None):
            return None
        try:
            # 文字尺寸（基于config）
            text_w, text_h = self.watermark_engine.get_text_size(config.text, config)
            # 计算位置（使用内部方法） -> 返回 image-space 坐标 (no scaling)
            img_x, img_y = self.watermark_engine._calculate_position(self.preview_base_image.size, (text_w, text_h),
                                                                     config.position, config.x_offset, config.y_offset)
            # 返回相对于 image 左上角的 image-space bbox（用于 hit-test 和拖拽计算），使用浮点保持精度
            return (float(img_x), float(img_y), float(text_w), float(text_h))
        except Exception:
            return None

    def _compute_offsets_from_new_pos(self, position, img_size, text_size, new_x, new_y):
        """根据预设位置和目标坐标计算新的 x_offset, y_offset"""
        img_w, img_h = img_size
        text_w, text_h = text_size

        # Determine anchor (base) position for the preset (image-space)
        if position == "top-left":
            anchor_x, anchor_y = 0, 0
            h_align = 'left'; v_align = 'top'
        elif position == "top-center":
            anchor_x, anchor_y = (img_w - text_w) // 2, 0
            h_align = 'center'; v_align = 'top'
        elif position == "top-right":
            anchor_x, anchor_y = img_w - text_w, 0
            h_align = 'right'; v_align = 'top'
        elif position == "center-left":
            anchor_x, anchor_y = 0, (img_h - text_h) // 2
            h_align = 'left'; v_align = 'center'
        elif position == "center":
            anchor_x, anchor_y = (img_w - text_w) // 2, (img_h - text_h) // 2
            h_align = 'center'; v_align = 'center'
        elif position == "center-right":
            anchor_x, anchor_y = img_w - text_w, (img_h - text_h) // 2
            h_align = 'right'; v_align = 'center'
        elif position == "bottom-left":
            anchor_x, anchor_y = 0, img_h - text_h
            h_align = 'left'; v_align = 'bottom'
        elif position == "bottom-center":
            anchor_x, anchor_y = (img_w - text_w) // 2, img_h - text_h
            h_align = 'center'; v_align = 'bottom'
        else:  # bottom-right
            anchor_x, anchor_y = img_w - text_w, img_h - text_h
            h_align = 'right'; v_align = 'bottom'

        # Compute offsets relative to anchor, respecting previous semantics:
        # - For left/center horizontal anchors, x_offset = new_x - anchor_x
        # - For right anchors, x_offset = anchor_x - new_x (so offset behaves as margin from right)
        if h_align == 'right':
            x_off = int(anchor_x - new_x)
        else:
            x_off = int(new_x - anchor_x)

        # Vertical: for bottom anchors treat offset as margin from bottom
        if v_align == 'bottom':
            y_off = int(anchor_y - new_y)
        else:
            y_off = int(new_y - anchor_y)

        return x_off, y_off

    def _on_canvas_release(self, event):
        """鼠标释放事件，结束水印拖拽"""
        if hasattr(self, '_dragging_watermark') and self._dragging_watermark:
            self._dragging_watermark = False
            # if external drag callback is set, notify with final offsets
            if hasattr(self, '_pending_drag_offsets') and self._pending_drag_offsets:
                try:
                    if hasattr(self, '_drag_callback') and self._drag_callback:
                        self._drag_callback(*self._pending_drag_offsets)
                except Exception as e:
                    print(f"调用外部拖拽回调失败: {e}")
                finally:
                    self._pending_drag_offsets = None

    def _get_display_transform(self):
        """返回 (scale, left, top, disp_size) 用于将image-space坐标转换为display坐标（disp = left + x*scale）"""
        if not self.preview_base_image:
            return (1.0, 0, 0, (0, 0))
        img_w, img_h = self.preview_base_image.size
        disp_w, disp_h = self._calculate_display_size(self.preview_base_image)
        # prefer actual canvas bbox of the image (accounts for scrolling and centering)
        items = self.canvas.find_withtag('main_image')
        if items:
            try:
                ibbox = self.canvas.bbox(items[0])
                if ibbox:
                    left, top = ibbox[0], ibbox[1]
                else:
                    # fallback to center
                    canvas_w = max(self.canvas.winfo_width(), 1)
                    canvas_h = max(self.canvas.winfo_height(), 1)
                    left = max(0, (canvas_w - disp_w) // 2)
                    top = max(0, (canvas_h - disp_h) // 2)
            except Exception:
                canvas_w = max(self.canvas.winfo_width(), 1)
                canvas_h = max(self.canvas.winfo_height(), 1)
                left = max(0, (canvas_w - disp_w) // 2)
                top = max(0, (canvas_h - disp_h) // 2)
        else:
            canvas_w = max(self.canvas.winfo_width(), 1)
            canvas_h = max(self.canvas.winfo_height(), 1)
            left = max(0, (canvas_w - disp_w) // 2)
            top = max(0, (canvas_h - disp_h) // 2)

        scale = (disp_w / img_w) if img_w else 1.0
        return (scale, left, top, (disp_w, disp_h))