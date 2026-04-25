import os
import zipfile
from tkinter import messagebox
from common.autoTest.sUI_database.aTs_database import DATABASE

class UNZIP_CONFIG(object):
    # 解压ZIP文件
    def unzip_file(self,zip_path,extract_dir=None, encoding='gbk'):
        """        
        参数:
            zip_path (str): ZIP文件的路径
            extract_dir (str, 可选): 解压后文件的存放目录，默认为ZIP文件所在目录
        """
        # 检查ZIP文件是否存在
        print(zip_path)
        if not os.path.exists(zip_path):
            # 不存在直接报错，避免后续错误
            raise FileNotFoundError(f"ZIP文件不存在: {zip_path}")
        
        # 如果未指定解压目录，默认使用ZIP文件所在目录
        if extract_dir is None:
            extract_dir = os.path.dirname(zip_path)
        
        # 创建解压目录（如果不存在）
        # os.makedirs(extract_dir, exist_ok=True)

        try:
            # 打开ZIP文件
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                # 遍历所有文件，手动处理文件名编码
                for file_info in zip_ref.infolist():
                    # 用指定编码解码文件名（解决乱码）
                    try:
                        file_name = file_info.filename.encode('cp437').decode(encoding)
                    except UnicodeDecodeError:
                        file_name = file_info.filename.encode('cp437').decode('utf-8', errors='replace')

                    # 将ZIP中可能存在的'/'转换为系统默认分隔符（如Windows的'\'）
                    file_name = file_name.replace('/', os.sep)
                    # 构建解压路径  避免重复目录
                    parent_directory_name = os.path.dirname(extract_dir)
                   
                    target_path = os.path.join(parent_directory_name, file_name)
                    # 确保父目录存在
                    if not file_info.is_dir():
                        # 如果是文件，先创建其父目录
                        parent_dir = os.path.dirname(target_path)
                        os.makedirs(parent_dir, exist_ok=True)  
                                         
                    with zip_ref.open(file_info) as source, open(target_path, 'wb') as target:
                        target.write(source.read())
                print(f"成功将文件解压到: {parent_directory_name}")
        except zipfile.BadZipFile:
            raise ValueError(f"无效的ZIP文件: {zip_path}")
        except Exception as e:
            print(f"解压过程出错: {str(e)}")
            raise Exception(f"解压过程出错: {str(e)}")
        
    # 下载脚本配置文件，以压缩包的形式保存
    def download_config(self, uid):
        db = DATABASE()
        config_zip_list = db.send_get_request(uid,"脚本配置")
        # 这里打印获取的配置文件压缩包信息
        # print(config_zip_list[-1])
        if config_zip_list == []:
            messagebox.showinfo("提示", "当前脚本无配置文件，请先上传对应配置文件！")
        else:
            # 自动将获取到的压缩包在对应路径下进行解压
            zip_file_path = config_zip_list[-1]["fileUrl"]  # 这是ZIP文件的实际路径  从服务器获取到的路径
            zip_file_name = os.path.basename(zip_file_path)
            folder_name = zip_file_name.rsplit(".", 1)[0]
            cutting_memamap_name = zip_file_name.split("【")[1].split("】")[1]
            # 本地保存路径
            save_cfg_dir = os.path.join(os.getcwd(), 'src', 'project', 'TEST')
            save_cfg_folder = os.path.join(save_cfg_dir, folder_name)
            # 目标ZIP文件本地完整路径
            local_zip_path = os.path.join(save_cfg_dir, cutting_memamap_name)
            # print(f"本地ZIP文件路径: {local_zip_path}")  # 本地ZIP文件路径: D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST\【203】_A_T_ITLA_CAL.zip
            # print(f"解压目标目录: {save_cfg_dir}")       # 解压目标目录: D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST
            self.unzip_file(local_zip_path,extract_dir=save_cfg_folder)

