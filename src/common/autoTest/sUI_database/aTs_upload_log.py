import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter import filedialog
from datetime import datetime
from common.autoTest.sUI_database.aTs_database import DATABASE

# 每次测试完成后，自动上传测试记录文档
class UPLOAD_LOG(object):

    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))

    def get_test_log_document(self):
        pass
    
    def return_get_uid(self):
        get_uid = DATABASE().return_get_device_info()
        return get_uid

    def upload_test_log_document(self,uid,path,type):
        # 将版本设置为上传时间
        # 获取当前时间
        current_time = datetime.now()
        log_vision_use_time = current_time.strftime("%y%m%d_%H%M")
        DATABASE().send_post_request(device_uid=uid,pn="EQ1202A",script_vision=1,request_type=type,file_path=path,requirement_number="20251103")
        
        

    def upload_test_log_document_window(self,uid):
        upload_log_w = tk.Toplevel()
        upload_log_w.title("上传测试日志文件")
        upload_log_w.geometry("350x150")
        upload_log_w.attributes("-topmost", True)  # 窗口始终置顶
        self.center_window(upload_log_w)

        # 主窗口内容
        ttk.Label(
            upload_log_w, 
            font=("微软雅黑", 16)
        ).grid(
            row=2, column=0, columnspan=3, sticky="nsew"
        )

        # 用于存储 UID 和脚本路径
        self.test_log_file_path = None
        self.log_confirm_uid_input = None

        # UID 标签和输入框 ######################
        uid_label = tk.Label(upload_log_w, text="UID:")
        uid_label.grid(
            row=0, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置

        self.uid_var = tk.StringVar()
        uid_entry = tk.Entry(
            upload_log_w, 
            textvariable=self.uid_var, 
            width=25
            )
        uid_entry.grid(
            row=0, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )  # 定位输入框位置
        self.uid_var.set(uid) 
        uid_entry.focus()  # 自动获取焦点

        confirm_btn = ttk.Button(
            upload_log_w, 
            text="关联", 
            command=self.log_confirm_uid
        )
        confirm_btn.grid(
            row=0, 
            column=2, 
            sticky="w",  # 右对齐
            padx=(5, 0),  # 与下拉框保持间距
            pady=5
        )

        # 用于memmap文件选择
        script_label = tk.Label(upload_log_w, text="测试日志:")
        script_label.grid(
            row=1, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置
        self.test_log_file_entry = tk.Entry(
            upload_log_w, 
            width=25
            )
        self.test_log_file_entry.grid(
            row=1, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )
        self.test_log_file_entry.config(state="readonly")
        script_select_btn = ttk.Button(
            upload_log_w, 
            text="选择", 
            command=self.test_log_file_select
        )
        script_select_btn.grid(
            row=1, 
            column=2, 
            sticky="w",  # 右对齐
            padx=(5, 0),  # 与下拉框保持间距
            pady=5
        )


        
        ttk.Button(
            upload_log_w, 
            text="上传文件", 
            command=lambda: self.upload_test_log_document(self.log_confirm_uid_input,self.test_log_file_path,upload_log_w)
        ).grid(
            row=2, 
            column=1, 
            sticky="ns",  # 水平拉伸填充列
            padx=10, 
            pady=5
        )
    
    def download_test_log_document(self):
        pass

    def log_confirm_uid(self):
        input_confirm_uid = self.uid_var.get()
        if not input_confirm_uid:
            messagebox.showwarning("警告", "请输入 UID！")
            return
        
        self.log_confirm_uid_input = input_confirm_uid

    def test_log_file_select(self):
        file_path = filedialog.askopenfilename(
            title="选择测试记录文件",
            filetypes=[("测试记录文档", "*.xlsx"),("测试记录文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        if file_path:
            self.test_log_file_path = file_path
            self.test_log_file_entry.config(state="normal")
            self.test_log_file_entry.delete(0, tk.END)
            self.test_log_file_entry.insert(0, file_path.split("/")[-1])  # 仅显示文件名
            self.test_log_file_entry.config(state="readonly")
