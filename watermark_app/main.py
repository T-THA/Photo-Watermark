#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WaterMark Pro - 图片水印添加工具 GUI版本
主程序入口
"""

import sys
import os
import tkinter as tk
from tkinter import messagebox
import traceback

# 添加项目根目录到路径（仅在非冻结/开发运行时）
if not getattr(sys, 'frozen', False):
    # running from source: make project root importable
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
else:
    # when frozen by PyInstaller, ensure the temporary _MEIPASS folder is on sys.path
    try:
        meipass_path = getattr(sys, '_MEIPASS', None)
        if meipass_path:
            sys.path.insert(0, meipass_path)
    except Exception:
        pass

# 导入应用程序模块
from config.settings import get_config_manager
from gui.main_window import MainWindow

try:
    from tkinterdnd2 import Tk as TkDND
except ImportError:
    print('请先安装 tkinterdnd2: pip install tkinterdnd2')
    sys.exit(1)

def main():
    """主函数"""
    try:
        # 创建主窗口
        root = TkDND()
        root.withdraw()  # 先隐藏主窗口
        
        # 设置应用程序图标和标题
        root.title("WaterMark Pro - 图片水印添加工具")
        
        # 尝试设置图标（如果有的话）
        try:
            icon_path = os.path.join(os.path.dirname(__file__), "resources", "icons", "app.ico")
            if os.path.exists(icon_path):
                root.iconbitmap(icon_path)
        except Exception:
            pass  # 忽略图标加载错误
        
        config_manager = get_config_manager()
        
        # 创建并显示主应用程序窗口
        app = MainWindow(root, config_manager)
        
        # 设置窗口关闭处理
        def on_closing():
            """程序关闭时的处理"""
            try:
                # 保存设置
                config_manager.save_config()
                root.quit()
                root.destroy()
            except Exception as e:
                print(f"关闭时保存设置失败: {e}")
                root.quit()
                root.destroy()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        # 显示主窗口
        root.deiconify()
        
        # 启动主循环
        root.mainloop()
        
    except Exception as e:
        # 全局异常处理
        error_msg = f"程序启动失败: {str(e)}\n\n详细错误信息:\n{traceback.format_exc()}"
        print(error_msg)
        
        # 尝试显示错误对话框
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("启动错误", f"程序启动失败:\n{str(e)}")
            root.destroy()
        except:
            pass
        
        sys.exit(1)


if __name__ == "__main__":
    main()