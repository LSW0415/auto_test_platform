import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import zipfile
import threading
import requests
from datetime import datetime

from common.autoTest.sUI_database.aTs_database import DATABASE

class UPLOAD_CONFIG(object):
    # 上传对应设备的执行脚本
    def cfg_w_init(self, uid,pn):
        self.cfg_dev_uid = uid
        self.cfg_dev_pn = pn
        print("self.cfg_dev_uid: %s" % self.cfg_dev_uid)
        print("self.cfg_dev_pn: %s" % self.cfg_dev_pn)

        self.cfg_uplaod_window = tk.Toplevel()
        self.center_window(self.cfg_uplaod_window)
        self.cfg_uplaod_window.title("上传配置文件")
        self.cfg_uplaod_window.geometry("600x400")
        self.cfg_uplaod_window.resizable(False, False)

        self.cfg_uplaod_window.attributes("-topmost", True)  # 窗口始终置顶

        # 设置中文字体支持
        self.cfg_upload_w_style = ttk.Style()
        self.cfg_upload_w_style.configure("TLabel", font=("SimHei", 10))
        self.cfg_upload_w_style.configure("TButton", font=("SimHei", 10))
        self.cfg_upload_w_style.configure("TEntry", font=("SimHei", 10))

        # 选中的文件夹路径
        self.selected_folder = tk.StringVar()
        # ZIP文件路径
        self.zip_file_path = tk.StringVar()
        # 上传URL
        self.upload_url = tk.StringVar(value=DATABASE().return_upload_url())
        
        self.create_widgets()
    # 窗口居中
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))

    def create_widgets(self):
        # 创建主框架
        main_frame = ttk.Frame(self.cfg_uplaod_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 文件夹选择区域
        folder_frame = ttk.LabelFrame(main_frame, text="选择文件夹", padding="10")
        folder_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(folder_frame, text="文件夹路径:").pack(side=tk.LEFT, padx=5)
        
        folder_entry = ttk.Entry(folder_frame, textvariable=self.selected_folder, width=50)
        folder_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(folder_frame, text="浏览", command=self.browse_folder)
        browse_btn.pack(side=tk.LEFT, padx=5)
        
        # ZIP文件信息区域
        zip_frame = ttk.LabelFrame(main_frame, text="ZIP文件信息", padding="10")
        zip_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(zip_frame, text="ZIP文件路径:").pack(side=tk.LEFT, padx=5)
        
        zip_entry = ttk.Entry(zip_frame, textvariable=self.zip_file_path, width=50, state="readonly")
        zip_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 上传设置区域
        upload_setting_frame = ttk.LabelFrame(main_frame, text="上传设置", padding="10")
        upload_setting_frame.pack(fill=tk.X, pady=5)

        ttk.Label(upload_setting_frame, text="上传URL:").pack(side=tk.LEFT, padx=5)
        url_entry = ttk.Entry(upload_setting_frame, textvariable=self.upload_url, width=50, state="readonly")
        url_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 按钮区域
        btn_frame = ttk.Frame(main_frame, padding="10")
        btn_frame.pack(fill=tk.X, pady=5)

        upload_btn = ttk.Button(btn_frame, text="上传ZIP文件", command=self.start_upload_process)
        upload_btn.pack(side=tk.RIGHT, padx=10)
        
        zip_btn = ttk.Button(btn_frame, text="压缩文件夹", command=self.start_zip_process)
        zip_btn.pack(side=tk.RIGHT, padx=10)
    # 打开文件夹选择对话框
    def browse_folder(self):
        file_path = filedialog.askopenfilename(title="选择文件夹中的任一文件")
        if file_path:
            folder_path = os.path.dirname(file_path)  # 提取文件夹路径
            self.selected_folder.set(folder_path)

    # 启动压缩进程（在新线程中运行以避免界面冻结）
    def start_zip_process(self):
        folder_path = self.selected_folder.get()
        if not folder_path or not os.path.isdir(folder_path):
            messagebox.showerror("错误", "请先选择一个有效的文件夹",parent=self.cfg_uplaod_window)
            return
        
        # 在新线程中执行压缩操作
        threading.Thread(target=self.zip_folder, args=(folder_path,), daemon=True).start()

    # 将指定文件夹压缩为ZIP文件
    def zip_folder(self, folder_path):
        try:            
            # 创建ZIP文件路径（与源文件夹同目录，名称为源文件夹名）
            folder_name = os.path.basename(folder_path)
            parent_dir = os.path.dirname(folder_path)
            zip_file = os.path.join(parent_dir, f"{folder_name}.zip")
            
            # 检查ZIP文件是否已存在，如果存在则删除
            if os.path.exists(zip_file):
                os.remove(zip_file)
            
            # 压缩文件夹
            with zipfile.ZipFile(zip_file, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        # 计算相对路径，使ZIP文件内部结构与源文件夹一致
                        arcname = os.path.relpath(file_path, parent_dir)
                        zf.write(file_path, arcname)
            
            self.zip_file_path.set(zip_file)
            messagebox.showinfo("成功", f"文件夹已成功压缩为ZIP文件\n{zip_file}",parent=self.cfg_uplaod_window)
            
        except Exception as e:
            error_msg = f"压缩过程中发生错误: {str(e)}"
            messagebox.showerror("错误", error_msg,parent=self.cfg_uplaod_window)

    # 启动上传进程（在新线程中运行以避免界面冻结）
    def start_upload_process(self):
        zip_file = self.zip_file_path.get()
                
        if not zip_file or not os.path.isfile(zip_file):
            messagebox.showerror("错误", "请先压缩文件夹生成ZIP文件",parent=self.cfg_uplaod_window)
            return

        
        # 在新线程中执行上传操作
        threading.Thread(
            target=DATABASE().send_post_request(
                device_uid = self.cfg_dev_uid,
                pn=self.cfg_dev_pn,
                script_vision = 4,
                request_type = "脚本配置",
                file_path = zip_file,
                window = self.cfg_uplaod_window,
                requirement_number="20251103"
            ), 
            args=(zip_file), 
            daemon=True).start()
    

    