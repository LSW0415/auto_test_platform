import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import _tkinter
import sys
import datetime
import threading
import queue
import time

# 全局输出缓冲区，用于跨页面保存输出内容
global_output_buffer = ""

# 用于将标准输出重定向到Tkinter文本控件的类
class RedirectText:
    def __init__(self, text_widget):
        self.text_widget = text_widget
        self.buffer = ""  # 原始缓冲区，保留完整输出
        self.valid = True

        self.text_widget.bind("<Destroy>",self._on_destroy)
    
    def write(self, string):
        """重写 write 方法，线程安全且批量刷新"""
        if not self.valid:
            return  # 控件已销毁，不再处理        
        # 使用after_idle确保在UI空闲时立即执行，提高实时性
        self.text_widget.after_idle(self._flush, string)
    
    def _flush(self,string):
        """实际执行 GUI 更新的内部方法（在主线程调用）"""
        if not self.valid or not self.text_widget:
            return  # 控件无效或无数据，直接返回
        
        try:
            # 执行 GUI 操作
            self.text_widget.configure(state="normal")
            self.text_widget.insert(tk.END, string)
            self.text_widget.see(tk.END)  # 自动滚动到底部
            self.text_widget.configure(state="disabled")
            self.buffer += string
        except _tkinter.TclError:
            # 捕获控件已销毁等异常
            self.valid = False
        except Exception as e:
            print(f"刷新输出失败: {e}")

    def flush(self):
        """强制刷新剩余缓冲区（用于确保程序结束时输出完整）"""

        if self.buffer and self.valid and self.text_widget:
            self._flush(self.buffer)
            self.buffer = ""

        pass

    def get_value(self):
        """获取缓冲区中的内容"""
        return self.buffer
    def _on_destroy(self, event):
        """控件销毁时触发，标记为无效"""
        self.valid = False
        self.text_widget = None

