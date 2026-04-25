import os
import pandas as pd

class GENERATE_REPORT(object):
    
        
    def name_capture(self,name):
        # 原始字符串
        original_name = name

        # 第一步：去除.xlsx后缀，截取"7100C_CD20032590012_0728_1626"
        # 先去除后缀
        report_file_name = original_name.rsplit('.', 1)[0]  # 结果: "OPM-7100C_CD20032590012_0728_1626"

        # 第二步：从name中截取"0728_1626"
        # 按下划线分割后取最后两部分
        time_parts = report_file_name.split('_')[-2:]  # 结果: ["0728", "1626"]
        record_time = '_'.join(time_parts)  # 结果: "0728_1626"

        return report_file_name,record_time
    
    def get_device_PN(self,PN):
        global get_device_PN
        get_device_PN = PN
    def get_device_PN_return(self):
        return get_device_PN

    def get_device_SN(self,SN):
        global get_device_SN
        get_device_SN = SN
    def get_device_SN_return(self):
        return get_device_SN

    def get_device_name(self,name):
        original_name = name
        # 截取第二个“_”之前的字符串，做为设备名
        device_name = original_name.split('_', 2)[0]  

        return device_name
    
    def get_vendor_name(self, VN):
        global vendor_name
        vendor_name = VN
    def get_vendor_name_return(self):
        return vendor_name

    # 'toTaskName', 
    def get_cell_content(self,path,row,col):  # row 行  col 列
        # 方法1: 使用pandas（适合快速读取）
        # 只读取需要的行列以提高效率
        df = pd.read_excel(
            path,
        )
        # 获取B10的值（行索引8，列索引1，因为只读取了B列）
        cell_value = df.iloc[row, col]

        # print("单元格的值为： %s" % cell_value)

        return cell_value
    
    # 'toTestNum', 获取到测试用例数量  
    def get_test_case_num(self):
        pass
    # 'toTestUser'

        
