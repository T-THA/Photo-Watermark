#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口模块 - 应用程序主界面
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
from typing import List, Optional

# 导入应用程序模块
from config.settings import app_settings
from core.file_handler import FileHandler, ImageInfo
from core.watermark_engine import WatermarkEngine, WatermarkConfig
from gui.components.image_list import ImageListWidget
from gui.components.preview_panel import PreviewPanel
from gui.components.watermark_panel import WatermarkPanel
from gui.components.export_panel import ExportPanel


class MainWindow:
    """主窗口类"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.file_handler = FileHandler()
        self.watermark_engine = WatermarkEngine()
        self.current_image_index = 0
        
        # 设置窗口
        self._setup_window()
        
        # 创建界面
        self._create_menu()
        self._create_toolbar()
        self._create_main_layout()
        
        # 加载设置
        self._load_settings()
        
        # 绑定事件
        self._bind_events()
    
    def _setup_window(self):
        """设置窗口属性"""
        # 获取保存的窗口设置
        width = app_settings.get('window.width', 1200)
        height = app_settings.get('window.height', 800)
        x = app_settings.get('window.x', 100)
        y = app_settings.get('window.y', 100)
        
        # 设置窗口大小和位置
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.minsize(800, 600)
        
        # 设置窗口图标和标题
        self.root.title("WaterMark Pro - 图片水印添加工具")
        
        # 配置样式
        style = ttk.Style()
        style.theme_use('clam')  # 使用现代主题
    
    def _create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="导入图片...", command=self._import_files, accelerator="Ctrl+O")
        file_menu.add_command(label="导入文件夹...", command=self._import_folder, accelerator="Ctrl+Shift+O")
        file_menu.add_separator()
        file_menu.add_command(label="清空列表", command=self._clear_images)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit, accelerator="Ctrl+Q")
        
        # 编辑菜单
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="编辑", menu=edit_menu)
        edit_menu.add_command(label="全选图片", command=self._select_all_images, accelerator="Ctrl+A")
        edit_menu.add_command(label="反选图片", command=self._invert_selection)
        edit_menu.add_separator()
        edit_menu.add_command(label="设置...", command=self._show_settings)
        
        # 视图菜单
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="视图", menu=view_menu)
        view_menu.add_command(label="适应窗口", command=self._fit_to_window)
        view_menu.add_command(label="实际尺寸", command=self._actual_size)
        
        # 工具菜单
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="工具", menu=tools_menu)
        tools_menu.add_command(label="批量处理", command=self._start_batch_process, accelerator="F5")
        tools_menu.add_separator()
        tools_menu.add_command(label="模板管理...", command=self._manage_templates)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self._show_help)
        help_menu.add_command(label="关于", command=self._show_about)
    
    def _create_toolbar(self):
        """创建工具栏"""
        toolbar = ttk.Frame(self.root)
        toolbar.pack(side=tk.TOP, fill=tk.X, padx=5, pady=(5, 0))
        
        # 文件操作按钮
        ttk.Button(toolbar, text="导入文件", command=self._import_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="导入文件夹", command=self._import_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(toolbar, text="清空列表", command=self._clear_images).pack(side=tk.LEFT, padx=(0, 10))
        
        # 分隔符
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # 处理按钮
        self.process_btn = ttk.Button(toolbar, text="开始处理", command=self._start_batch_process, 
                                     style='Accent.TButton')
        self.process_btn.pack(side=tk.LEFT, padx=(10, 5))
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(toolbar, variable=self.progress_var, length=200)
        self.progress_bar.pack(side=tk.RIGHT, padx=(0, 5))
        
        # 状态标签
        self.status_label = ttk.Label(toolbar, text="就绪")
        self.status_label.pack(side=tk.RIGHT, padx=(0, 10))
    
    def _create_main_layout(self):
        """创建主要布局"""
        # 创建主框架
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建左侧面板（图片列表和导出设置）
        left_panel = ttk.Frame(main_frame, width=250)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left_panel.pack_propagate(False)
        
        # 图片列表组件
        list_frame = ttk.LabelFrame(left_panel, text="图片列表", padding=5)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        self.image_list = ImageListWidget(list_frame, self._on_image_selected)
        
        # 导出设置组件
        export_frame = ttk.LabelFrame(left_panel, text="导出设置", padding=5)
        export_frame.pack(fill=tk.X)
        
        self.export_panel = ExportPanel(export_frame)
        
        # 创建中间面板（预览区域）
        center_panel = ttk.Frame(main_frame)
        center_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        preview_frame = ttk.LabelFrame(center_panel, text="预览", padding=5)
        preview_frame.pack(fill=tk.BOTH, expand=True)
        
        self.preview_panel = PreviewPanel(preview_frame)
        
        # 创建右侧面板（水印设置）
        right_panel = ttk.Frame(main_frame, width=300)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        right_panel.pack_propagate(False)
        
        watermark_frame = ttk.LabelFrame(right_panel, text="水印设置", padding=5)
        watermark_frame.pack(fill=tk.BOTH, expand=True)
        
        self.watermark_panel = WatermarkPanel(watermark_frame, self._on_watermark_changed)
    
    def _bind_events(self):
        """绑定事件"""
        # 键盘快捷键
        self.root.bind('<Control-o>', lambda e: self._import_files())
        self.root.bind('<Control-O>', lambda e: self._import_folder())
        self.root.bind('<Control-a>', lambda e: self._select_all_images())
        self.root.bind('<F5>', lambda e: self._start_batch_process())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
        
        # 窗口事件
        self.root.bind('<Configure>', self._on_window_configure)
        
        # 拖放事件
        self._setup_drag_drop()
    
    def _setup_drag_drop(self):
        """设置拖放功能"""
        # 简单的拖放实现
        self.root.bind('<Button-1>', self._on_drag_start)
        self.root.bind('<B1-Motion>', self._on_drag_motion)
        self.root.bind('<ButtonRelease-1>', self._on_drag_end)
    
    def _load_settings(self):
        """加载应用设置"""
        # 加载水印设置
        text = app_settings.get('watermark.text', 'Sample Watermark')
        font_size = app_settings.get('watermark.font_size', 30)
        font_color = app_settings.get('watermark.font_color', 'white')
        position = app_settings.get('watermark.position', 'bottom-right')
        opacity = app_settings.get('watermark.opacity', 80)
        
        # 应用到水印面板
        self.watermark_panel.set_config(WatermarkConfig(
            text=text,
            font_size=font_size,
            font_color=font_color,
            position=position,
            opacity=opacity
        ))
        
        # 加载导出设置
        output_dir = app_settings.get('paths.last_output_dir', '')
        if output_dir:
            self.export_panel.set_output_directory(output_dir)
    
    def _save_settings(self):
        """保存应用设置"""
        # 保存窗口位置和大小
        geometry = self.root.geometry()
        parts = geometry.split('+')
        size_parts = parts[0].split('x')
        
        app_settings.set('window.width', int(size_parts[0]))
        app_settings.set('window.height', int(size_parts[1]))
        if len(parts) >= 3:
            app_settings.set('window.x', int(parts[1]))
            app_settings.set('window.y', int(parts[2]))
        
        # 保存水印设置
        config = self.watermark_panel.get_config()
        app_settings.set('watermark.text', config.text)
        app_settings.set('watermark.font_size', config.font_size)
        app_settings.set('watermark.font_color', config.font_color)
        app_settings.set('watermark.position', config.position)
        app_settings.set('watermark.opacity', config.opacity)
        
        # 保存导出设置
        output_dir = self.export_panel.get_output_directory()
        if output_dir:
            app_settings.set('paths.last_output_dir', output_dir)
    
    # 事件处理方法
    def _on_window_configure(self, event):
        """窗口配置改变事件"""
        if event.widget == self.root:
            self._save_settings()
    
    def _on_image_selected(self, index: int):
        """图片选择事件"""
        self.current_image_index = index
        self._update_preview()
    
    def _on_watermark_changed(self):
        """水印设置改变事件"""
        self._update_preview()
    
    def _on_drag_start(self, event):
        """拖拽开始"""
        pass
    
    def _on_drag_motion(self, event):
        """拖拽移动"""
        pass
    
    def _on_drag_end(self, event):
        """拖拽结束"""
        pass
    
    # 菜单和工具栏命令
    def _import_files(self):
        """导入文件"""
        filetypes = [
            ("图片文件", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
            ("JPEG文件", "*.jpg *.jpeg"),
            ("PNG文件", "*.png"),
            ("所有文件", "*.*")
        ]
        
        files = filedialog.askopenfilenames(
            title="选择图片文件",
            filetypes=filetypes,
            initialdir=app_settings.get('paths.last_input_dir', '')
        )
        
        if files:
            # 更新最后访问的目录
            last_dir = os.path.dirname(files[0])
            app_settings.set('paths.last_input_dir', last_dir)
            
            # 添加图片到列表
            added_images = self.file_handler.add_images(list(files))
            self.image_list.add_images(added_images)
            
            # 更新状态
            total_count = len(self.file_handler.get_image_list())
            self.status_label.config(text=f"已导入 {len(added_images)} 张图片，共 {total_count} 张")
            
            # 选择第一张图片
            if added_images and self.current_image_index == 0:
                self.image_list.select_item(0)
    
    def _import_folder(self):
        """导入文件夹"""
        folder = filedialog.askdirectory(
            title="选择图片文件夹",
            initialdir=app_settings.get('paths.last_input_dir', '')
        )
        
        if folder:
            # 更新最后访问的目录
            app_settings.set('paths.last_input_dir', folder)
            
            # 扫描文件夹
            image_files = self.file_handler.scan_directory(folder, recursive=True)
            
            if image_files:
                # 添加图片到列表
                added_images = self.file_handler.add_images(image_files)
                self.image_list.add_images(added_images)
                
                # 更新状态
                total_count = len(self.file_handler.get_image_list())
                self.status_label.config(text=f"从文件夹导入 {len(added_images)} 张图片，共 {total_count} 张")
                
                # 选择第一张图片
                if added_images and self.current_image_index == 0:
                    self.image_list.select_item(0)
            else:
                messagebox.showinfo("提示", "所选文件夹中没有找到支持的图片文件")
    
    def _clear_images(self):
        """清空图片列表"""
        if self.file_handler.get_image_list():
            result = messagebox.askyesno("确认", "确定要清空图片列表吗？")
            if result:
                self.file_handler.clear_images()
                self.image_list.clear()
                self.preview_panel.clear()
                self.current_image_index = 0
                self.status_label.config(text="已清空图片列表")
    
    def _select_all_images(self):
        """全选图片"""
        self.image_list.select_all()
    
    def _invert_selection(self):
        """反选图片"""
        self.image_list.invert_selection()
    
    def _fit_to_window(self):
        """适应窗口"""
        self.preview_panel.fit_to_window()
    
    def _actual_size(self):
        """实际尺寸"""
        self.preview_panel.actual_size()
    
    def _start_batch_process(self):
        """开始批量处理"""
        # 检查是否有图片
        image_list = self.file_handler.get_image_list()
        if not image_list:
            messagebox.showwarning("警告", "请先导入图片文件")
            return
        
        # 检查输出目录
        output_dir = self.export_panel.get_output_directory()
        if not output_dir:
            messagebox.showwarning("警告", "请设置输出目录")
            return
        
        # 开始处理
        self._process_images()
    
    def _process_images(self):
        """处理图片"""
        # 这里将在后续实现具体的批量处理逻辑
        messagebox.showinfo("提示", "批量处理功能将在下一阶段实现")
    
    def _update_preview(self):
        """更新预览"""
        image_list = self.file_handler.get_image_list()
        if not image_list or self.current_image_index >= len(image_list):
            self.preview_panel.clear()
            return
        
        current_image = image_list[self.current_image_index]
        config = self.watermark_panel.get_config()
        
        # 这里将在后续实现预览更新逻辑
        self.preview_panel.show_placeholder(current_image.filename)
    
    # 对话框方法
    def _show_settings(self):
        """显示设置对话框"""
        messagebox.showinfo("设置", "设置对话框将在后续版本实现")
    
    def _manage_templates(self):
        """管理模板"""
        messagebox.showinfo("模板管理", "模板管理功能将在后续版本实现")
    
    def _show_help(self):
        """显示帮助"""
        help_text = """WaterMark Pro - 图片水印添加工具

基本操作：
1. 导入图片：使用"文件"菜单或拖拽图片到程序窗口
2. 设置水印：在右侧面板设置水印文本、样式和位置
3. 预览效果：在中间预览区域查看水印效果
4. 导出图片：设置输出目录后点击"开始处理"

快捷键：
Ctrl+O: 导入文件
Ctrl+Shift+O: 导入文件夹
Ctrl+A: 全选图片
F5: 开始处理
"""
        messagebox.showinfo("使用说明", help_text)
    
    def _show_about(self):
        """显示关于"""
        about_text = """WaterMark Pro v2.0.0

图片水印添加工具 - GUI版本

开发：AI4SE Team
技术栈：Python + tkinter
"""
        messagebox.showinfo("关于", about_text)