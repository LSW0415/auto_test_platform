"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1  ITLA项目  转接板所用脚本 适配自动化测试平台
 * 控制切换通道，需要考虑控制互斥，避免通道串扰
 *
******************************************************************************
"""

"""
    bit0 - bit9 映射
    bit0 : CP  0x51
    bit1 : AP1
    bit2 : AP2
    bit3 : AP4
    bit4 : AP5
    bit5 : AP6
    bit6 : AP7
    bit7 : AP8
    bit8 : GAIN 0x50
    bit9 : SOA
    -bit=0时，表示对应通道关闭
    -bit=1时，表示对应通道打开
"""


import os
import sys
import time
import instrument
from device.eeprom.i2c import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from common.autoTest.parameter_cfg import PARAMETER_CFG as pCFG
from common.autoTest.option_select import OPTION_SELECT as oSelect
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from rdi.i2cm import cmd as _RDI_I2CM_CMD
from common.testReport import report
from common.testReport.report import REPORT 


class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

switch_board_channel_max = 10
switch_board_i2c_addr = 0xFFFFFFFF

class PROJECT_CMD(_RDI_CMD,REPORT):
    def run(self,cmd_file=None):
        # 这里可以添加启动时需要执行的代码，例如创建 PROJECT_CMD 实例并调用相关方法
        # 设备基础信息
        global _vendorPN,_vendorName,_vendorSN,_dateCode,_fwId,_fwVersion,_machineState
        global get_rdi,_instrument

        # 当前测试结果

        self.pass_num = 0
        self.fail_num = 0

        # 测试参数
        global getParam,getTestId,getTestName,saveFileName,getTestIdDict
        testFilePath = 'project/TEST/_A_T_ITLA_RELAYBOARD/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()
        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        self.testP_cfg = pCFG() # 创建一个参数配置类的实例
        testO_cfg = oSelect()  # 创建一个测试项类的实例
        getParam  = self.testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
        (getTestId,getTestName,getCaseSwith,getTestIdDict) = testO_cfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
        
        getReportSwith = testO_cfg.getReportSwitch(testFilePath,testOpFileName)

        isRV = getParam['isReleaseVersion']  #根据设备是否处于研发阶段，关联对应的memmap
        memPath = getParam['localMemapFilePath']
        mamName = getParam['localMemapFileName']
        saveFileName = getParam['ReportFileName']
        sMemmap = None
        
        (get_i2cm,get_info) = self.transfer_connect_device_info()
        self.get_ui_memmap(sMemmap,isRV,memPath,mamName)


        _vendorPN = _from__110_F001_20.GetVendorPN()
        GENERATE_REPORT.get_device_PN(self, _vendorPN)
        _vendorName = _from__110_F001_20.GetVendorName()
        GENERATE_REPORT.get_vendor_name(self, _vendorName)
        _vendorSN   = _from__110_F001_20.GetVendorSN()
        GENERATE_REPORT.get_device_SN(self, _vendorSN)
        _dateCode   = _from__110_F001_20.GetDateCode()
        _fwId       = _from__110_F001_20.GetFwId()
        _fwVersion  = _from__110_F001_20.GetFwVersion()
        _machineState = _from__110_F001_20.GetStateMachine()
        

        rdi_i2cm_cmd = _RDI_I2CM_CMD.RDI_CMD()
        get_info_vInterface= rdi_i2cm_cmd.return_vInterface()
        (get_rdi,get_m_i2c) = rdi_i2cm_cmd.preloop(
            vInterface=get_info_vInterface,
            vDutAddr=get_info['vDutAddr'],
            bCMIS=get_info['_bCMIS'],
            )

        _instrument = instrument.Instrument()

        self._eeprom = EEPROM(get_m_i2c, 0xA0, 'AT24C512')



        # 执行测试前，读取用例数等信息
        if getReportSwith == 1:
            # 获取测试用例总数
            self.test_case_all_num = report.REPORT.getRportParameters_all_test_case_number(self,testFilePath,testOpFileName)
            # 获取将要执行的测试用例数
            self.test_case_run_num = report.REPORT.getRportParameters_test_case_will_run(self,testFilePath,testOpFileName)
            self.test_case_skip_num = self.test_case_all_num  - self.test_case_run_num

        else:
            print('未开启测试报告保存，需要注意手动留存数据！！！！！！')

        self.toleranceVAPD = 0.005    #
        self.toleranceADC  = 0x05
        try:
            self.do_auto_test(args="")  # 将args设置为空字符串
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")

    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

    def read_set_parameter(self):
        testFilePath = 'project/TEST/_A_T_ITLA_RELAYBOARD/cfg/'
        testFileName = 'parameterData.xlsx'
        read_set_param = self.testP_cfg.getSetParameter_excel(testFilePath,testFileName)
        return read_set_param

    def do_auto_test(self, args):
        'auto_test --- auto test process'
        self.get_read_setParam = self.read_set_parameter()

        set_chanel_num = self.get_read_setParam['chanelNum']
        set_bit_value = self.get_read_setParam['bitValue']

        
        
        self.chanel_switch(chanel_num=set_chanel_num,bit_value=set_bit_value)

    def chanel_switch(self,chanel_num, bit_value):
        chanel_num = int(chanel_num)
        # chanel_num = 0  # 循环测试代码用
        # for i in range(0,switch_board_channel_max,1):
        #     time.sleep(2)


        CHANNEL_NUM = {
            0 : 'CP',
            1 : 'AP1',
            2 : 'AP2',
            3 : 'AP4',
            4 : 'AP5',
            5 : 'AP6',
            6 : 'AP7',
            7 : 'AP8',
            8 : 'GAIN',
            9 : 'SOA'
        }

        CHANNEL_MAP = {
            "CP":  (0x51, 0),  # CP对应0x51的bit0
            "AP1": (0x51, 1),  # AP1对应0x51的bit1
            "AP2": (0x51, 2),  # AP2对应0x51的bit2
            "AP4": (0x51, 3),
            "AP5": (0x51, 4),
            "AP6": (0x51, 5),
            "AP7": (0x51, 6),
            "AP8": (0x51, 7),
            "GAIN":(0x50, 0),  # GAIN对应0x50的bit0（即全局bit8）
            "SOA": (0x50, 1)   # SOA对应0x50的bit1（即全局bit9）
        }
        

        for key,value in CHANNEL_NUM.items():
            if chanel_num == key:
                chanel_map_value = value

        addr, bit_pos = CHANNEL_MAP[chanel_map_value]

        # chanel_num += 1  # 循环
        # 位或运算：将目标bit位置为1（不影响其他位）
        
        new_data = (1 << bit_pos)  # int(bit_value) & 
        
        try:
            self.write(switch_board_i2c_addr,0X50,0x00)
            time.sleep(0.5)
            self.write(switch_board_i2c_addr,0X51,0x00)
            time.sleep(0.5)
            self.write(switch_board_i2c_addr,addr,new_data)
        
            self.chanel_status()

        except Exception as e:
            print(e)
        
    def chanel_status(self):
        is_chanel_status = ListToUint(self.read(switch_board_i2c_addr,0x52,2))
    
        print("获取通道状态：0x%.4x\n" % is_chanel_status,end='')

        status_dict = {
            0: '所有通道已关闭',
            1: '通道0(CP)已打开',
            2: '通道1(AP1)已打开',
            4: '通道2(AP2)已打开',
            8: '通道3(AP4)已打开',
            16: '通道4(AP5)已打开',
            32: '通道5(AP6)已打开',
            64: '通道6(AP7)已打开',
            128: '通道7(AP8)已打开',
            256: '通道8(GAIN)已打开',
            512: '通道9(SOA)已打开',
            
        }

        for key, value in status_dict.items():
            if is_chanel_status == key:
                print("  %s \n" % value, end='')
     

        if is_chanel_status == 0x00:
            print("通道读取值异常：%d \n" % is_chanel_status, end='')

        return is_chanel_status
            
        

