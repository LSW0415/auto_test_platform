import os
import re
from pathlib import Path
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD
import time

class TARGET_SELECTED(_RDI_CMD):
    def device_type_selected(component):
        global selected_value,target_path
        selected_value = component
        target_path = PATH_SELECT.target_path_selected()    

    # 获取与设备类型匹配的Python文件列表
    def get_matching_python_files():
        # 转换为小写进行不区分大小写的匹配
        device_keyword = selected_value.lower()
        
        # 获取当前目录下的所有Python文件
        python_files = [f for f in os.listdir(target_path) 
                       if os.path.isfile(os.path.join(target_path, f)) 
                       and f.endswith('.py')]
        
        # 使用正则表达式匹配包含设备关键词的文件
        matching_files = []
        for file in python_files:
            if re.search(device_keyword, file.lower()):
                file_name_without_py = str(Path(file))[:-3]  # 只返回文件名，不返回文件扩展名
                matching_files.append(file_name_without_py)
        return matching_files
    
class PATH_SELECT(object):
    @staticmethod
    def target_path_selected():
        # 展示本路径下的对应python文件
        #  当前目录路径
        current_dir = Path(__file__).resolve().parent # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\common\autoTest\sUI_home
        src_dir = current_dir.parents[2]  # 向上导航2级
        # 根据src_dir路径，获取
        # D:\Code\SelfMadeEquipmentMaintenance\RDI-V8.5.8.1\src\project\TEST所有py文件
        project_Test_dir = src_dir / 'project' / 'TEST'

        return project_Test_dir
    
        
    
