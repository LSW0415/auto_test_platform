import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter import filedialog
from common.autoTest.sUI_database.aTs_database import DATABASE

class UPLOAD_MEMMAP(object):
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
    
    def upload_memmap(self, uid,path,window):
        DATABASE().send_post_request(uid,"memmap","memmap",path)

        window.destroy()

    def upload_memmap_window(self, uid):
        upload_memmap_w = tk.Toplevel()
        upload_memmap_w.title("上传memmap文件")
        upload_memmap_w.geometry("350x150")

        upload_memmap_w.attributes("-topmost", True)  # 窗口始终置顶

        self.center_window(upload_memmap_w)

        # 主窗口内容
        ttk.Label(
            upload_memmap_w, 
            font=("微软雅黑", 16)
        ).grid(
            row=2, column=0, columnspan=3, sticky="nsew"
        )

        # 用于存储 UID 和脚本路径
        self.memmap_path = None
        self.confirm_uid_input = None

        # UID 标签和输入框 ######################
        uid_label = tk.Label(upload_memmap_w, text="UID:")
        uid_label.grid(
            row=0, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置

        self.uid_var = tk.StringVar()
        uid_entry = tk.Entry(
            upload_memmap_w, 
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
            upload_memmap_w, 
            text="关联", 
            command=self.confirm_uid
        )
        confirm_btn.grid(
            row=0, 
            column=2, 
            sticky="w",  # 右对齐
            padx=(5, 0),  # 与下拉框保持间距
            pady=5
        )

        # 用于memmap文件选择
        script_label = tk.Label(upload_memmap_w, text="memmap:")
        script_label.grid(
            row=1, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置
        self.memmap_entry = tk.Entry(
            upload_memmap_w, 
            width=25
            )
        self.memmap_entry.grid(
            row=1, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )
        self.memmap_entry.config(state="readonly")
        script_select_btn = ttk.Button(
            upload_memmap_w, 
            text="选择", 
            command=self.memmap_file_select
        )
        script_select_btn.grid(
            row=1, 
            column=2, 
            sticky="w",  # 右对齐
            padx=(5, 0),  # 与下拉框保持间距
            pady=5
        )


        
        ttk.Button(
            upload_memmap_w, 
            text="上传文件", 
            command=lambda: self.upload_memmap(self.confirm_uid_input,self.memmap_path,upload_memmap_w)
        ).grid(
            row=2, 
            column=1, 
            sticky="ns",  # 水平拉伸填充列
            padx=10, 
            pady=5
        )

    def download_memmap(self, uid):
        db = DATABASE()
        memmap_list = db.send_get_request(uid,"memmap")
        if memmap_list == []:
            messagebox.showinfo("提示", "当前无memmap文件，请先上传memmap文件！")
        else:
            memmap_url = memmap_list[-1]["fileUrl"]
            # 获取服务器中对应的memmap文件
            memmap_name = os.path.basename(memmap_url)
            cutting_memamap_name = memmap_name.split("【")[1].split("】")[1]
            # 获取“Memmap”文件夹完整路径
            save_memmap_dir = os.path.join(os.getcwd(), 'src', 'project', 'TEST','Memmap')
            # 根据uid拼接子目录
            save_memmap_uid_dir = os.path.join(save_memmap_dir, uid)
            
            # 创建目录
            os.makedirs(save_memmap_uid_dir, exist_ok=True)
            db.download_memmap(cutting_memamap_name,save_memmap_uid_dir,memmap_url)
            
            

    def confirm_uid(self):
        input_confirm_uid = self.uid_var.get()
        if not input_confirm_uid:
            messagebox.showwarning("警告", "请输入 UID！")
            return
        
        self.confirm_uid_input = input_confirm_uid

    def memmap_file_select(self):
        file_path = filedialog.askopenfilename(
            title="选择memmap文件",
            filetypes=[("memmap文件", "*.xls"), ("所有文件", "*.*")]
        )
        if file_path:
            self.memmap_path = file_path
            self.memmap_entry.config(state="normal")
            self.memmap_entry.delete(0, tk.END)
            self.memmap_entry.insert(0, file_path.split("/")[-1])  # 仅显示文件名
            self.memmap_entry.config(state="readonly")