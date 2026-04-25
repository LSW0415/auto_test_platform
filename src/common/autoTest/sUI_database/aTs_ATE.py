import os
import re
import requests
import json
import clr
import tkinter as tk
import urllib.request
import urllib.parse
import ssl
import time
import socket
from urllib.parse import urlparse,urlencode # 如果查询关键词是中文或其他特殊符号，则需要进行URL编码
from typing import Dict
from tkinter import messagebox
from datetime import datetime, timedelta
from tkinter import ttk, messagebox
from requests.auth import HTTPBasicAuth
from typing import Optional,List,Iterable
from enum import Enum
from http.cookiejar import CookieJar

# import instrument library
# 定位DLL的绝对路径
script_path = os.path.abspath(__file__)
# 获取脚本所在目录
script_dir = os.path.dirname(script_path)
# 向上回溯到项目根目录
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(script_dir)))

# 拼接DLL的完整路径
dll_dir = os.path.join(
    root_dir,
    "ATE_SPEC_packages",
    "Taclink.ATE.ITLA.SpecReader.0.0.1",
    "lib",
    "net40",
)
spec_reader_dll_dir = os.path.join(dll_dir, "Taclink.ATE.ITLA.SpecReader.dll")
spec_models_dll_dir = os.path.join(dll_dir, "Taclink.ATE.ITLA.Models.dll")
# 验证DLL文件是否存在
if not os.path.exists(dll_dir):
    raise FileNotFoundError(f"错误：未找到DLL文件，路径为：{dll_dir}")

try:
    clr.AddReference(spec_reader_dll_dir)
    clr.AddReference(spec_models_dll_dir)
    # # 确认DLL文件中的命名空间等信息
    # try:
    #     import System
    #     assembly = System.Reflection.Assembly.LoadFrom(spec_models_dll_dir)
        
    #     print("=== DLL中的所有命名空间 ===")
    #     for type_info in assembly.GetTypes():
    #         print(f"命名空间: {type_info.Namespace}")
        
    #     print("\n=== 唯一的命名空间列表 ===")
    #     namespaces = set()
    #     for type_info in assembly.GetTypes():
    #         if type_info.Namespace:
    #             namespaces.add(type_info.Namespace)
        
    #     for ns in sorted(namespaces):
    #         print(f"  {ns}")
            
    #     print("\n=== DLL中的所有类型 ===")
    #     for type_info in assembly.GetTypes():
    #         print(f"  {type_info.FullName}")
    # except ImportError as e:
    #     print(f"错误：查看DLL文件的内容出错，错误信息为：{e}")

    from Taclink.ATE.ITLA.SpecReader import *
    from Taclink.ATE.ITLA.Models import *

except Exception as e:
    print(f"错误：无法加载DLL文件，错误信息为：{e}")



'''
requests的各种请求示例
 r = requests.get('https://api.github.com/events')
 r = requests.post('http://httpbin.org/post', data = {'key':'value'})
 r = requests.put('http://httpbin.org/put', data = {'key':'value'})
 r = requests.delete('http://httpbin.org/delete')
 r = requests.head('http://httpbin.org/get')
 r = requests.options('http://httpbin.org/get')
'''

'''
http://172.18.7.72:10910/motoc/PNmanage/getTestLogUrl

'''

'''
MES 流程管控及测试数据上传
一、过站流程检测
二、测试结果（过站信息）上传MES
三、文件上传/文件下载查看
'''

class UserInfo():
    """用户信息类"""
    def __init__(self):
        self.user_name = None
        self.department_name = None
        self.department_id = None
        self.account_id = None
        self.email = None   
        self.app_roles = None  # 存储权限角色列表
    def to_dict(self):
        """将用户信息转换为字典"""
        return {
            "user_name": self.user_name,
            "department_name": self.department_name,
            "department_id": self.department_id,
            "account_id": self.account_id,
            "email": self.email,
            "app_roles": self.app_roles
        }

