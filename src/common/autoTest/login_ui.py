import tkinter as tk
from tkinter import ttk, messagebox
import requests
from requests.auth import HTTPBasicAuth
import json

# 忽略HTTPS证书警告（若接口使用自签名证书）
requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)

class StationCheckLoginUi(object):
    def login_window(self, root):
        show_login_window = tk.Toplevel(root)
        show_login_window.title("登录界面")
        show_login_window.geometry("800x600")

        # 弹窗居中
        self.center_window(show_login_window)

        show_login_window_main_frame = ttk.Frame(show_login_window)
        show_login_window_main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)


         # 1. 登录信息区域
        login_frame = ttk.LabelFrame(show_login_window_main_frame, text="用户登录", padding="10")
        login_frame.pack(fill=tk.X, pady=10)

        # 用户名行
        username_frame = ttk.Frame(login_frame)
        username_frame.pack(fill=tk.X, pady=8)
        ttk.Label(username_frame, text="用户名：", font=("微软雅黑", 12)).pack(side=tk.LEFT, padx=10)
        self.username_var = tk.StringVar()
        self.username_entry = ttk.Entry(username_frame, textvariable=self.username_var, font=("微软雅黑", 12), width=30)
        self.username_entry.pack(side=tk.LEFT, padx=10)

        # 密码行
        password_frame = ttk.Frame(login_frame)
        password_frame.pack(fill=tk.X, pady=8)
        ttk.Label(password_frame, text="密  码：", font=("微软雅黑", 12)).pack(side=tk.LEFT, padx=10)
        self.password_var = tk.StringVar()
        self.password_entry = ttk.Entry(
            password_frame,
            textvariable=self.password_var,
            font=("微软雅黑", 12),
            width=30,
            show="*"
        )
        self.password_entry.pack(side=tk.LEFT, padx=10)
        

    def validate_form(self):
        """验证表单输入是否为空"""
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        depart_id = self.depart_id_var.get().strip()
        serial_number = self.serial_number_var.get().strip()
        work_station = self.work_station_var.get().strip()
        mode = self.mode_var.get().strip()

        if not username:
            messagebox.showerror("错误", "请输入用户名！")
            return False
        if not password:
            messagebox.showerror("错误", "请输入密码！")
            return False
        if not depart_id:
            messagebox.showerror("错误", "请输入部门编号！")
            return False
        if not serial_number:
            messagebox.showerror("错误", "请输入产品序列号！")
            return False
        if not work_station:
            messagebox.showerror("错误", "请输入当前过站工序！")
            return False
        if not mode:
            messagebox.showerror("错误", "请选择生产模式！")
            return False
        return True

    def call_check_api(self):
        """调用过站流程检测接口"""
        # 接口地址
        api_url = "https://192.168.1.15:8888/process_log/preProcessFlowCheck"
        
        # 构造请求参数
        params = {
            "depart_id": self.depart_id_var.get().strip(),
            "serial_number": self.serial_number_var.get().strip(),
            "work_station": self.work_station_var.get().strip(),
            "mode": self.mode_var.get().strip()
        }

        try:
            # 发送POST请求（Basic Auth认证，忽略自签名证书）
            response = requests.post(
                api_url,
                json=params,
                auth=HTTPBasicAuth("taclink", "taclink"),
                verify=False,  # 若为合法证书，改为True
                timeout=10
            )

            # 解析响应JSON
            response_data = response.json()
            return response_data

        except requests.exceptions.ConnectionError:
            messagebox.showerror("错误", "接口连接失败，请检查网络或接口地址！")
            return None
        except requests.exceptions.Timeout:
            messagebox.showerror("错误", "接口请求超时！")
            return None
        except json.JSONDecodeError:
            messagebox.showerror("错误", "接口响应格式错误！")
            return None
        except Exception as e:
            messagebox.showerror("错误", f"接口调用异常：{str(e)}")
            return None

    def login_and_check(self):
        """登录并执行过站流程检测"""
        # 1. 验证表单
        if not self.validate_form():
            return

        # 2. 这里可添加用户登录逻辑（若需独立的用户认证，可扩展）
        # 示例：简单校验用户名密码（可替换为实际的用户认证接口）
        # username = self.username_var.get().strip()
        # password = self.password_var.get().strip()
        # if username != "xxx" or password != "xxx":
        #     messagebox.showerror("错误", "用户名或密码错误！")
        #     return

        # 3. 调用过站流程检测接口
        self.root.config(cursor="wait")  # 显示等待光标
        self.root.update()  # 更新界面

        response_data = self.call_check_api()

        self.root.config(cursor="")  # 恢复光标
        self.root.update()

        if not response_data:
            return

        # 4. 解析响应结果
        code = response_data.get("code", "")
        check_result = response_data.get("checkResult", "")
        message = response_data.get("message", "无描述信息")
        t_data = response_data.get("t", [])

        # 5. 反馈结果给用户
        if code == "SUCCESS":
            if check_result == "SUCCESS":
                messagebox.showinfo(
                    "成功",
                    f"过站流程校验成功！\n消息：{message}\n\n历史工序过站信息：\n{json.dumps(t_data, ensure_ascii=False, indent=2)}"
                )
            else:
                messagebox.warning(
                    "警告",
                    f"过站流程校验失败！\n消息：{message}\n\n历史工序过站信息：\n{json.dumps(t_data, ensure_ascii=False, indent=2)}"
                )
        else:
            messagebox.showerror(
                "失败",
                f"SN之前工序过站信息获取失败！\n消息：{message}"
            )

    def reset_form(self):
        """重置所有表单输入"""
        self.username_var.set("")
        self.password_var.set("")
        self.depart_id_var.set("")
        self.serial_number_var.set("")
        self.work_station_var.set("")
        self.mode_var.set("PROD")

        # 窗口居中
    # 窗口居中
    def center_window(self, window):
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry('{}x{}+{}+{}'.format(width, height, x, y))
