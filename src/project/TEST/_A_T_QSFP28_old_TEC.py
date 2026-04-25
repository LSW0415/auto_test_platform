"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.3   前置代码   适配自动化测试平台UI
 * QSFP28 老化箱 测试
 *
******************************************************************************
"""
import os
import sys
import time
import datetime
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
        testFilePath = 'project/TEST/_A_T_QSFP28_old_TEC/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()
        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        testP_cfg = pCFG() # 创建一个参数配置类的实例
        testO_cfg = oSelect()  # 创建一个测试项类的实例
        getParam  = testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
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

    def switchPageSelf(self,i2cAddr,page):
        # I2C.FF.7E
        self.write(i2cAddr,0x7F,UintToList(page,16,8))
        time.sleep(0.2)

    # 开始自动化校准/测试
    def do_auto_test(self,args):
        'auto_test --- auto test'
        # 循环读取
        self.switchPageSelf(0xFFFFFFFF,0x00)
        print('\n', end='')

        EVB_STATUS_BITS = {
            "RT_EVB_STAT_EVB_TEMP_Ready": (0x74, 0),
            "RT_EVB_STAT_EVB_12V0_Ready": (0x74, 1),
            "RT_EVB_STAT_EVB_VCC5V0_Ready": (0x74, 2),
            "RT_EVB_STAT_EVB_VCC3V3_Ready": (0x74, 3),
            "RT_EVB_STAT_COPU_Ready": (0x74, 4),
            "RT_EVB_STAT_IMU_Ready": (0x74, 5),
            "RT_EVB_STAT_TEC29_Ready": (0x74, 6),
            "RT_EVB_STAT_Global_Ready": (0x74, 7),
            "RT_EVB_STAT_TEC_TL_Ready": (0x75, 0),
            "RT_EVB_STAT_TEC_BL_Ready": (0x75, 1),
            "RT_EVB_STAT_TEC_TR_Ready": (0x75, 2),
            "RT_EVB_STAT_TEC_BR_Ready": (0x75, 3),
        }

        not_ready_list = []
    # 先读取0x74和0x75寄存器的值
        reg_74 = self.read(0xFFFFFFFF, 0x74, 1)
        reg_75 = self.read(0xFFFFFFFF, 0x75, 1)
        
        while True:
            try:
                # 读取TEMP 
                now = datetime.datetime.now()
                now_str = now.strftime("%Y-%m-%d %H:%M:%S")
                print('****** %s ******\n' % now_str , end='')

                for status_name, (reg, bit) in EVB_STATUS_BITS.items():
                    # 选择对应的寄存器值
                    reg_val = reg_74 if reg == 0x74 else reg_75
                    # 检测该位是否为0
                    if (reg_val & (1 << bit)) == 0:
                        not_ready_list.append(status_name)
                

                DDM_EVB_VCC12V0 = ListToUint(self.read(0xFFFFFFFF,0x62,2))
                print('DDM_EVB_VCC12V0 = %7.3f \n' % DDM_EVB_VCC12V0, end='')
                

                DDM_EVB_VCC5V0 = ListToUint(self.read(0xFFFFFFFF,0x64,2))
                print('DDM_EVB_VCC5V0 = %7.3f \n' % DDM_EVB_VCC5V0, end='')
                

                DDM_EVB_VCC3V3 = ListToUint(self.read(0xFFFFFFFF,0x66,2))
                print('DDM_EVB_VCC3V3 = %7.3f \n' % DDM_EVB_VCC3V3, end='')
                

                self.switchPageSelf(0xFFFFFFFF,0x00)

                DDM_TEC_TEMP_TL = ToTemperature(ListToUint(self.read(0xFFFFFFFF,0x80,2)))
                print('DDM_TEC_TEMP_TL = %7.3f(C) \n' % DDM_TEC_TEMP_TL, end='')
                
                

                DDM_TEC_TEMP_TR = ToTemperature(ListToUint(self.read(0xFFFFFFFF,0x82,2)))
                print('DDM_TEC_TEMP_TR = %7.3f(C) \n' % DDM_TEC_TEMP_TR, end='')
                

                DDM_TEC_TEMP_BL = ToTemperature(ListToUint(self.read(0xFFFFFFFF,0x84,2)))
                print('DDM_TEC_TEMP_BL = %7.3f(C) \n' % DDM_TEC_TEMP_BL, end='')
                

                DDM_TEC_TEMP_BR = ToTemperature(ListToUint(self.read(0xFFFFFFFF,0x86,2)))
                print('DDM_TEC_TEMP_BR = %7.3f(C) \n' % DDM_TEC_TEMP_BR, end='')
                

                DDM_TEC_VCC_TL = ListToUint(self.read(0xFFFFFFFF,0x88,2))
                print('DDM_TEC_VCC_TL = %7.3f \n' % DDM_TEC_VCC_TL, end='')
                

                DDM_TEC_VCC_TR = ListToUint(self.read(0xFFFFFFFF,0x8A,2))
                print('DDM_TEC_VCC_TR = %7.3f \n' % DDM_TEC_VCC_TR, end='')
               

                DDM_TEC_VCC_BL = ListToUint(self.read(0xFFFFFFFF,0x8C,2))
                print('DDM_TEC_VCC_BL = %7.3f \n' % DDM_TEC_VCC_BL, end='')
                

                DDM_TEC_VCC_BR = ListToUint(self.read(0xFFFFFFFF,0x8E,2))
                print('DDM_TEC_VCC_BR = %7.3f \n' % DDM_TEC_VCC_BR, end='')
                

                DDM_TEC_ICC_TL = ListToUint(self.read(0xFFFFFFFF,0x90,2))
                print('DDM_TEC_ICC_TL = %7.3f \n' % DDM_TEC_ICC_TL, end='')
                

                DDM_TEC_ICC_TR = ListToUint(self.read(0xFFFFFFFF,0x92,2))
                print('DDM_TEC_ICC_TR = %7.3f \n' % DDM_TEC_ICC_TR, end='')
                

                DDM_TEC_ICC_BL = ListToUint(self.read(0xFFFFFFFF,0x94,2))
                print('DDM_TEC_ICC_BL = %7.3f \n' % DDM_TEC_ICC_BL, end='')
                

                DDM_TEC_ICC_BR = ListToUint(self.read(0xFFFFFFFF,0x96,2))
                print('DDM_TEC_ICC_BR = %7.3f \n' % DDM_TEC_ICC_BR, end='')
                time.sleep(0.05)

                if not_ready_list:
                    print("以下状态处于Not Ready：",end='')
                    for item in not_ready_list:
                        print(f"- {item}",end='')
                    break

                print('****************************************************************\n', end='')
            except Exception as e:
                print(e)
                print('\n', end='')
                continue
            
