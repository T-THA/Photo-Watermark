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
from core.file_handler import FileHandler, ImageInfo
from core.watermark_engine import WatermarkEngine, WatermarkConfig
from gui.components.image_list import ImageListWidget
from gui.components.preview_panel import PreviewPanel
from gui.components.watermark_panel import WatermarkPanel
from gui.components.export_panel import ExportPanel


class MainWindow:
    """主窗口类"""
    
    def __init__(self, root: tk.Tk, config_manager):
        self.root = root
        self.config_manager = config_manager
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
        app_config = self.config_manager.get_config()
        width = getattr(app_config, "window_width", 1200)
        height = getattr(app_config, "window_height", 800)
        x = getattr(app_config, "window_x", 100)
        y = getattr(app_config, "window_y", 100)
        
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
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 左侧采用垂直分割，图片列表和导出设置各占一半
        left_panel = ttk.Frame(main_frame, width=250)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left_panel.pack_propagate(False)

        # 使用PanedWindow实现1:1分割
        left_split = ttk.PanedWindow(left_panel, orient=tk.VERTICAL)
        left_split.pack(fill=tk.BOTH, expand=True)

        # 图片列表组件
        list_frame = ttk.LabelFrame(left_split, text="图片列表", padding=5)
        left_split.add(list_frame, weight=1)
        self.image_list = ImageListWidget(list_frame, self._on_image_selected)

        # 导出设置组件
        export_frame = ttk.LabelFrame(left_split, text="导出设置", padding=5)
        left_split.add(export_frame, weight=1)
        self.export_panel = ExportPanel(export_frame)

        # 中间面板（预览区域）
        center_panel = ttk.Frame(main_frame)
        center_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        preview_frame = ttk.LabelFrame(center_panel, text="预览", padding=5)
        preview_frame.pack(fill=tk.BOTH, expand=True)
        self.preview_panel = PreviewPanel(preview_frame)

        # 右侧（水印设置）
        right_panel = ttk.Frame(main_frame, width=300)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        right_panel.pack_propagate(False)
        watermark_frame = ttk.LabelFrame(right_panel, text="水印设置", padding=5)
        watermark_frame.pack(fill=tk.BOTH, expand=True)
        # pass config_manager so watermark panel can manage presets
        self.watermark_panel = WatermarkPanel(watermark_frame, self._on_watermark_changed, self.config_manager)

        # 连接预览回调，使得水印设置变化可以触发预览更新（实时预览）
        self.preview_panel.set_watermark_update_callback(lambda: self.preview_panel.update_watermark_preview(self.watermark_panel.get_config()))
        # 连接预览面板的拖拽回调，以便手动拖拽时实时更新水印偏移并刷新预览
        self.preview_panel.set_drag_callback(self._on_watermark_dragged)
    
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
        # 为主窗口和相关组件启用拖放
        self._enable_drag_drop(self.root)
        
        # 为图片列表区域启用拖放
        self.root.after(100, lambda: self._enable_drag_drop(self.image_list.tree))
    
    def _enable_drag_drop(self, widget):
        """为组件启用拖放功能"""
        # 绑定拖放事件
        widget.bind('<Button-1>', self._on_drag_enter)
        widget.bind('<B1-Motion>', self._on_drag_motion)
        widget.bind('<ButtonRelease-1>', self._on_drop)
        
        # 尝试使用tkinterdnd2库（如果可用）
        try:
            import tkinterdnd2 as tkdnd
            # 如果有tkinterdnd2，使用更完整的拖放实现
            widget.drop_target_register(tkdnd.DND_FILES)
            widget.dnd_bind('<<Drop>>', self._on_file_drop)
        except ImportError:
            # 没有tkinterdnd2，使用简单的实现
            pass
    
    def _on_file_drop(self, event):
        """文件拖放事件处理"""
        try:
            # 获取拖放的文件列表
            files = event.data.split()
            image_files = []
            
            for file_path in files:
                # 清理文件路径
                file_path = file_path.strip('{}')
                
                if os.path.isfile(file_path):
                    # 检查是否是图片文件
                    try:
                        from core.file_handler import is_image_file
                        if is_image_file(file_path):
                            image_files.append(file_path)
                    except:
                        # 如果检查失败，通过扩展名判断
                        ext = os.path.splitext(file_path)[1].lower()
                        if ext in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']:
                            image_files.append(file_path)
                elif os.path.isdir(file_path):
                    # 如果是目录，扫描其中的图片文件
                    dir_images = self.file_handler.scan_directory(file_path, recursive=True)
                    image_files.extend(dir_images)
            
            if image_files:
                # 添加图片到列表
                added_images = self.file_handler.add_images(image_files)
                self.image_list.add_images(added_images)
                
                # 更新状态
                total_count = len(self.file_handler.get_image_list())
                self.status_label.config(text=f"拖放导入 {len(added_images)} 张图片，共 {total_count} 张")
                
                # 选择第一张图片
                if added_images and self.current_image_index == 0:
                    self.image_list.select_item(0)
            else:
                messagebox.showinfo("提示", "拖放的文件中没有找到支持的图片格式")
                
        except Exception as e:
            print(f"拖放处理失败: {e}")
            messagebox.showerror("拖放失败", f"处理拖放文件时出错: {str(e)}")
    
    def _on_drag_enter(self, event):
        """拖拽进入事件"""
        # 可以在这里改变鼠标样式或显示拖放提示
        pass
    
    def _on_drag_motion(self, event):
        """拖拽移动事件"""
        # 可以在这里显示拖放位置指示
        pass
    
    def _on_drop(self, event):
        """简单的拖放结束事件（备用实现）"""
        # 这是没有tkinterdnd2时的备用实现
        pass
    
    def _load_settings(self):
        """加载应用设置"""
        # 加载水印设置
        app_config = self.config_manager.get_config()
        # 加载水印设置（字段名使用 singular default_watermark）
        default_watermark = getattr(app_config, "default_watermark", {}) or {}
        text = default_watermark.get('text', 'Sample Watermark')
        font_size = default_watermark.get('font_size', 30)
        font_color = default_watermark.get('font_color', 'white')
        position = default_watermark.get('position', 'bottom-right')
        opacity = default_watermark.get('opacity', 80)
        
        # 应用到水印面板
        self.watermark_panel.set_config(WatermarkConfig(
            text=text,
            font_size=font_size,
            font_color=font_color,
            position=position,
            opacity=opacity
        ))
        
        # 加载导出设置
        export_cfg = self.config_manager.get_default_export()
        output_dir = getattr(export_cfg, "output_dir", "")
        if output_dir:
            self.export_panel.set_output_directory(output_dir)
    
    def _save_settings(self):
        """保存应用设置"""
        app_config = self.config_manager.get_config()
        # 保存窗口位置和大小
        geometry = self.root.geometry()
        parts = geometry.split('+')
        size_parts = parts[0].split('x')
        
        app_config.window_width = int(size_parts[0])
        app_config.window_height = int(size_parts[1])
        if len(parts) >= 3:
            app_config.window_x = int(parts[1])
            app_config.window_y = int(parts[2])
        
        # 保存水印设置
        config = self.watermark_panel.get_config()
        app_config.default_watermark = {
            'text': config.text,
            'font_size': config.font_size,
            'font_color': config.font_color,
            'position': config.position,
            'opacity': config.opacity
        }
        
        # 保存导出设置
        output_dir = self.export_panel.get_output_directory()
        if output_dir:
            app_config.default_export = {'output_dir': output_dir}
        
        self.config_manager.save_config(app_config)
    
    # 事件处理方法
    def _on_window_configure(self, event):
        """窗口配置改变事件"""
        if event.widget == self.root:
            self._save_settings()
    
    def _on_image_selected(self, index: int):
        """图片选择事件"""
        self.current_image_index = index
        # 加载选中图片到预览面板
        image_list = self.file_handler.get_image_list()
        if not image_list or index >= len(image_list):
            self.preview_panel.clear()
            return

        current_image = image_list[index]
        # 让 preview_panel 加载并显示原图信息
        self.preview_panel.show_image_info(current_image)

        # 如果启用了显示水印且有水印文本，则触发预览生成
        try:
            config = self.watermark_panel.get_config()
            if config.text and config.text.strip() and getattr(self.preview_panel, 'show_watermark_var', tk.BooleanVar(value=True)).get():
                self.preview_panel.refresh_preview()
        except Exception:
            # 回退到简单刷新
            self.preview_panel.refresh_preview()

    def _on_watermark_changed(self):
        """水印设置改变事件"""
        # 当水印设置变化时只刷新预览（如果显示水印则异步生成水印预览）
        self.preview_panel.refresh_preview()
    
    def _on_watermark_dragged(self, x_offset: int, y_offset: int):
        """水印拖拽回调：更新水印面板的偏移并刷新预览（实时）"""
        try:
            # 获取当前配置并更新偏移
            cfg = self.watermark_panel.get_config()
            cfg.x_offset = int(x_offset)
            cfg.y_offset = int(y_offset)
            # 将更新后的配置应用回面板并触发改变回调以生成预览
            self.watermark_panel.set_config(cfg)
            # 立即刷新预览
            self.preview_panel.refresh_preview()
        except Exception as e:
            print(f"更新水印偏移失败: {e}")
    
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
        
        initial_dir = self.config_manager.get_last_input_dir()
        files = filedialog.askopenfilenames(
            title="选择图片文件",
            filetypes=filetypes,
            initialdir=initial_dir
        )
        if files:
            last_dir = os.path.dirname(files[0])
            self.config_manager.update_last_paths(input_dir=last_dir)
            added_images = self.file_handler.add_images(list(files))
            # add into UI list widget
            self.image_list.add_images(added_images)
            total_count = len(self.file_handler.get_image_list())
            self.status_label.config(text=f"已导入 {len(added_images)} 张图片，共 {total_count} 张")
            if added_images and self.current_image_index == 0:
                self.image_list.select_item(0)
    
    def _import_folder(self):
        """导入文件夹"""
        initial_dir = self.config_manager.get_last_input_dir()
        folder = filedialog.askdirectory(
            title="选择图片文件夹",
            initialdir=initial_dir
        )
        if folder:
            self.config_manager.update_last_paths(input_dir=folder)
            image_files = self.file_handler.scan_directory(folder, recursive=True)
            if image_files:
                added_images = self.file_handler.add_images(image_files)
                self.image_list.add_images(added_images)
                total_count = len(self.file_handler.get_image_list())
                self.status_label.config(text=f"从文件夹导入 {len(added_images)} 张图片，共 {total_count} 张")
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
        """处理图片 - 实现批量水印处理"""
        image_list = self.file_handler.get_image_list()
        if not image_list:
            return
        
        # 获取配置
        config = self.watermark_panel.get_config()
        export_settings = self.export_panel.get_export_settings()
        
        # 验证配置
        if not config.text or not config.text.strip():
            messagebox.showwarning("警告", "请输入水印文本")
            return
        
        if not export_settings.output_dir:
            messagebox.showwarning("警告", "请设置输出目录")
            return
        
        # 开始批量处理
        self._start_batch_processing(image_list, config, export_settings)
    
    def _start_batch_processing(self, image_list, config, export_settings):
        """开始批量处理"""
        import threading
        
        # 禁用处理按钮
        self.process_btn.config(state='disabled', text='处理中...')
        self.progress_var.set(0)
        
        def process_worker():
            """后台处理线程"""
            processed_images = []
            total_count = len(image_list)
            
            try:
                for i, image_info in enumerate(image_list):
                    # 更新进度
                    progress = (i / total_count) * 100
                    self.root.after(0, lambda p=progress: self.progress_var.set(p))
                    self.root.after(0, lambda f=image_info.filename: self.status_label.config(text=f"处理中: {f}"))
                    
                    try:
                        # 加载图片
                        from PIL import Image
                        original_image = Image.open(image_info.path)
                        
                        # 添加水印
                        watermarked_image = self.watermark_engine.create_watermark(original_image, config)
                        processed_images.append(watermarked_image)
                        
                    except Exception as e:
                        print(f"处理图片 {image_info.filename} 失败: {e}")
                        # 添加原图作为备用
                        processed_images.append(Image.open(image_info.path))
                
                # 导出图片
                self.root.after(0, lambda: self.status_label.config(text="导出中..."))
                
                # 设置进度回调
                def progress_callback(current, total, filename):
                    progress = (current / total) * 100
                    self.root.after(0, lambda p=progress: self.progress_var.set(p))
                    self.root.after(0, lambda f=filename: self.status_label.config(text=f"导出: {f}"))
                
                self.file_handler.set_progress_callback(progress_callback)
                results = self.file_handler.export_images(processed_images, export_settings)
                
                # 完成
                self.root.after(0, lambda: self._on_processing_complete(results))
                
            except Exception as e:
                error_msg = f"批量处理失败: {str(e)}"
                self.root.after(0, lambda: self._on_processing_error(error_msg))
        
        # 启动处理线程
        thread = threading.Thread(target=process_worker, daemon=True)
        thread.start()
    
    def _on_processing_complete(self, results):
        """处理完成回调"""
        # 恢复界面
        self.process_btn.config(state='normal', text='开始处理')
        self.progress_var.set(100)
        
        # 显示结果
        success_count = results['success_count']
        failed_count = results['failed_count']
        
        message = f"处理完成！\n成功: {success_count} 张\n失败: {failed_count} 张"
        
        if failed_count > 0:
            failed_files = '\n'.join(results['failed_files'][:5])  # 显示前5个失败文件
            if len(results['failed_files']) > 5:
                failed_files += f"\n... 还有 {len(results['failed_files']) - 5} 个文件"
            message += f"\n\n失败文件:\n{failed_files}"
        
        messagebox.showinfo("处理完成", message)
        
        # 更新状态
        self.status_label.config(text=f"已完成 {success_count} 张图片处理")
        
        # 询问是否打开输出目录
        if success_count > 0:
            result = messagebox.askyesno("打开输出目录", "是否打开输出目录查看结果？")
            if result:
                import os
                import platform
                output_dir = self.export_panel.get_output_directory()
                abs_dir = os.path.abspath(output_dir)
                if os.path.isdir(abs_dir):
                    try:
                        if platform.system() == "Windows":
                            os.startfile(abs_dir)
                        elif platform.system() == "Darwin":  # macOS
                            import subprocess
                            subprocess.run(["open", abs_dir])
                        else:  # Linux
                            import subprocess
                            subprocess.run(["xdg-open", abs_dir])
                    except Exception as e:
                        print(f"打开目录失败: {e}")
                        messagebox.showerror("打开目录失败", f"无法打开输出目录: {abs_dir}\n{str(e)}")
                else:
                    messagebox.showerror("目录不存在", f"输出目录不存在: {abs_dir}")
    
    def _on_processing_error(self, error_msg):
        """处理错误回调"""
        # 恢复界面
        self.process_btn.config(state='normal', text='开始处理')
        self.progress_var.set(0)
        self.status_label.config(text="处理失败")
        
        # 显示错误
        messagebox.showerror("处理失败", error_msg)
    
    def _update_preview(self):
        """更新预览"""
        # 兼容旧接口：重新加载当前索引的图片并刷新预览
        image_list = self.file_handler.get_image_list()
        if not image_list or self.current_image_index >= len(image_list):
            self.preview_panel.clear()
            return

        current_image = image_list[self.current_image_index]
        # 使用 preview_panel 的方法加载图片并让其自行决定是否应用水印
        self.preview_panel.show_image_info(current_image)
        # 如果启用了水印，则触发生成
        cfg = self.watermark_panel.get_config()
        if cfg.text and cfg.text.strip() and getattr(self.preview_panel, 'show_watermark_var', tk.BooleanVar(value=True)).get():
            self.preview_panel.refresh_preview()
        else:
            # 仅显示原图
            self.preview_panel._update_preview_display()
    
    # 对话框方法
    def _show_settings(self):
        """显示设置对话框"""
        messagebox.showinfo("设置", "设置对话框将在后续版本实现")
    
    def _manage_templates(self):
        """打开模板管理对话框"""
        try:
            # lazy-import to avoid circular imports at module load
            from gui.dialogs import TemplateManagerDialog

            def apply_preset_to_panel(preset_cfg: dict):
                try:
                    cfg = WatermarkConfig(**preset_cfg)
                    self.watermark_panel.set_config(cfg)
                    # refresh preview immediately
                    self.preview_panel.refresh_preview()
                except Exception as e:
                    print(f"应用模板失败: {e}")

            dlg = TemplateManagerDialog(self.root, self.config_manager, self.watermark_panel.get_config, apply_preset_to_panel)
            dlg.show()
        except Exception as e:
            print(f"打开模板管理失败: {e}")
            messagebox.showerror("错误", f"无法打开模板管理: {e}")
    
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