class ATE_REQUEST():
    def __init__(self):
        ATE_service_ip = "192.168.1.15"      # 无锡？
        ATE_chengdu_service_ip = "172.18.0.45"  # 成都
        ATE_chengdu_upload_ip = "172.18.0.54"   # 成都
        ATE_ip_port = ":8888"                # mes Service
        ATE_cas_ip_port = ":8443"
        ATE_upload_ip_port = ":8003"         # file service
        ATE_upload_chengdu_ip_port = ":9003" # file service
        ATE_cli_ip_port = ":8007"            # cli service
        ATE_chengdu_cli_ip_port = ":9005"    # cli service


        # 定义请求的URL
        # 过站流程检测
        # self.pre_process_flow_check_url = "https://" + ATE_service_ip + ATE_ip_port + "/process_log/preProcessCheck"   # post  preProcessFlowCheck
        self.pre_process_flow_check_url = "https://" + ATE_chengdu_service_ip + ATE_ip_port + "/process_log/preProcessFlowCheck"
        # 测试结果(过站信息)上传
        self.transit_pro_process_flow_url = "https://" + ATE_service_ip + ATE_ip_port + "/process_log/transitProProcessFlow"   # post
        # 文件上传
        self.upload_files_url = "https://" + ATE_service_ip + ATE_upload_ip_port + "/api/Upload/UploadFiles"   # post
        # 文件下载 将上述文件上传成功后响应数据中的“Path”传入该文件下载查看的 url 中便可对上传的 rtf 等格式的文件进行下载，对图片等进行查看。
        # /api/Download/DownloadFiles/{Path}
        self.download_files_url = "https://" + ATE_service_ip + ATE_upload_ip_port + "/api/Download/DownloadFiles/" # get

        # spec 区分成都和无锡的服务地址  
        # MES
        self.wuxi_set_mes_server = "https://" + ATE_service_ip + ATE_ip_port
        self.chengdu_set_mes_server = "https://" + ATE_chengdu_service_ip + ATE_ip_port
        # CAS
        self.wuxi_set_cas_server = "https://" + ATE_service_ip + ATE_cas_ip_port
        self.chengdu_set_cas_server = "https://" + ATE_service_ip + ATE_cas_ip_port
        # FILE
        self.wuxi_set_file_server = "https://" + ATE_service_ip + ATE_upload_ip_port
        self.chengdu_set_file_server = "https://" + ATE_chengdu_upload_ip + ATE_upload_chengdu_ip_port
        # CLI
        self.wuxi_set_cli_server = "https://" + ATE_service_ip + ATE_cli_ip_port
        self.chengdu_set_cli_server = "https://" + ATE_chengdu_service_ip + ATE_chengdu_cli_ip_port

        # SSO服务器
        self.cas_server = "https://192.168.1.15:8443/cas"
        self.const_user_agent = "CasHttpClient/1.0"

        # WIP表
        self.query_wip_url = "https://" + ATE_service_ip + ATE_ip_port +"/status/getStatusInfoBySn"   # https://192.168.1.15:8888/status/getStatusInfoBySn

        self._cookie_jar = CookieJar()  # 基础Cookie容器，也可使用LWPCookieJar（支持持久化）
        # self._cookie_jar = LWPCookieJar("cookies.txt")  # 如需持久化Cookie，可使用此方式\
        # 存储提起得ExecutionID
        self.execution_id = None
        # 登录状态标记
        self.is_logged_in = False

        self.login_is_success = False

        # 应用在权限系统上的名称
        self.const_application_name = "ITLA_Manual"

        #禁用SSL证书验证（解决CERTIFICATE_VERIFY_FAILED错误）  临时忽略 SSL 证书验证（开发 / 测试环境） 实际生产使用需要取消
        ssl._create_default_https_context = ssl._create_unverified_context

        self.user_info = UserInfo() # 用户信息对象

        # 存储获取的产线部门
        self.spec_departments = []

        # 忽略HTTPS证书警告（若接口使用自签名证书）
        # requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)
    # 登录界面 #######################################################
    def login_window(self, root):
        show_login_window = tk.Toplevel(root)
        show_login_window.title("登录界面")
        show_login_window.geometry("600x600")

        # 登录窗口置顶
        show_login_window.attributes('-topmost', True)
        # 禁止窗口调整大小，保证尺寸稳定
        show_login_window.resizable(False, False)
        # 调用居中方法：直接传入固定尺寸400x400，避免尺寸计算错误
        self.center_window(show_login_window, 400, 400)
        # 强制窗口渲染（关键：在添加组件前确保窗口尺寸已生效）
        show_login_window.update_idletasks()


        # 主框架：调整padx/pady，避免边距过大导致内容被压缩
        show_login_window_main_frame = ttk.Frame(show_login_window)
        show_login_window_main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 登录信息区域：优化padding，避免内部边距过大
        login_frame = ttk.LabelFrame(show_login_window_main_frame, text="用户登录", padding="15")
        # 调整pack的pady/padx，保证组件有足够的显示空间
        login_frame.pack(fill=tk.BOTH, expand=True, pady=15, padx=8)

        # ---- 用户名标签和输入框 ----
        username_label = ttk.Label(login_frame, text="用户名：")
        # 使用grid布局，更易对齐表单元素
        username_label.grid(row=0, column=0, sticky=tk.W, pady=10)
        self.username_var = tk.StringVar()  # 用于存储用户名输入
        username_entry = ttk.Entry(login_frame, textvariable=self.username_var, width=30)
        username_entry.grid(row=0, column=1, pady=10, padx=5)
        # 设置输入框焦点（可选）
        username_entry.focus()

        # ---- 密码标签和输入框 ----
        password_label = ttk.Label(login_frame, text="密　码：")
        password_label.grid(row=1, column=0, sticky=tk.W, pady=10)
        self.password_var = tk.StringVar()  # 用于存储密码输入
        # show="*" 实现密码隐藏显示
        password_entry = ttk.Entry(login_frame, textvariable=self.password_var, show="*", width=30)
        password_entry.grid(row=1, column=1, pady=10, padx=5)

        # ---- 按钮区域 ----
        button_frame = ttk.Frame(login_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=20)

        # 登录按钮
        login_btn = ttk.Button(
            button_frame, 
            text="登录", 
            command=lambda: self.check_login(show_login_window)  # 绑定登录校验方法
        )
        login_btn.pack(side=tk.LEFT, padx=10)

        # 重置按钮
        reset_btn = ttk.Button(
            button_frame, 
            text="重置", 
            command=self.reset_login  # 绑定重置方法
        )
        reset_btn.pack(side=tk.LEFT, padx=10)

        # 绑定窗口关闭事件（点击×号时触发） 这样即使是使用者点击了该窗口的×号，也会关闭整个程序
        def on_close():
            # 关闭整个程序（包括主窗口和所有子窗口）
            root.quit()  # 终止Tkinter事件循环
            root.destroy()  # 销毁所有窗口
            import sys
            sys.exit(0)  # 确保程序完全退出

        show_login_window.protocol("WM_DELETE_WINDOW", on_close)  # 绑定关闭事件到on_close函数

        # 设置窗口为模态：阻塞后续代码，直到窗口关闭
        show_login_window.grab_set()  # 捕获所有事件到该窗口
        root.wait_window(show_login_window)  # 等待窗口关闭后再继续

    def set_button_group_state(self, buttons, state,is_grid=None):
        """设置按钮组状态"""
        state_str = tk.NORMAL if state else tk.DISABLED
        for btn in buttons:
            btn.config(state=state_str)
            if is_grid == True:
                btn.config(state="normal")
            elif is_grid == False:
                btn.config(state="disabled")

    # 登录信息检查
    def check_login(self, window):
        """校验用户名和密码"""
        
        # 1.获取CAS登录必需的Execution令牌
        self.execution_id = self.get_execution_id(window)
        if self.execution_id is None:  # 获取失败
            messagebox.showerror("AT-ATE-CL错误", "获取ExecutionID失败！",parent=window)
            return False
        
        # print("ExecutionID:", self.execution_id)

        username = self.username_var.get().strip()
        password = self.password_var.get().strip()

        # 简单的非空校验
        if not username:
            messagebox.showerror("AT-ATE-CL错误", "请输入用户名！",parent=window)
            return False
        if not password:
            messagebox.showerror("AT-ATE-CL错误", "请输入密码！",parent=window)
            return False


        # self.pre_process_flow_check(window)
        # 构建POST请求，指向CAS登录接口
        build_post_request_result = self.build_post_request(username, password)   # 测试用 TG0071 123456
        if build_post_request_result is False:  # 构建失败
            messagebox.showerror("AT-ATE-CL错误", "登录失败",parent=window)
            return False
        else:
            messagebox.showinfo("AT-ATE-CL成功", "登录成功！",parent=window)
            self.login_is_success = True
            window.destroy()  # 关闭登录窗口

    def get_login_is_success(self):
        return self.login_is_success

    # 构建POST请求
    def build_post_request(self,user_name, password):
        try:
            # 2. 构建POST请求，指向CAS登录接口
            check_cas_login_url = f"{self.cas_server}/login"
            check_cas_login_request = urllib.request.Request(check_cas_login_url,method="POST")
            # 设置请求头
            check_cas_login_request.add_header("Content-Type", "application/x-www-form-urlencoded;charset=utf-8")
            check_cas_login_request.add_header("User-Agent", self.const_user_agent)
            # 请求超时时间
            check_cas_login_request_timeout = 20.0

            # 3. 拼接表单参数 过滤值为None
            check_cas_login_name_parameters = {
                "username": user_name,
                "password": password,
                "execution": self.execution_id,
                "_eventId": "submit",
                "geolocation": None,
                "submit": "Login"
            }

            # 过滤null值并编码参数
            check_cas_login_filter_params = {k: v for k, v in check_cas_login_name_parameters.items() if v is not None}
            # 使用urlencode自动编码
            check_cas_login_request_data = urllib.parse.urlencode(check_cas_login_filter_params).encode("utf-8")

            # 设置请求体长度
            check_cas_login_request.add_header("Content-Length", str(len(check_cas_login_request_data)))

            # 4. POST请求数据
            check_cas_login_request.data = check_cas_login_request_data

            # 发送请求
            opener = urllib.request.build_opener(
                        urllib.request.HTTPCookieProcessor(self._cookie_jar)
                    )
            with opener.open(check_cas_login_request, timeout=check_cas_login_request_timeout) as response:
                        # 6. 校验TGC Cookie（CAS登录成功的核心凭证）
                        tgc_cookie = next((c for c in self._cookie_jar if c.name == "TGC"), None)
                        if not tgc_cookie or not tgc_cookie.value:
                            # 账号密码错误：无TGC凭证
                            return False

                        # 7. 登录成功：标记状态+解析用户信息
                        self.is_logged_in = True

                        # 读取响应流
                        html = response.read().decode("utf-8", errors="ignore")
                        # print("登录后HTML内容：", html)  # 查看实际返回的HTML
                        if html:
                            self.UserInfo = self.parse_user_info(html)
                        else:
                            # 响应流为空，但TGC已获取，视为登录成功
                            pass

                        return True
        except urllib.error.HTTPError as e:
            # 捕获HTTP错误并读取响应内容
            error_detail = e.read().decode("utf-8", errors="ignore")
            # messagebox.showerror("AT-ATE-BPR-登录失败", f"服务器错误：{e.code}\n详情：{error_detail}")
            return False
        except Exception as e:
            # messagebox.showerror("AT-ATE-BPR-登录失败", f"请求错误：{str(e)}")
            return False
    
    def get_user_info(self) -> UserInfo:
        """
        获取用户信息
        :return: UserInfo对象
        """

        return self.UserInfo

    # 解析用户信息
    def parse_user_info(self, html: str) -> UserInfo:
        """
        解析用户信息（对应C#的ParseUserInfo方法）
        :param html: 登录成功后的响应HTML
        :return: UserInfo对象
        """
        user_info = UserInfo()
        # 可根据实际HTML结构调整正则表达式
        patterns = {
            "user_name": r'user_name.*?\[([^\]]+)\]',
            "department_name": r'depart_name.*?\[([^\]]+)\]',
            "department_id": r'depart_id.*?\[([^\]]+)\]',
            "account_id": r'account_id.*?\[([^\]]+)\]',
            "app_roles" : fr'<kbd>{self.const_application_name}</kbd></code></td>\s*<td class="mdc-data-table__cell">\s*<code><kbd>\[([^\]]+)\]</kbd>'
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)
            if match:
                # setattr(user_info, key, match.group(1).strip())
                value = match.group(1).strip()
                if key == self.const_application_name:
                    # 获取权限角色列表
                    user_info.app_roles = value.split(",") if value else []
                else:
                    setattr(user_info, key, value)
        # print("user_name:",user_info.user_name)
        # print("department_name:",user_info.department_name)
        # print("department_id:",user_info.department_id)
        # print("account_id:",user_info.account_id)
        # print("roles:", user_info.app_roles)
        return user_info

    # 从登录页面提取ExecutionID
    def get_execution_id(self,window) -> Optional[str]:

        try:
            # 拼接CAS登录URL
            cas_login_url = f"{self.cas_server}/login"

            # 创建Http请求对象
            cas_login_request = urllib.request.Request(cas_login_url)
            # 设置请求方法为POST
            cas_login_request.method = "GET"

            # 添加User-Agent（避免服务器拒绝爬虫请求）
            cas_login_request.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            
            # 使用Cookie容器（保持会话）
            opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(self._cookie_jar),
                # 跟踪重定向（默认会自动跟踪，但打印重定向信息）
                urllib.request.HTTPRedirectHandler()
                )
            
            # 发送请求
            with opener.open(cas_login_request, timeout=30) as response:
                # 打印响应信息（关键调试）
                # print(f"[调试] HTTP状态码：{response.status}")
                # print(f"[调试] 响应头：{dict(response.headers)}")
                # print(f"[调试] 最终访问的URL：{response.geturl()}")

                # 检查状态码（允许200和302，302可能是重定向到登录页）
                if response.status not in [200, 302]:
                    messagebox.showerror("AT-ATE-GEI错误", f"请求登录页面失败，状态码：{response.status}",parent=window)
                    return None

                # 读取响应内容
                html = response.read().decode("utf-8", errors="ignore").strip().replace("\r", " ")
                # print(f"[调试] 响应HTML长度：{len(html)} 字符")
                # print(f"[调试] 响应HTML字符：\n{html[:len(html)]}...")

                # ********** 适配不同CAS的正则表达式（多种匹配规则）**********
                # 匹配规则：兼容任意顺序的属性、任意空白符、有无闭合/
                # 匹配 <input ... name="execution" ... value="xxx" ...> 中的xxx
                pattern = r'<input[^>]*name=["\']execution["\'][^>]*value=["\']([\w-]+)["\'][^>]*>'
                match = re.search(pattern, html, re.IGNORECASE | re.DOTALL)

                if match:
                    execution_id = match.group(1)  # 提取分组1的内容
                    # print(f"[调试] 提取到ExecutionID：{execution_id}")
                    return execution_id
                else:
                    messagebox.showerror("AT-ATE-GEI错误", "未找到execution参数（HTML中无匹配的标签）",parent=window)
                    return None

                
        except urllib.error.URLError as ex:
            messagebox.showerror("AT-ATE-GEI错误", f"网络错误：{str(ex)}",parent=window)
            if hasattr(ex, 'reason'):
                messagebox.showerror("AT-ATE-GEI错误", f"无法访问URL：{ex.reason}",parent=window)
            return None
        except urllib.error.HTTPError as ex:
            messagebox.showerror("AT-ATE-GEI错误", f"HTTP错误：状态码 {ex.code}，原因 {ex.reason}",parent=window)
            return None
        except Exception as ex:
            messagebox.showerror("AT-ATE-GEI错误", f"获取execution失败：{str(ex)}",parent=window)
            return None
        except Exception as e:
            messagebox.showerror("AT-ATE-GEI错误", f"获取execution失败：{str(e)}",parent=window)
            return None
    def reset_login(self):
        """重置用户名和密码输入框"""
        self.username_var.set("")
        self.password_var.set("")
    #############################################################################
    # 窗口居中
    def center_window(self, window, width, height):
        """
        改进的居中方法：直接传入固定尺寸，避免尺寸覆盖
        :param window: 窗口对象
        :param width: 窗口宽度
        :param height: 窗口高度
        """
        # 获取屏幕宽高
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        # 计算居中坐标
        x = int((screen_width - width) / 2)
        y = int((screen_height - height) / 2)
        # 直接设置尺寸和位置，避免覆盖问题
        window.geometry(f"{width}x{height}+{x}+{y}")

    # 过站流程检测 发送请求 ###########################################
    def pre_process_flow_check(self, serial_number=""):

        pre_process_flow_check_post_data = {
            "depart_id": self.depart_id,
            "serial_number": serial_number,
            "work_station": self.work_station,
            "mode": self.pruduction_mode
        }
        # 基本参数验证
        if not all([self.depart_id, serial_number, self.work_station]):
            messagebox.showwarning("AT-ATE-提示", "部门编号、序列号和工作站均为必填项！")#  , parent=self.check_window
            return False

        # 验证mode参数
        if self.pruduction_mode not in ["PROD", "ECN"]:
            messagebox.showwarning("AT-ATE-提示", "模式参数必须为'PROD'或'ECN'！")
            return False

        try:
            # 构建请求URL
            url = self.mes_check_process_flow_url
            
            # 准备请求数据
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': self.const_user_agent
            }
            
            # 使用HTTP Basic Auth认证，用户名和密码都是"taclink"
            auth = HTTPBasicAuth('taclink', 'taclink')
            
            # 发送POST请求
            response = requests.post(
                url=url,
                json=pre_process_flow_check_post_data,
                headers=headers,
                auth=auth,
                verify=False,  # 禁用SSL证书验证（由于使用自签名证书）
                timeout=30
            )

            # 输出调试信息
            # print(f"状态码: {response.status_code}")
            # print(f"响应头: {dict(response.headers)}")
            # print(f"内容类型: {response.headers.get('content-type', 'unknown')}")
            # print(f"响应内容: {response.text}")
            # print(f"响应内容长度: {len(response.text)}")
            
            # 检查HTTP状态码
            response.raise_for_status()

            
            # 解析JSON响应
            response_json = response.json()
            
            # 检查响应中的code字段
            code = response_json.get("code")
            if code == "SUCCESS":
                # 检查具体的校验结果
                check_result = response_json.get("checkResult", "")
                if check_result == "SUCCESS":
                    messagebox.showinfo("AT-ATE-提示", "过站流程检测成功！允许过站。")
                    return response_json
                else:
                    message = response_json.get("message", "未知错误")
                    messagebox.showwarning("AT-ATE-提示", f"过站校验失败：{message}")
                    return False
            else:
                message = response_json.get("message", "未知错误")
                messagebox.showwarning("AT-ATE-提示", f"接口调用失败：{message}")
                return False
            
        except requests.exceptions.HTTPError as e:
            return messagebox.showwarning("AT-ATE-提示",f"HTTP错误: {str(e)}")
        except requests.exceptions.ConnectionError:
            return messagebox.showwarning("AT-ATE-提示",f"连接错误: 无法连接到服务器")
        except requests.exceptions.Timeout:
            return messagebox.showwarning("AT-ATE-提示",f"超时错误: 请求超时")
        except json.JSONDecodeError:
            return messagebox.showwarning("AT-ATE-提示",f"解析错误: 服务器返回的不是JSON格式数据")
        except Exception as e:
            return messagebox.showwarning("AT-ATE-提示",f"发生错误: {str(e)}")

    def process_flow_check_login_window(self, root):
        pre_process_flow_check_post_data: Dict[str, str] = {
            "depart_id": "",  # 你的部门编号
            "serial_number": "",  # 你的产品序列号
            "work_station": "",  # 你的当前工作站工序
            "mode": "PROD"  # 或"ECN"，根据实际生产模式选择
        }

        # 创建生产模式选择下拉列表元素
        mode_list = ["ECN", "PROD"]

        show_process_flow_check_login_window = tk.Toplevel(root)
        show_process_flow_check_login_window.title("登录界面")
        show_process_flow_check_login_window.geometry("600x600")

        # 登录窗口置顶
        show_process_flow_check_login_window.attributes('-topmost', True)
        # 禁止窗口调整大小，保证尺寸稳定
        show_process_flow_check_login_window.resizable(False, False)
        # 调用居中方法：直接传入固定尺寸400x400，避免尺寸计算错误
        self.center_window(show_process_flow_check_login_window, 400, 400)
        # 强制窗口渲染（关键：在添加组件前确保窗口尺寸已生效）
        show_process_flow_check_login_window.update_idletasks()

        # 主框架：调整padx/pady，避免边距过大导致内容被压缩
        show_login_window_main_frame = ttk.Frame(show_process_flow_check_login_window)
        show_login_window_main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # 登录信息区域：优化padding，避免内部边距过大
        login_frame = ttk.LabelFrame(show_login_window_main_frame, text="用户、工序、生产", padding="15")
        # 调整pack的pady/padx，保证组件有足够的显示空间
        login_frame.pack(fill=tk.BOTH, expand=True, pady=15, padx=8)

        # ---- 用户名标签和输入框 ----
        username_label = ttk.Label(login_frame, text="用户名：")
        # 使用grid布局，更易对齐表单元素
        username_label.grid(row=0, column=0, sticky=tk.W, pady=10)
        self.username_var = tk.StringVar(value="taclink")  # 用于存储用户名输入
        username_entry = ttk.Entry(login_frame, textvariable=self.username_var, width=30)
        username_entry.grid(row=0, column=1, pady=10, padx=5)
        # 设置输入框焦点（可选）
        username_entry.focus()

        # ---- 密码标签和输入框 ----
        password_label = ttk.Label(login_frame, text="密　码：")
        password_label.grid(row=1, column=0, sticky=tk.W, pady=10)
        self.password_var = tk.StringVar(value="taclink")  # 用于存储密码输入
        # show="*" 实现密码隐藏显示
        password_entry = ttk.Entry(login_frame, textvariable=self.password_var, show="*", width=30)
        password_entry.grid(row=1, column=1, pady=10, padx=5)

        # 过站工序
        work_station_label = ttk.Label(login_frame, text="当前工序：")
        work_station_label.grid(row=2, column=0, sticky=tk.W, pady=10)
        self.work_station_var = tk.StringVar(value="PCBA校准")  # 用于存储工序名称
        work_station_entry = ttk.Entry(login_frame, textvariable=self.work_station_var, width=30, state="readonly")
        work_station_entry.grid(row=2, column=1, pady=10, padx=5)

        # 部门映射字典
        self.wuxi_department_id = {
            "EDFA车间": "10101",
            "TO车间": "10102",
            "SMT车间": "10103",
            "低速光器件车间": "1010403",
            "高速光器件车间": "1010407",
            "低速光模块车间": "1010501",
            "高速光模块车间": "1010509",
            "PON车间": "1010510",
            "相干模块车间": "10108",
            "子系统工程部": "10109",
        }
        self.chengdu_department_id = {
            "模块车间": "20402",
            "器件车间": "20401", 
        }

        # 地点选择
        department_select_label = ttk.Label(login_frame, text="部门选择：")  
        department_select_label.grid(row=3, column=0, sticky=tk.W, pady=5)

        self.department_place_var = tk.StringVar()
        department_place_entry = ttk.Combobox(
            login_frame, 
            values=["无锡", "成都"], 
            textvariable=self.department_place_var,
            width=28,
            state="readonly",
        )
        department_place_entry.grid(row=3, column=1, pady=2, padx=5)
        department_place_entry.current(1)

        # 部门名称选择
        self.department_id_var = tk.StringVar()
        self.department_id_combo = ttk.Combobox(
            login_frame, 
            textvariable=self.department_id_var,
            width=28,
            state="readonly",
        )
        self.department_id_combo.grid(row=4, column=1, pady=2, padx=5)

        # 生产模式
        self.production_mode_var = tk.StringVar()
        self.production_mode_combo = ttk.Combobox(
            login_frame, 
            values=mode_list, 
            textvariable=self.production_mode_var,
            width=28,
            state="readonly",
        )
        self.production_mode_combo.grid(row=5, column=1, pady=2, padx=5)
        self.production_mode_var.set(mode_list[0])

        # 绑定地点选择变化事件
        self.department_place_var.trace('w', self.on_location_change)
        # 初始化部门ID下拉列表
        self.update_department_ids()

        # ---- 按钮区域 ----
        button_frame = ttk.Frame(login_frame)
        button_frame.grid(row=6, column=0, columnspan=4, pady=20, padx=10)

        # 登录按钮
        login_btn = ttk.Button(
            button_frame, 
            text="登录", 
            command=lambda: self.check_process_flow_login(show_process_flow_check_login_window)  # 绑定登录校验方法
        )
        login_btn.pack(side=tk.LEFT, padx=10)

        # 重置按钮
        reset_btn = ttk.Button(
            button_frame, 
            text="重置", 
            command=self.reset_login  # 绑定重置方法
        )
        reset_btn.pack(side=tk.LEFT, padx=10)

        # 绑定窗口关闭事件（点击×号时触发） 这样即使是使用者点击了该窗口的×号，也会关闭整个程序
        def on_close():
            # 关闭整个程序（包括主窗口和所有子窗口）
            root.quit()  # 终止Tkinter事件循环
            root.destroy()  # 销毁所有窗口
            import sys
            sys.exit(0)  # 确保程序完全退出

        show_process_flow_check_login_window.protocol("WM_DELETE_WINDOW", on_close)  # 绑定关闭事件到on_close函数

        # 设置窗口为模态：阻塞后续代码，直到窗口关闭
        show_process_flow_check_login_window.grab_set()  # 捕获所有事件到该窗口
        root.wait_window(show_process_flow_check_login_window)  # 等待窗口关闭后再继续

    def on_location_change(self, *args):
        """
        当地点选择改变时触发的回调函数
        """
        self.update_department_ids()

    def update_department_ids(self):
        """
        更新部门ID下拉列表的内容
        """
        selected_location = self.department_place_var.get()
        
        if selected_location == "无锡":
            departments = list(self.wuxi_department_id.keys())
            self.department_id_combo['values'] = departments
            if departments:
                self.department_id_combo.current(0)
        elif selected_location == "成都":
            departments = list(self.chengdu_department_id.keys())
            self.department_id_combo['values'] = departments
            if departments:
                self.department_id_combo.current(0)

    def get_selected_department_id(self):
        """
        获取选中的部门ID（数字）
        """
        selected_location = self.department_place_var.get()
        selected_department = self.department_id_var.get()
        
        # 切换网络地址  注意区分成都或者无锡
        if selected_location == "无锡":
            self.mes_check_process_flow_url = self.wuxi_set_mes_server + "/process_log/preProcessFlowCheck"
            self.mes_wip_info_url = self.wuxi_set_mes_server + "/status/getSnWipInfo"
            self.mes_transit_pro_process_flow_url = self.wuxi_set_mes_server + "/process_log/transitProProcessFlow"
            return self.wuxi_department_id.get(selected_department, "")
        elif selected_location == "成都":
            self.mes_check_process_flow_url = self.chengdu_set_mes_server + "/process_log/preProcessFlowCheck"
            self.mes_wip_info_url = self.chengdu_set_mes_server + "/status/getSnWipInfo"
            self.mes_transit_pro_process_flow_url = self.chengdu_set_mes_server + "/process_log/transitProProcessFlow"
            return self.chengdu_department_id.get(selected_department, "")
        
        return ""
    def check_process_flow_login(self, window):
        """处理过站流程检测的登录验证"""
        global username,password,work_station,depart_id,depart_place,pruduction_mode
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        self.work_station = self.work_station_var.get()   # 工站
        self.depart_id = self.get_selected_department_id() # 部门ID
        self.depart_place = self.department_place_var.get()
        self.pruduction_mode = self.production_mode_var.get()

        self.check_window = window

        # print("用户名：", username)
        # print("密码：", password)
        # print("工作站：", work_station)
        # print("部门ID：", depart_id)
        # print("部门地点：", depart_place)

        # 简单的非空校验
        if not username:
            messagebox.showerror("AT-ATE-错误", "请输入用户名！", parent=window)
            return False
        if not password:
            messagebox.showerror("AT-ATE-错误", "请输入密码！", parent=window)
            return False
        
        # 如果用户名和密码都是"taclink"，则执行过站流程检测
        if username == "taclink" and password == "taclink":
            messagebox.showinfo("AT-ATE-提示", "用户登录成功", parent=window)
            window.destroy()
        else:
            messagebox.showerror("AT-ATE-错误", "用户名或密码错误！", parent=window)

    # SPEC检测 ######################################################
    def spec_init(self):
        class Location(Enum):
            wu_xi = 1
            cheng_du = 2
        class spec_mode(Enum):
            PROD = 1
            ECN = 2
            ENG = 3
        
        class inner_location:
            def __init__(self):
                self.Location: Location = None
                self.Name: str = ""

            def __str__(self) -> str:
                return self.Name
        class inner_location_spec_mode:
            def __init__(self):
                self.SpecMode: spec_mode = None
                self.SpecModeName: str = ""

            def __str__(self) -> str:
                return self.SpecModeName
            
        # 初始化静态集合
        locations: List[inner_location] = [
            inner_location() for _ in range(2)
        ]
        locations[0].Location = Location.wu_xi
        locations[0].Name = "无锡"
        locations[1].Location = Location.cheng_du
        locations[1].Name = "成都"
            
        spec_modes: List[inner_location_spec_mode] = [
            inner_location_spec_mode() for _ in range(3)
        ]
        spec_modes[0].SpecMode = spec_mode.PROD
        spec_modes[0].SpecModeName = "PROD"
        spec_modes[1].SpecMode = spec_mode.ECN
        spec_modes[1].SpecModeName = "ECN"
        spec_modes[2].SpecMode = spec_mode.ENG
        spec_modes[2].SpecModeName = "ENG"


        return Location, spec_mode, inner_location, locations, spec_modes

    # SPEC UI布局
    def spec_select_box(self, root):
        ate_location, ate_spec_mode, ate_inner_location, locations, spec_modes = self.spec_init()
            
        # 创建一个主框架来统一使用grid布局
        spec_select_main_frame = ttk.Frame(root)
        spec_select_main_frame.grid(row=0, column=3, padx=5, pady=5, sticky="w")
        # 配置列权重，使控件能够随窗口大小调整
        spec_select_main_frame.grid_rowconfigure(1, weight=1)
        spec_select_main_frame.grid_columnconfigure(0, weight=1)
        spec_select_main_frame.grid_columnconfigure(1, weight=1)
        spec_select_main_frame.grid_columnconfigure(2, weight=1)
        spec_select_main_frame.grid_columnconfigure(3, weight=1)
        spec_select_main_frame.grid_columnconfigure(4, weight=1)
        spec_select_main_frame.grid_columnconfigure(5, weight=1)
        spec_select_main_frame.grid_columnconfigure(6, weight=1)

        ttk.Label(spec_select_main_frame, text="工作站：").grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.datasource = ttk.Combobox(spec_select_main_frame,state="readonly")
        self.datasource.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(spec_select_main_frame, text="生产模式：").grid(row=0, column=2, padx=10, pady=10, sticky="w")
        self.specmode = ttk.Combobox(spec_select_main_frame,state="readonly")
        self.specmode.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        self.workshop_list = ttk.Combobox(spec_select_main_frame,state="readonly")
        self.workshop_list.grid(row=0, column=5, padx=5, pady=5, sticky="w")

        self.locations = locations
        self.spec_modes = spec_modes

        self.bind_data()

        # ---- 按钮区域 (使用grid) ----
        # 确认按钮
        sepc_confirm_btn = ttk.Button(
            spec_select_main_frame, 
            text="确认", 
            command=lambda: self.spec_confirm()  # 车间列表
        )
        sepc_confirm_btn.grid(row=0, column=4, padx=5, pady=5, sticky="w")
          

        # SPEC检查按钮
        spec_confirm_reset_btn = ttk.Button(
            spec_select_main_frame, 
            text="SPEC检查", 
            command=lambda: self.ate_spec_check()
        )
        spec_confirm_reset_btn.grid(row=0, column=6, padx=5, pady=5, sticky="w")
    # 绑定数据源
    def bind_data(self):
        # 1. 提取数据源的显示文本（如“无锡”“PROD”）
        location_names = [str(loc) for loc in self.locations]
        spec_mode_names = [str(sm) for sm in self.spec_modes]

        # 2. 为下拉列表绑定数据源（tkinter的ttk.Combobox通过['values']赋值）
        self.datasource['values'] = location_names
        self.specmode['values'] = spec_mode_names

        self.datasource.current(0)
        self.specmode.current(0)

    # 获取下拉列表选中的值
    def get_selected_value(self,combobox_data_source,combobox_spec_mode):
        self.data_source_selected_value = combobox_data_source.get()
        self.spec_mode_names = combobox_spec_mode.get()

        # print(f"你选中的值是：{self.data_source_selected_value}")
        # print(f"你选中的值是：{self.spec_mode_names}")


    # SPEC验证
    def spec_confirm(self):
        
        workshops_list = self.get_all_workshop_list()
        # 'depart_id': '1010501', 
        # 'depart_name': '低速光模块车间', 
        # 'state': True, 
        # 'crdate': '2022-12-09 15:34:59', 
        # 'depart_id_fd': '1012.01'
        self.spec_departments = []
        if isinstance(workshops_list, list) and workshops_list:
            for workshop in workshops_list:
                # 打印关键信息
                # print(f"  部门ID: {workshop.get('depart_id', '未知')}")
                # print(f"  部门名称: {workshop.get('depart_name', '未知')}")
                # print(f"  状态: {'启用' if workshop.get('state', False) else '禁用'}")
                # print(f"  创建日期: {workshop.get('crdate', '未知')}")
                # print("-" * 30)
                # 判断部门是否启用
                if workshop.get('state',True):
                    self.spec_departments.append(workshop.get('depart_name'))
        workshop_names = [str(ws) for ws in self.spec_departments]
        self.workshop_list['values'] = workshop_names
    # SPEC检查  获取数据  列出数据
    def ate_spec_check(self):
        # 获取模块PCB的PN 进行比对
        # 获取WIP列表
        self.ate_query_wip_list(self.serial_number)

    def ui_to_ate_pn(self, pn):
        self.serial_number = pn
    # 获取WIP表 serial_number = PN
    def ate_query_wip_list(self,serial_number):
        # 通过拼接的路径
        url = self.query_wip_url
        # 定义WIP表的参数字典
        wip_params = {
            "serial_number": self.spec_departments,  # serial_number
            "include_ext": True
        }

        if not self.spec_departments or len(self.spec_departments) == 0:
            messagebox.showwarning("AT-ATE-WIP-提示", "请先选择车间！")
            return False

        # 发送GET请求
        try:
            if wip_params:
                # 使用urllib.parse构建查询字符串
                query_string = urllib.parse.urlencode(wip_params)
                request_url = f"{url}?{query_string}"

            # 创建请求对象
            req = urllib.request.Request(request_url)
            req.method = "GET"
            req.add_header("User-Agent", self.const_user_agent)
            req.add_header("Accept", "text/html, application/xhtml+xml, */*")
            # 请求超时时间
            timeout = 60 # 60秒=60000毫秒

            # 创建opener并配置cookie处理
            print(self._cookie_jar)
            opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(self._cookie_jar),
                urllib.request.HTTPHandler(), # 处理重定向
                )
            
            with opener.open(req,timeout=timeout) as response:
                # 读取响应流
                response_data = response.read()
                if response_data is None:
                    raise Exception("Response is null.")
                
                # 解码响应内容
                response_text = response_data.decode('utf-8').strip()
                
                # 去除可能的引号（如果存在）
                if response_text.startswith('"') and response_text.endswith('"'):
                    response_text = response_text[1:-1]
                
                # 解析JSON
                import json
                result = json.loads(response_text)
                print(result)
                return result

        except requests.exceptions.HTTPError as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"HTTP错误: {str(e)}")
            return False
        except requests.exceptions.ConnectionError as e:
            print(f"连接错误: {str(e)}")
            messagebox.showwarning("AT-ATE-WIP-提示", f"连接错误: {str(e)}")
            return False
        except requests.exceptions.Timeout as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"请求超时: {str(e)}")
            return False
        except requests.exceptions.RequestException as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"请求错误: {str(e)}")
            return False
        except json.JSONDecodeError as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"JSON解析错误: {str(e)}")
            return False


    # 获取车间列表
    def get_all_workshop_list(self):
        # 检查用户是否已登录
        if not self.login_is_success:
            messagebox.showwarning("AT-ATE-提示", "用户未登录，请先登录！")
            return False
        
        self.get_selected_value(self.datasource,self.specmode)
        
        # 获取的前提是需要用户登录验证通过
        get_workshop_path = f"/department/getAllDepartName"
        if self.data_source_selected_value == "无锡":
            get_workshop_url = f"{self.wuxi_set_mes_server}{get_workshop_path}"
        elif self.data_source_selected_value == "成都":
            get_workshop_url = f"{self.chengdu_set_mes_server}{get_workshop_path}"       
        

        try:
            # 使用urllib来更好地控制请求行为，模仿C#代码
            import urllib.request
            import urllib.error
            from urllib.parse import urlencode
            
            # 构建请求URL（暂时不添加查询参数）
            request_url = get_workshop_url
            
            # 创建请求对象
            req = urllib.request.Request(request_url)
            req.method = 'GET'
            
            # 设置请求头，模仿C#代码
            req.add_header("User-Agent", self.const_user_agent)
            req.add_header("Accept", "text/html, application/xhtml+xml, */*")
            
            # 创建opener并配置cookie处理和重定向处理
            opener = urllib.request.build_opener(
                urllib.request.HTTPCookieProcessor(self._cookie_jar),
                urllib.request.HTTPRedirectHandler()  # 允许重定向处理
            )
            
            # 发送请求
            with opener.open(req, timeout=60) as response:
                response_data = response.read()
                response_text = response_data.decode('utf-8')
                content_type = response.headers.get('content-type', '')
                
                # print(f"响应状态码: {response.status}")
                # print(f"响应内容类型: {content_type}")
                # print(f"响应内容长度: {len(response_text)}")
                
                # 尝试解析JSON
                try:
                    import json
                    # 清理响应文本（去除首尾引号，如果存在）
                    cleaned_response = response_text.strip()
                    if cleaned_response.startswith('"') and cleaned_response.endswith('"'):
                        cleaned_response = cleaned_response[1:-1]
                    
                    
                    result = json.loads(cleaned_response)
                    
                    # 检查响应格式
                    if isinstance(result, dict):
                        if result.get("code") != "SUCCESS":
                            error_message = result.get('message', '未知错误')
                            messagebox.showwarning("AT-ATE-提示", f"获取车间信息失败: {error_message}")
                            return False
                        
                        # 获取车间数据
                        workshop_data = result.get("t", [])
                        if not workshop_data:
                            messagebox.showinfo("AT-ATE-提示", "未获取到车间数据")
                            return []
                        
                        # 按照部门ID进行排序
                        sorted_data = sorted(workshop_data, key=lambda x: x.get("departId", ""))
                        # messagebox.showinfo("AT-ATE-提示", f"成功获取到 {len(sorted_data)} 个车间信息")
                        return sorted_data
                    else:
                        messagebox.showwarning("AT-ATE-提示", f"服务器返回非预期格式: {type(result)}")
                        return False
                        
                except json.JSONDecodeError as json_err:
                    messagebox.showwarning("AT-ATE-提示", f"解析JSON响应失败: {str(json_err)}")
                    print(f"响应内容: {response_text[:500]}...")
                    return False

        except urllib.error.HTTPError as e:
            error_data = e.read().decode('utf-8') if e.readable() else ''
            messagebox.showwarning("AT-ATE-提示", f"HTTP错误 {e.code}: {e.reason}\n{error_data[:300]}")
            return False
        except urllib.error.URLError as e:
            messagebox.showwarning("AT-ATE-提示", f"URL错误: {str(e.reason)}")
            return False
        except Exception as e:
            messagebox.showwarning("AT-ATE-提示", f"获取车间列表发生未知错误: {str(e)}")
            return False
    #################################################################

    # 测试结果(过站信息)上传 MES ######################################################

    def transmit_params(self):
        global global_depart_id,global_pruduction_mode,global_work_station,global_upload_test_result_url
        global_depart_id = self.depart_id
        global_pruduction_mode = self.pruduction_mode
        global_work_station = self.work_station
        global_upload_test_result_url = self.mes_transit_pro_process_flow_url

        
    # 当前工序的测试结果  
    # test_result 测试结果  必填
    # test_comments 测试结果描述(成功可以不填，失败则主要填写失败原因)  选填
    # test_duration 测试时长     选填
    # test_result_data 测试数据  选填
    def auto_upload_test_result(self,serial_number,test_result,test_comments, test_duration,test_result_data):
        # 构造请求数据
        # 读取本电脑的设备名称
        current_computer_name = socket.gethostname()
        post_data = { 
        "depart_id": global_depart_id,           # 获得部门ID       必填
        "serial_number": serial_number,   # 获得产品序列号   必填
        "process": "PCBA校准",            # 工站名称         必填
        "result": test_result,            # 测试结果         必填
        "mode": global_pruduction_mode,          # 生产模式         必填
        "comments": test_comments,        # 测试结果描述(成功可以不填，失败则主要填写失败原因)  选填
        "duration": test_duration,        # 测试时长         选填
        "result_data": test_result_data,  # 测试数据         选填
        "station": current_computer_name,          # 作业工位    电脑的设备名称     必填
        "operator": "Taclink",            # 作业人员         必填
        "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")     # 创建时间 
        }
        upload_test_result_url = global_upload_test_result_url        
         # 参数校验
        if not serial_number:
            messagebox.showerror("AT-ATE-错误", "产品序列号不能为空！")# , parent=window
            return False
        if test_result is None:
            messagebox.showerror("AT-ATE-错误", "测试结果不能为空！")  #, parent=window
            return False

        try:
            # 发送POST请求
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': 'CasHttpClient/1.0',
            }
            auth = HTTPBasicAuth('taclink', 'taclink')

            response = requests.post(
                url=upload_test_result_url,
                json=post_data,
                headers=headers,
                auth=auth,
                verify=False,
                timeout=30
            )

            # 检查HTTP状态码
            response.raise_for_status()

            # 解析JSON响应
            result_json = response.json()

            # 判断是否成功
            if result_json.get("code") == "SUCCESS":
                messagebox.showinfo("AT-ATE-成功", f"SN {serial_number} 过站信息上传成功！")  # , parent=window
                return True
            else:
                message = result_json.get("message", "未知错误")
                messagebox.showwarning("AT-ATE-失败", f"SN {serial_number} 上传失败：{message}") #, parent=window
                return False

        except requests.exceptions.HTTPError as e:
            messagebox.showwarning("AT-ATE-提示", f"HTTP错误: {str(e)}")  # , parent=window
            return False
        except requests.exceptions.ConnectionError:
            messagebox.showwarning("AT-ATE-提示", "连接错误: 无法连接到服务器")  # , parent=window
            return False
        except requests.exceptions.Timeout:
            messagebox.showwarning("AT-ATE-提示", "请求超时")   #, parent=window
            return False
        except json.JSONDecodeError:
            messagebox.showwarning("AT-ATE-提示", "解析错误: 服务器返回的不是合法JSON格式")  # , parent=window
            return False
        except Exception as e:
            messagebox.showwarning("AT-ATE-提示", f"发生未知错误: {str(e)}")   # , parent=window
            return False

    #################################################################################



    # 产品WIP信息获取 ################################################################
    def send_wip_info_request(self, serial_number):
        """
        发送WIP信息请求
        :param serial_number: 产品序列号
        :return: WIP信息字典或None
        """
        # 验证参数
        if not serial_number:
            messagebox.showwarning("AT-ATE-WIP-提示", "产品序列号不能为空！")
            return None
        
        if not hasattr(self, 'depart_id') or not self.depart_id:
            messagebox.showwarning("AT-ATE-WIP-提示", "部门ID未设置！")
            return None
        
        if not hasattr(self, 'mes_wip_info_url') or not self.mes_wip_info_url:
            messagebox.showwarning("AT-ATE-WIP-提示", "WIP信息接口URL未设置！")
            return None

        # 请求参数（必传参数是serial_number和depart_id）
        get_wip_info_params = {
            "serial_number": serial_number,
            "depart_id": self.depart_id
        }

        try:
            # 设置请求头
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': self.const_user_agent
            }
            
            # 如果需要认证，添加认证信息
            auth = HTTPBasicAuth('taclink', 'taclink')

            # 发送GET请求
            response = requests.get(
                url = self.mes_wip_info_url, 
                params=get_wip_info_params,
                headers=headers,
                auth=auth,
                verify=False,  # 禁用SSL证书验证（由于使用自签名证书）
                timeout=30
            )

            # 检查HTTP状态码
            response.raise_for_status()

            # 解析JSON响应
            result_json = response.json()

            # 检查响应中的code字段
            code = result_json.get("code")
            if code == "SUCCESS":
                # 获取WIP信息
                wip_info = result_json.get("t", {})
                return wip_info
            else:
                message = result_json.get("message", "未知错误")
                messagebox.showwarning("AT-ATE-提示", f"WIP信息获取失败：{message}")
                return None

        except requests.exceptions.HTTPError as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"HTTP错误: {str(e)}")
            return None
        except requests.exceptions.ConnectionError:
            messagebox.showwarning("AT-ATE-WIP-提示", "连接错误: 无法连接到服务器")
            return None
        except requests.exceptions.Timeout:
            messagebox.showwarning("AT-ATE-WIP-提示", "请求超时")
            return None
        except requests.exceptions.RequestException as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"请求错误: {str(e)}")
            return None
        except json.JSONDecodeError:
            messagebox.showwarning("AT-ATE-WIP-提示", "解析错误: 服务器返回的不是JSON格式数据")
            return None
        except Exception as e:
            messagebox.showwarning("AT-ATE-WIP-提示", f"发生未知错误: {str(e)}")
            return None


    #################################################################################


    # 文件上传查看 ###################################################################
    
    # 文件上传
    def auto_upload_file(self):
        pass
    
    # 文件下载

    #################################################################################

