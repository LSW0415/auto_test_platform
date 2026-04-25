import os
import sys
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter import filedialog
from common.autoTest.sUI_database.aTs_database import DATABASE

class UPLOAD_SCRIPT(object):

    # 上传对应设备的执行脚本
    def upload_script(uid,script_path,window,pn):
        dev_uid = uid
        dev_script = script_path
        DATABASE().send_post_request(dev_uid,pn,4,"测试脚本",dev_script,window=window,requirement_number="20251103")

        window.destroy()
        

    def verify_factory(mode,uid):
        UPLOAD_PERMISSION().upload_init(mode,uid)
        
class UPLOAD_PERMISSION(object):   
    def upload_init(self,mode,uid):
        self.auto_get_uid = uid
        if mode == "fact":
           self.correct_password = "taclink"  # 可自行修改密码
        else:
            return
        # 使用 Toplevel 作为子窗口，依附于原主窗口
        self.input_password_window = tk.Toplevel()
        self.input_password_window.attributes('-topmost', True)

        self.center_window(self.input_password_window)


        # 创建密码验证窗口
        
        self.input_password_window.title("权限验证")
        self.input_password_window.geometry("350x250")
        self.input_password_window.resizable(False, False)

        # 设置样式
        self.style = ttk.Style()
        self.style.configure("TLabel", font=("微软雅黑", 10))
        self.style.configure("TButton", font=("微软雅黑", 10))
        
        # 创建密码输入界面
        self.create_password_ui()

    def create_password_ui(self):
        # 密码标签
        ttk.Label(self.input_password_window, text="请输入密码:").pack(pady=10)
        
        # 密码输入框
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(
            self.input_password_window, 
            textvariable=self.password_var, 
            # show="*",  # 显示星号隐藏密码
            width=25
        )
        self.password_entry.pack(pady=5)
        self.password_entry.focus()  # 自动获取焦点
        
        # 按钮框
        btn_frame = ttk.Frame(self.input_password_window)
        btn_frame.pack(pady=10)
        
        # 确认按钮
        ttk.Button(
            btn_frame, 
            text="确认", 
            command=self.verify_password
        ).pack(side=tk.LEFT, padx=10)
        
        # 取消按钮
        ttk.Button(
            btn_frame, 
            text="取消", 
            command=self.input_password_window.destroy
        ).pack(side=tk.LEFT, padx=10)
        
        # 绑定回车键触发验证
        self.input_password_window.bind('<Return>', lambda event: self.verify_password())
    
    def verify_password(self):
        """验证密码是否正确"""
        entered_password = self.password_var.get().strip()

        if not entered_password:  # 检查是否为空
            messagebox.showwarning("提示", "密码输入为空，无法进行匹配！",)
            self.password_entry.focus()
            return
        
        if entered_password == self.correct_password:
            # 密码正确，关闭密码窗口，打开主窗口
            self.input_password_window.destroy()
            self.open_upload_window()
        else:
            # 密码错误，显示提示
            messagebox.showerror("错误", "密码不正确，请重新输入！",parent=self.input_password_window)
            self.password_entry.delete(0, tk.END)  # 清空输入框
            self.password_entry.focus()  # 重新获取焦点
    
    def open_upload_window(self):
        """打开窗口"""
        # 使用 Toplevel 作为子窗口，依附于原主窗口
        upload_content_window = tk.Toplevel()
        upload_content_window.title("操作窗口")
        upload_content_window.geometry("300x200")


        upload_content_window.attributes("-topmost", True)  # 窗口始终置顶

        self.center_window(upload_content_window)
        
        # 主窗口内容
        ttk.Label(
            upload_content_window, 
            font=("微软雅黑", 16)
        ).grid(
            row=2, column=0, columnspan=3, sticky="nsew"
        )

        # 用于存储 UID 和脚本路径
        self.script_path = None
        self.confirm_uid_input = None

        # UID 标签和输入框 ######################
        uid_label = tk.Label(upload_content_window, text="UID:")
        uid_label.grid(
            row=0, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置

        self.uid_var = tk.StringVar()
        uid_entry = tk.Entry(
            upload_content_window, 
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
        self.uid_var.set(self.auto_get_uid) 
        uid_entry.focus()  # 自动获取焦点

        confirm_btn = ttk.Button(
            upload_content_window, 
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

        # 用于脚本选择
        script_label = tk.Label(upload_content_window, text="脚本:")
        script_label.grid(
            row=1, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置
        self.script_entry = tk.Entry(
            upload_content_window, 
            width=25
            )
        self.script_entry.grid(
            row=1, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )
        self.script_entry.config(state="readonly")
        script_select_btn = ttk.Button(
            upload_content_window, 
            text="选择", 
            command=self.select_script
        )
        script_select_btn.grid(
            row=1, 
            column=2, 
            sticky="w",  # 右对齐
            padx=(5, 0),  # 与下拉框保持间距
            pady=5
        )

        ttk.Button(
            upload_content_window, 
            text="上传脚本", 
            command=lambda: UPLOAD_SCRIPT.upload_script(self.confirm_uid_input,self.script_path,upload_content_window,pn=script_for_device_pn)  # 需要根据设备PN动态获取才行
        ).grid(
            row=3, 
            column=1, 
            sticky="ns",  # 水平拉伸填充列
            padx=10, 
            pady=5
        )

        # 显示PN
        show_pn_label = tk.Label(upload_content_window, text="PN:")
        show_pn_label.grid(
            row=2, 
            column=0, 
            sticky="w",  # 左对齐
            padx=(0, 5),  # 与下拉框保持间距
            pady=5
        )  # 定位标签位置
        self.show_pn_entry = tk.Entry(
            upload_content_window, 
            width=25
            )
        self.show_pn_entry.grid(
            row=2, 
            column=1, 
            sticky="w",  # 水平拉伸填充列
            padx=5, 
            pady=5
        )
        self.show_pn_entry.config(state="readonly")

    # 窗口居中
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))

    def confirm_uid(self):
        input_confirm_uid = self.uid_var.get()
        if not input_confirm_uid:
            messagebox.showwarning("警告", "请输入 UID！",parent=self.input_password_window)
            return
        
        self.confirm_uid_input = input_confirm_uid

    def select_script(self):
        file_path = filedialog.askopenfilename(
            title="选择脚本文件",
            filetypes=[("Python 脚本", "*.py"), ("所有文件", "*.*")]
        )
        if file_path:
            self.script_path = file_path
            self.script_entry.config(state="normal")
            self.script_entry.delete(0, tk.END)
            self.script_entry.insert(0, file_path.split("/")[-1])  # 仅显示文件名
            self.script_entry.config(state="readonly")

    def upload_script_get_device_pn(self,get_device_pn):
        # 获取到在上传脚本时的设备PN
        global script_for_device_pn
        script_for_device_pn = get_device_pn
        
        