class PrintToTextApp:
    def __init__(self, root, area):
        self.root = root
        self.setup_fonts()
        if area != None:
            self.area = area
            self.setup_redirect(area)
            # 预定义常用颜色标签
            # tag_configure：配置标签样式，foreground 是文字颜色，background 是背景色
            self.area.tag_configure("NORMAL", foreground="#FFFFFF")
            self.area.tag_configure("ERROR", foreground="#FF0000")
            self.area.tag_configure("WARNING", foreground="#FFA500")
            self.area.tag_configure("SUCCESS", foreground="#008000")
            self.area.tag_configure("INFO", foreground="#0000FF")
            self.area.tag_configure("BOLD",font=("Arial", 10, "bold"))
            
        self.thread = None
        self.queue = queue.Queue()
        self.is_running = False # 程序运行状态标志
        self.is_paused = False  # 暂停状态标志
        self.stop_event = threading.Event()

        self.btns = []

        self.original_window_stdout = sys.stdout

        

        # 窗口关闭协议
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        # # 更频繁地检查队列
        self.root.after(50, self.process_queue)

    def get_text_area(self,area):
        global get_area
        get_area = area
        

    # 带颜色打印函数
    # text: 要打印的文字
    # tags: 标签名（可传多个，比如 ["red", "bold"]）
    def printC(self, text, *tags):
        get_area.configure(state="normal")  # 需要先解锁才能插入
        time.sleep(0.2)
        get_area.insert(tk.END, text, *tags)
        time.sleep(0.2)
        # 自动滚动到最后一行
        get_area.see(tk.END)
        # get_area.configure(state="disabled")  #完成后要锁定

    # 带时间戳的输出
    def ATplatform_output(self,msg):
        date_time_tittle = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        self.area.configure(state="normal")
        # 向text文本框末尾追加文字
        self.area.insert('end', f"[{date_time_tittle}] {msg}\n")
        # 光标一直追加到文件末尾
        self.area.see(tk.END)
        self.area.configure(state="disabled")
        # 一直更新输出 强制刷新
        self.area.update_idletasks()
    def process_queue(self):
        """处理队列中的消息"""
        while not self.queue.empty():
            try:
                func = self.queue.get_nowait()
                func()  # 执行UI更新操作
            except queue.Empty:
                pass
        self.root.after(50, self.process_queue)  # 继续检查队列

    def run_in_thread(self, target_func, args=()):
        """在后台线程中运行函数"""
        if self.is_running:
            if self.is_paused:  # 暂停中，不允许再次运行
                # 从暂停状态恢复
                self.is_paused = False
                return
            else:
                messagebox.showwarning("警告", "已有任务在运行中")
                return

        # 初始化运行状态 
        self.is_running = True
        self.is_paused = False
        self.stop_event.clear()

        self.thread = threading.Thread(
            target=self._thread_wrapper, 
            args=(target_func, args),
            daemon=True
        )
        self.thread.start()


    def _thread_wrapper(self, target_func, args):
        """线程包装器，处理异常并设置运行状态"""
        try:
            target_func(*args)
        except Exception as e:
            print(f"执行任务时出错: {str(e)}")
        finally:
            # 确保状态重置
            self.is_running = False
            self.is_paused = False
            # self.root.after(0, self._reset_buttons) # 返回主线程更新UI
    
    def _reset_buttons(self):
        """重置按钮状态"""
        self.set_button_group_state(self.button_group_1, True)
        self.set_button_group_state(self.button_group_3, True)
        self.set_button_group_state(self.button_group_2, False)
        # self.pause_btn.config(text="暂停")

    def pause_resume(self):
        """切换暂停/继续状态"""
        if not self.is_running:
            return False
        
        self.is_paused = not self.is_paused
        return self.is_paused
    
    def stop(self):
        """停止当前运行的程序"""
        if self.is_running:
            self.stop_event.set()
            self.is_running = False
            self.is_paused = False

    def set_button_group_state(self, buttons, state):
        """设置按钮组状态"""
        state_str = tk.NORMAL if state else tk.DISABLED
        for btn in buttons:
            # 检查按钮是否存在
            if btn is not None:
                try:
                    if btn.winfo_exists():
                        btn.config(state=state_str)
                except (tk.TclError, AttributeError):
                    # 如果控件已被销毁或出现其他错误，忽略
                    continue
            
    def on_close(self):
        self.is_running = False
        self.restore_redirect()
        self.root.destroy()
    
    # 设置可用的字体
    def setup_fonts(self):
        self.fonts = [
            "Arial", 
            "Courier New", 
            "Times New Roman", 
            "Verdana", 
            "Helvetica",
            "Comic Sans MS", 
            "Impact", "Tahoma", 
            "Trebuchet MS", 
            "Georgia", 
            # 中文字体
            "SimHei", 
            "WenQuanYi Micro Hei", 
            "Heiti TC", 
            "Microsoft YaHei",
        ]
        # 尝试找到系统上可用的字体
        self.font_family = None
        for font in self.fonts:
            try:
                self.font_family = font
                self.area.configure(font=(self.font_family, 10))
                break
            except:
                continue

        # 如果没有找到对应中文字体，则使用默认字体
        if not self.font_family:
            self.font_family = "Arial"
            self.area.configure(font=(self.font_family, 10))

    # 设置输出重定向
    def setup_redirect(self,area):
        self.redirect = RedirectText(area)
        self.original_stdout = sys.stdout
        sys.stdout = self.redirect

    # 恢复原始输出
    def restore_redirect(self):     
        sys.stdout = sys.__stdout__

    # 清空输出区域
    def clear_output(self, area):
        area.configure(state="normal")
        area.delete("1.0", tk.END)
        area.configure(state="disabled")
        # 同时清空缓冲区
        self.redirect.buffer = ""

    def save_output(self,preject):
        current_time = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = preject + f"_{current_time}.txt"
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")],
            initialfile=default_filename
        )
        
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as file:
                    file.write(self.redirect.get_value())
            except Exception as e:
                messagebox.showerror("错误", f"保存文件时出错: {str(e)}")

    def on_close(self):
        # 恢复原始输出
        self.restore_redirect()
        # 设置窗口关闭后的状态
        self.root.destroy()

        # 终止当前Python进程，这会导致启动它的CMD窗口关闭
        # 因为CMD窗口正在等待Python进程结束
        sys.exit(0)  
