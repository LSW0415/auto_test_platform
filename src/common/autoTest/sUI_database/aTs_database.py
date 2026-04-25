import os
import sys
import requests
import json
from urllib.parse import urlparse,urlencode # 如果查询关键词是中文或其他特殊符号，则需要进行URL编码
from typing import Dict
from tkinter import messagebox
from datetime import datetime, timedelta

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

class DATABASE(object):
    def __init__(self):
        # 定义查询参数
        self.query_parameters = {
            "uid": "1",
            "snNumber": "EQ10000001",
            "date": "2025-09-16",    # 只能上传当天的文档，指定日期不会生效（当前的逻辑如此，后续根据需求情况与永琪进行修改）
        } 

        self.typeMap = {
            # 数字可以随意增加，由测试平台端进行解析
            "测试日志": 1,
            "测试脚本": 2,
            "memmap" : 3,
            "脚本配置": 4,
            "设备匹配": 5,
            "出厂报告":6,
        }

        # 部门服务器
        server_ip = "172.18.0.56"
        ip_port = ":10910"

        # 测试环境服务器
        # server_ip = "172.18.6.236"   
        # ip_port = ":8080"

        # server_ip = "172.18.6.236"   
        # ip_port = ":8080"
        

        # 定义请求的URL
        self.upload_record_url = "http://" + server_ip + ip_port + "/motoc/test/uploadTestLog"   # post 
        self.get_record_url    = "http://" + server_ip + ip_port + "/motoc/test/getTestFileUrl"   # get
        self.delete_record_url = "http://" + server_ip + ip_port + "/motoc/test/deleteTestLog"
        self.upload_test_file_url = "http://" + server_ip + ip_port +"/motoc/test/uploadTestFile"
        self.mathing_device_url = "http://" + server_ip + ip_port + "/motoc/test/getSn"
        self.upload_device_uid_url = "http://" + server_ip + ip_port + "/motoc/test/updateTestUid"
        self.login_url = "http://" + server_ip + ip_port + "/motoc/account/app/login"

        # 定义请求头
        # self.headers = {
        #     # 以网页请求为例
        #     "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        # }

    def getDrivceInfo(self,uid):
        global drivce_info_uid
        drivce_info_uid = uid

    def return_get_device_info(self):
        return drivce_info_uid

    # 通过接口获取设备的SN和PN，并与本地连接设备获取的SN和PN做对比
    def getOnlineSNandPN(self):
        pass

    # 发送GET请求 下载
    def send_get_request(self,device_uid,type,device_pn=None):
        # 格式化设备ID
        reformed_str = "-".join([device_uid[i:i+2] for i in range(0, len(device_uid), 2)])

        # 按照“year-month-day"格式化当前日期
        # 获取当前日期时间
        current_date = datetime.now()

        # 计算后一天的日期
        next_day = current_date + timedelta(days=2)
        
        # 按照未来一天为截止日期，以此来获取到历史数据
        formatted_date = "<" + next_day.strftime("%Y-%m-%d")

        parameters = {
            "pn": device_pn,
            "uid": reformed_str,
            "date":formatted_date,# 只支持">"、"<"，也可以只传日期字符串
            "type": self.typeMap[type]
        }
        # print(parameters)
        data_list= []

        try:
            # re_num = 1
            # print("第%d次请求" % re_num)
            # re_num += 1
            response = requests.get(
                url = self.get_record_url, 
                params=parameters, 
                timeout=(6000, 6000),  # (连接超时, 读取超时)
                allow_redirects=True)
            response_data = response.json()
            # print("get_record数据： %s" % response_data)
            # print(type(response_data))
            if response_data.get("status") == 200:
                data_list = response_data.get('data', [])  # 返回data列表，默认空列表
                # print("data_list : %s" % data_list)
                if not data_list:  # 如果data_list为空列表
                    messagebox.showwarning("提示","没有对应数据")
                else:
                # 处理  获取脚本
                    file_info = data_list[-1]   # 需要根据实际需要进行更改  -1的逻辑则获取最新的脚本
                    file_url = file_info.get("fileUrl")
                    # print(file_url)
                    # print(file_info)
                    if not file_url:  # 如果file_url为空
                        messagebox.showwarning("提示","没有获取到对应脚本文件URL")
                    else:
                        self.download_script(file_url)
                return data_list
            elif response_data.get("status") == 1002:  # 
                 print("massage : %s" % response_data.get("massage"))
                 data_list = []
            else:
                print(f"HTTP请求失败，状态码: {response.status_code}")

        except requests.exceptions.HTTPError as e:
            return messagebox.showwarning("AT-EGMP-获取脚本文件提示",f"HTTP错误: {str(e)}")
        except requests.exceptions.ConnectionError as e:
            print(f"连接错误：无法连接到服务器")
            print(f"详细原因：{str(e)}")
            # 可以进一步解析错误类型
            if "Name or service not known" in str(e):
                print("可能原因：域名无法解析（DNS错误）")
            elif "Connection refused" in str(e):
                print("可能原因：服务器拒绝连接（端口未开放或服务未启动）")
            elif "Network is unreachable" in str(e):
                print("可能原因：网络不可达（检查网络连接）")
            return messagebox.showwarning("AT-EGMP-获取脚本文件提示",f"连接错误: 无法连接到服务器")
        except requests.exceptions.Timeout:
            return messagebox.showwarning("AT-EGMP-获取脚本文件提示",f"超时错误: 请求超时")
        except json.JSONDecodeError:
            return messagebox.showwarning("AT-EGMP-获取脚本文件提示",f"解析错误: 服务器返回的不是JSON格式数据")
        except Exception as e:
            return messagebox.showwarning("AT-EGMP-获取脚本文件提示",f"发生错误: {str(e)}")

    
    # 发送请求 匹配设备
    def send_matching_devices_request(self,device_uid, pn, type):
        # 格式化设备ID
        reformed_str = "-".join([device_uid[i:i+2] for i in range(0, len(device_uid), 2)])

        # 按照“year-month-day"格式化当前日期
        # 获取当前日期时间
        current_date = datetime.now()

        # 计算后一天的日期
        next_day = current_date + timedelta(days=1)
        
        # 按照未来一天为截止日期，以此来获取到历史数据
        formatted_date = "<" + next_day.strftime("%Y-%m-%d")
        parameters = {
            "uid": reformed_str,
            "pn": pn,
            "date":formatted_date,# 只支持">"、"<"，也可以只传日期字符串
            "type": self.typeMap[type]
        }


        try:
            response = requests.get(
                url = self.mathing_device_url, 
                params=parameters, 
                timeout=(6000, 6000),  # (连接超时, 读取超时)
                allow_redirects=True)
            # print(response)
            response_data = response.json()
            if response_data.get("status") == 200:
                data_list = response_data.get('data', [])  # 返回data列表，默认空列表
                if not data_list:  # 如果data_list为空列表
                    messagebox.showwarning("提示","无法进行设备匹配")

                return (data_list)

            else:
                # 
                if response_data.get("status") == 1000:  # SN超限
                    messagebox.showwarning("SN超限", f"HTTP请求失败，{response_data['message']}")
                    return False
                elif response_data.get("status") == 404:  # 服务器当前没有对应UID
                    send_upload_uid_request = self.send_upload_uid_request(
                            device_uid = device_uid,
                            pn = pn,
                            sn = "CD123456789",
                            script_vision = 0,
                            request_type = type,
                            requirement_number = "20251103",
                        )
                    if send_upload_uid_request:  # 如果返回值为True 那么自动进行获取SN
                        response = requests.get(
                                url = self.mathing_device_url, 
                                params=parameters, 
                                timeout=(6000, 6000),  # (连接超时, 读取超时)
                                allow_redirects=True)
                        response_data = response.json()
                        if response_data.get("status") == 200:
                            data_list = response_data.get('data', [])  # 返回data列表，默认空列表
                            if not data_list:  # 如果data_list为空列表
                                messagebox.showwarning("提示","无法进行设备匹配")

                            return (data_list)
                elif response_data.get("status") == 1003:  # 没有匹配的PN
                    messagebox.showwarning("PN不匹配",f"{response_data['message']}。或者当前设备PN与数据库关联PN无法对应")                        

        except requests.exceptions.HTTPError as e:
            messagebox.showwarning("提示",f"HTTP错误: {str(e)}")
            return False
        except requests.exceptions.ConnectionError as e:
            print(f"连接错误：无法连接到服务器")
            print(f"详细原因：{str(e)}")
            # 可以进一步解析错误类型
            if "Name or service not known" in str(e):
                print("可能原因：域名无法解析（DNS错误）")
            elif "Connection refused" in str(e):
                print("可能原因：服务器拒绝连接（端口未开放或服务未启动）")
            elif "Network is unreachable" in str(e):
                print("可能原因：网络不可达（检查网络连接）")
            messagebox.showwarning("提示",f"连接错误: 无法连接到服务器")
            return False
        except requests.exceptions.Timeout:
            messagebox.showwarning("提示",f"超时错误: 请求超时")
            return False
        except json.JSONDecodeError:
            messagebox.showwarning("提示",f"设备匹配-解析错误: 服务器返回的不是JSON格式数据")
            return False
        except Exception as e:
            messagebox.showwarning("提示",f"发生错误: {str(e)}")
            return False


    # 发送GET请求 远程下载测试脚本
    def download_script(self,url):
        # 定义保存路径（当前目录下的src\project\TEST）
        save_dir = os.path.join(os.getcwd(), 'src', 'project', 'TEST')
        # 创建目录（如果不存在）
        os.makedirs(save_dir, exist_ok=True)

        # 从URL中提取并解析文件名
        parsed_url = urlparse(url)
        file_name = os.path.basename(parsed_url.path)
        cutting_script_name = file_name.split("【")[1].split("】")[1]
        # 拼接完整保存路径
        save_path = os.path.join(save_dir, cutting_script_name)
        
        # 下载脚本
        file_response = requests.get(url, stream=True)
        file_response.raise_for_status()

        # 保存脚本到本地
        with open(save_path, 'wb') as f:
            for chunk in file_response.iter_content(chunk_size=1024):
                if chunk:  # 过滤掉保持连接的空块
                    f.write(chunk)

    # 下载memmap到本地保存
    def download_memmap(self,file_name,save_path,url):
        # 拼接完整保存路径
        save_path = os.path.join(save_path, file_name)
        # 下载脚本
        file_response = requests.get(url, stream=True)
        file_response.raise_for_status()
        # 保存脚本到本地
        with open(save_path, 'wb') as f:
            for chunk in file_response.iter_content(chunk_size=1024):
                if chunk:  # 过滤掉保持连接的空块
                    f.write(chunk)

    def return_upload_url(self):
        return self.upload_record_url
    # 发送POST请求 上传数据
    def send_post_request(self,device_uid=None,pn=None,script_vision=None,request_type=None,file_path=None,sn=None, window=None,requirement_number=None):
        """
        向JSONPlaceholder API发送POST请求，创建一篇新文章
        JSONPlaceholder是一个用于测试的公开API，不会真正存储数据，但会返回模拟响应
        """

        temp_post_url = self.upload_test_file_url
        
        # print("device_uid %s\n" % device_uid, end='')
        # print(reformed_str)
        # print(pn)
        # print(sn)
        # print(script_vision)
        # print(request_type)
        # print(file_path)
        reformed_str = "-".join([device_uid[i:i+2] for i in range(0, len(device_uid), 2)])      

        # 要发送的JSON数据（POST请求体）
        temp_post_data: Dict[str, str] = {
            "uid": reformed_str,
            "pn": pn,
            "sn": sn,
            "status": script_vision,
            "type": self.typeMap[request_type],
            "demandNumber": requirement_number,
        }


        if file_path is not None:
            files: dict = {
                "file": open(file_path, "rb")
                }

        
        try:
            # 发送POST请求（将Python字典转为JSON字符串发送）
            response: Dict[str, str]= requests.post(
                url = temp_post_url,
                data = temp_post_data, #json.dumps(temp_post_data),  # 转换为JSON字符串
                files = files,
                timeout = (6000,6000)
            ).json()
            if response.get("status") != 200:
                messagebox.showwarning("提示",response,parent=window)
            else:
                messagebox.showinfo("提示","上传成功",parent=window)
                
            
            
            
        except requests.exceptions.HTTPError as e:
            return messagebox.showwarning("提示",f"HTTP错误: {str(e)}",parent=window)
        except requests.exceptions.ConnectionError:
            return messagebox.showwarning("提示",f"连接错误: 无法连接到服务器",parent=window)
        except requests.exceptions.Timeout:
            return messagebox.showwarning("提示",f"超时错误: 请求超时",parent=window)
        except json.JSONDecodeError:
            return messagebox.showwarning("提示",f"上传数据-解析错误: 服务器返回的不是JSON格式数据",parent=window)
        except Exception as e:
            return messagebox.showwarning("提示",f"发生错误: {str(e)}",parent=window)

    def send_upload_uid_request(self,device_uid=None,pn=None,script_vision=None,request_type=None,sn=None,requirement_number=None):
        """
        向JSONPlaceholder API发送POST请求，创建一篇新文章
        JSONPlaceholder是一个用于测试的公开API，不会真正存储数据，但会返回模拟响应
        """

        temp_post_url = self.upload_test_file_url
        reformed_str = "-".join([device_uid[i:i+2] for i in range(0, len(device_uid), 2)])
        
        # print(device_uid)
        # print(reformed_str)
        # print(pn)
        # print(sn)
        # print(script_vision)
        # print(request_type)
        # print(file_path)
        

        # 要发送的JSON数据（POST请求体）
        temp_post_data: Dict[str, str] = {
            "uid": reformed_str,
            "pn": pn,
            "status": script_vision,
            "type": self.typeMap[request_type],
            "demandNumber": requirement_number,
        }
        
        try:
            # 发送POST请求（将Python字典转为JSON字符串发送）
            response: Dict[str, str]= requests.post(
                url = temp_post_url,
                data = temp_post_data, #json.dumps(temp_post_data),  # 转换为JSON字符串
                timeout = (6000,6000)
            ).json()
            if response.get("status") != 200:
                messagebox.showwarning("提示-上传UID",response)
                return False
            else:
                # messagebox.showinfo("提示-上传UID","UID上传成功")
                return True
                
            
            
            
        except requests.exceptions.HTTPError as e:
            messagebox.showwarning("提示",f"HTTP错误: {str(e)}")
            return False
        except requests.exceptions.ConnectionError:
            messagebox.showwarning("提示",f"连接错误: 无法连接到服务器")
            return False
        except requests.exceptions.Timeout:
            messagebox.showwarning("提示",f"超时错误: 请求超时")
            return False
        except json.JSONDecodeError:
            messagebox.showwarning("提示",f"UID更新-解析错误: 服务器返回的不是JSON格式数据")
            return False
        except Exception as e:
            messagebox.showwarning("提示",f"发生错误: {str(e)}")
            return False


    # 发送DELETE请求 删除数据
    def send_delete_request(self):
        delete_params = {
            'repositoryId': 184
        }
        try:
            response = requests.delete(self.delete_record_url, params=delete_params, headers=self.headers)
            
            print("DELETE请求 响应结果:")
            print(response)
            print(response.json())
            print('-----------------')

        except requests.exceptions.HTTPError as e:
            return f"HTTP错误: {str(e)}"

    # 发送put请求 更新数据  上传脚本？
    def send_put_request(self,device_uid,file_path=None):
        put_params = {
            'uid' : device_uid,
            'repositoryId': 184
        }
        files = {
            "file": open(file_path, "rb")
        }
        try:
            response = requests.put(
                self.upload_record_url,
                params=put_params, 
                files=files)
            
            print("PUT请求 响应结果:")
            print(response)
            print(response.json())
            print('-----------------')

        except requests.exceptions.HTTPError as e:
            return f"HTTP错误: {str(e)}"


    # 登录权限
    def check_login_permission_request(self, username, password):
        """
        检查登录权限
        :param username: 用户名
        :param password: 密码
        :return: 登录结果字典，包含success和message字段
        """
        self.username = username
        self.password = password
        login_params = {
            'username': self.username,
            'password': self.password
        }
        
        # 确保headers已初始化
        if not hasattr(self, 'headers') or self.headers is None:
            self.headers = {
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        
        try:
            response = requests.post(
                self.login_url, 
                json=login_params,  # 使用json参数而不是params
                headers=self.headers)
            
            response.raise_for_status()  # 抛出HTTP错误
            
            result = response.json()
            print("登录权限 响应结果:")
            print(response)
            print(result)
            print('-----------------')
            
            # 保存登录状态和token
            if result.get('code') == 200 or result.get('success'):
                self.is_logged_in = True
                self.token = result.get('data', {}).get('token', '')
                # 更新headers以包含token
                if self.token:
                    self.headers['Authorization'] = f'Bearer {self.token}'
                return {"success": True, "message": "登录成功", "data": result}
            else:
                self.is_logged_in = False
                self.token = ""
                return {"success": False, "message": result.get('message', '登录失败'), "data": result}
                
        except requests.exceptions.HTTPError as e:
            self.is_logged_in = False
            self.token = ""
            return {"success": False, "message": f"HTTP错误: {str(e)}"}
        except Exception as e:
            self.is_logged_in = False
            self.token = ""
            return {"success": False, "message": f"登录异常: {str(e)}"}
    
    def get_login_status(self):
        """
        获取登录状态
        :return: 登录状态布尔值
        """
        return getattr(self, 'is_logged_in', False)
    
    def get_token(self):
        """
        获取登录token
        :return: token字符串
        """
        return getattr(self, 'token', '')
    
    def logout(self):
        """
        登出操作
        :return: None
        """
        self.is_logged_in = False
        self.token = ""
        if hasattr(self, 'headers') and 'Authorization' in self.headers:
            del self.headers['Authorization']



