import os
import sys
from common.testReport.report  import REPORT 

class SHOW_CURRENT_RESULT(object):
    def __init__(self):

        pass

    def curren_result_report_name(self,path,name,time):
        result_report_name_flie = name + "_" + time + ".xlsx"
        return result_report_name_flie
    
    # 获取执行测试用例总数
    def execute_all_number(self):
        global number
        number = REPORT.getRportParameters_execute_all_number(self)
        return number
    
    # 获取测试用例通过数
    def execute_pass_number(self):
        global p_number
        p_number = REPORT.getRportParameters_execute_pass_number_return(self)
        return p_number

    # 获取测试用例失败数
    def execute_fail_number(self):
        global f_number
        f_number = REPORT.getRportParameters_execute_fail_number_return(self)
        return f_number

    # 获取测试用例错误数
    def execute_skip_number(self):
        s_number = REPORT.getRportParameters_execute_skip_number(self)
        return s_number

    # 获取测试用例成功率
    def execute_success_rate(self):
        try:
            success_rate = (p_number / number)
            return success_rate
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    # 获取测试用例总执行时间
    def execute_time(self):
        execute_time = REPORT.getRportParameters_execute_time_return(self)
        hours,remainder = divmod(execute_time,3600)
        minutes,secs = divmod(remainder,60)
        # 格式化输出
        formatted_execute_time = f"{hours}:{minutes}:{secs}"
        return formatted_execute_time

        # 获取报告参数  测试统计
    
    # 获取测试统计
    def testing_statistics(self):
        try:
            test_all_number = self.execute_all_number()
            test_pass_number = self.execute_pass_number()
            test_fail_number = self.execute_fail_number()
            test_skip_number = self.execute_skip_number()
            test_success_rate = self.execute_success_rate()
            test_time = self.execute_time()

            return test_all_number,test_pass_number,test_fail_number,test_skip_number,test_success_rate,test_time
        
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
    def show_single_test_result(self):
        try:
            get_single_test_result = REPORT()
            # 测试用的函数
            single = get_single_test_result.return_single_test_result()
            return single
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    def show_single_time(self):
        show_time_info_list = []
        for i in range(0,number,1):
            (show_start_time, show_start_time_str) = REPORT.getRportParameters_single_start_time(self)
            (show_end_time, show_end_time_str)= REPORT.getRportParameters_single_end_time(self)
            show_time_difference = REPORT.getRportParameters_single_time_difference(self)
            show_time_info_list.append((show_start_time_str,show_end_time_str,show_time_difference))
        return show_time_info_list

