"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1  代码适配ITLA自制设备   适配自动化测试平台UI
 * 用于电流的一键校准
 * a、SOA输出范围0-350mA,精度1mA
 * b、Gain输出范围0-150mA,精度1mA
 * c、Arm phase输出范围0-20mA,精度0.1mA
 *
******************************************************************************
"""
import os
import sys
import time
import instrument
import numpy as np
import matplotlib.pyplot as plt
import openpyxl as xl
import json
from device.eeprom.i2c import *
from instrument.smu import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from common.autoTest.parameter_cfg import PARAMETER_CFG as pCFG
from common.autoTest.option_select import OPTION_SELECT as oSelect
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from rdi.i2cm import cmd as _RDI_I2CM_CMD
from common.testReport import report
from common.testReport.report import REPORT 
from instrument.ITLA_SW_B.ITLA_sw_board import SWITCH_BOARD
from datetime import datetime
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG
from common.autoTest.sUI_database.aTs_ATE import ATE_REQUEST
from common.autoTest.sUI_execute_test.aTs_show_log import PrintToTextApp

class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

switch_board_i2c_addr = 0xFFFFFFFF
cal_board_dut_i2c_addr = 0x000000A0
switch_board_channel_max = 10

class PROJECT_CMD(_RDI_CMD,REPORT):
    def run(self,cmd_file=None):
        

        # 这里可以添加启动时需要执行的代码，例如创建 PROJECT_CMD 实例并调用相关方法
        # 设备基础信息
        global _vendorPN,_vendorName,_vendorSN,_dateCode,_fwId,_fwVersion,_machineState
        global get_rdi,_instrument

        # 当前测试结果

        self.pass_num = 0
        self.fail_num = 0
        self.case_fail_num = 0

        # 测试参数
        global getParam,getTestId,getTestName,saveFileName,getTestIdDict
        testFilePath = 'project/TEST/_A_T_ITLA_CAL/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()


        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        self.testP_cfg = pCFG() # 创建一个参数配置类的实例
        self.testO_cfg = oSelect()  # 创建一个测试项类的实例
        getParam  = self.testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
        (getTestId,getTestName,getCaseSwith,getTestIdDict) = self.testO_cfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
        getReportSwith = self.testO_cfg.getReportSwitch(testFilePath,testOpFileName)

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

        self.ITLA_Switch_Board = SWITCH_BOARD(_instrument,sType='ITLA-RELAYBOARD',sName='ITLA-RELAYBOARD')

        self._eeprom = EEPROM(get_m_i2c, 0xA0, 'AT24C512')
        

        report.REPORT.init_global_parameters(self)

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
            # 进入到自动测试流程
            # 获取UID
            self.device_uid = UPLOAD_LOG().return_get_uid()

            # 设置fileName
            self.fileName = "ITLA-DC"
            # 设置toTestDriveName
            self.toTestDriveName = "ITLA-DC"
            # 设置toTaskName
            self.toTaskName = "ITLA模块校准校验"
            # 设置toTestTime
            self.toTestTime = None
            # 设置toTestNum
            self.toTestNum = self.test_case_all_num
            # 设置toTestUser
            self.toTestUser = "TAC GENRAY INC."
            # 设置toTestProjecName
            self.toTestProjecName = "ITLA-DC"
            # 设置toDeviceType
            self.toDeviceType = "ITLA-DC"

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

    def script_get_itla_pcb_pn(self):
        # 需要先在0xFFFFFFFF中的0x48置1
        self.write(0xFFFFFFFF, 0x48, 1)
        time.sleep(0.5)

        # 然后通过0xA0中的[82].C0-DF  读取ITLA的PCB PN
        # 切页
        self.write(0x000000A0,0x7F,0x82)
        # 切换权限
        self.write(0x000000A0,0x7A,UintToList(PWD.FACTORY,32,8))
        # 读取 PN
        time.sleep(1)
        itla_pcb_pn = self.read(0x000000A0,0xC0,32)
        return ToAscii(itla_pcb_pn).strip()

    def script_get_itla_pcb_sn(self):
        # 需要先在0xFFFFFFFF中的0x48置1
        self.write(0xFFFFFFFF, 0x48, 1)
        time.sleep(0.5)

        # 然后通过0xA0中的E0-FF  读取ITLA的PCB SN
        # 切页
        self.write(0x000000A0,0x7F,0x82)
        # 切换权限
        self.write(0x000000A0,0x7A,UintToList(PWD.FACTORY,32,8))
        # 读取 SN
        time.sleep(1)
        itla_pcb_sn = self.read(0x000000A0,0xE0,32)
        return ToAscii(itla_pcb_sn).strip()
    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

    def recordVerifyData(self,CASE_ID,SET_List,SMU_List,DAC_List,Delta_List):
        report.REPORT.record_itla_dc_data(self,CASE_ID,SET_List,SMU_List,DAC_List,Delta_List)


    # 通道切换 ####################################################
    def chanel_switch(self,chanel_num,bit_value, show_print_flag= True):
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
            self.ITLA_Switch_Board.write(switch_board_i2c_addr,0X50,0x00)
            time.sleep(0.5)
            self.ITLA_Switch_Board.write(switch_board_i2c_addr,0X51,0x00)
            time.sleep(0.5)
            self.ITLA_Switch_Board.write(switch_board_i2c_addr,addr,new_data)
        
            self.chanel_status(show_print_flag)

        except Exception as e:
            print(e)
        
    def chanel_status(self,show_print_flag=True):
        is_chanel_status = ListToUint(self.ITLA_Switch_Board.read(switch_board_i2c_addr,0x52,2))
        if show_print_flag == True:
            print("通道状态：0x%.4x\n" % is_chanel_status,end='')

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
                if show_print_flag == True:
                    print("  %s \n" % value, end='')
     

        if is_chanel_status == 0x00:
            if show_print_flag == True:
                print("通道读取值异常：%d \n" % is_chanel_status, end='')

        return is_chanel_status
 
    def read_set_parameter(self):
        testFilePath = 'project/TEST/_A_T_ITLA_CAL/cfg/'
        testFileName = 'parameterData.xlsx'
        read_set_param = self.testP_cfg.getSetParameter_excel(testFilePath,testFileName)
        return read_set_param
    

    # 通道切换结束 #################################################
    
    def switchPageSelf(self,i2cAddr,page):
        # I2C.A0.7E-7F
        self.write(i2cAddr,0x7E,UintToList(page,16,8))
        time.sleep(0.2)
    
    def EnterPwdSelf(self,i2cAddr,pwd):
        # I2C.A0.7A-7D
        self.write(i2cAddr,0x7A,UintToList(pwd,32,8))
        time.sleep(0.2)

    # 校准相关 #######################################################

    def product_table(self):
        self._productTable = {
        'CP' : {
            'CalibrateMap'  : [
                                # Current_Start   Current_Stop  Current_Step   uA
                                (     1000,        9000,         7000    ),
                                # (     4100,        8800,         4000    ),
                                # (     500,        8800,         250    ),
                                # (     588,        8800,         588    ),

                              ],
            'VerifyMap'     : [
                                #  Current_Start   Current_Stop    Current_Step   uA
                                (     15000.0,           -0.1,             1000    ),
                              ],
            'VerifySpec'    : [
                                #  Current_Start  Current_Stop    Alarm_TH   Warn_TH  uA
                                    (    20000.0,        15000.0,          0.10,     0.05  ),
                                    (    15000.0,        8000.0,           0.01,     0.005 ),
                                    (    8000.0,         0.0,           0.10,     0.05 ),
                              ],
        },
        'AP' : {
            'CalibrateMap'  : [
                                # Current_Start   Current_Stop  Current_Step   uA
                                (     1000,        9000,         7000    ),

                              ],
            'VerifyMap'     : [
                                #  Current_Start   Current_Stop    Current_Step   uA
                                (     15000.0,           -0.1,             1000    ),
                              ],
            'VerifySpec'    : [
                                #  Current_Start  Current_Stop    Alarm_TH   Warn_TH  uA
                                    (    20000.0,        15000.0,          0.10,     0.05  ),
                                    (    15000.0,        8000.0,           0.01,     0.005 ),
                                    (    8000.0,         0.0,           0.10,     0.05 ),
                              ],
        },
        'GAIN' : {
            'CalibrateMap'  : [
                                # Current_Start   Current_Stop  Current_Step   uA
                                (     1000,           17000,          15000    ),
                                
                              ],
            'VerifyMap'     : [
                                #  Current_Start   Current_Stop    Current_Step   uA
                                (     140000.0,           60000.0,             20000.0    ),
                              ],
            'VerifySpec'    : [
                                #  Current_Start  Current_Stop    Alarm_TH   Warn_TH  uA
                                    (    150000.0,         0.0,           1.0,     0.5 ),
                              ],
        },
        'SOA' : {
            'CalibrateMap'  : [
                                # Current_Start   Current_Stop  Current_Step   uA
                                (     1000,           13000,          11000    ),
                              ],
            'VerifyMap'     : [
                                #  Current_Start   Current_Stop    Current_Step   uA
                                (     130000.0,           30000,             20000.0    ),
                              ],
            'VerifySpec'    : [
                                #  Current_Start  Current_Stop    Alarm_TH   Warn_TH  uA
                                    (    140000.0,         0.0,           1.0,     0.5 ),
                              ],
        },

    }

    def _getDeltaColor(self, vDelta, vParam,_verifySpec):
        
        for (Start,End,vAlarmTH,vWarnTH) in _verifySpec:
            if (vParam <= Start) and (vParam > End):
                if abs(vDelta) > vAlarmTH:
                    # global abnormalPoints
                    # abnormalPoints += 1
                    # PrintToTextApp.printC(self," F ","ERROR") 
                    print('  F  ',end='')
                    self.fail_num += 1
                    return 1
                elif abs(vDelta) > vWarnTH:
                    # PrintToTextApp.printC(self," W ","WARNING")
                    print('  W  ',end='')
                    self.pass_num += 1
                    return 0
                else:
                    # PrintToTextApp.printC(self," P ","SUCCESS")
                    print('  P  ',end='')
                    self.pass_num += 1
                    return 0
        return 0

    
    def getDeltaColor(self, vDelta, vWarnTH, vAlarmTH):
        if abs(vDelta) > vAlarmTH:
            print('     F       ',end='')
            return 'RED'
        elif abs(vDelta) > vWarnTH:
            print('     W       ',end='')
            return 'YELLOW'
        else:
            print('     P       ',end='')
            return 'GREEN'

    
    def connectSMU(self,comPort='COM28'):
        # setComPort = getParam['setComPort']
        self._smu_itla = SMU(_instrument,comPort)   # setComPort = 'COM20'
        time.sleep(2)
    def do_auto_test(self, args):
        'auto_test --- auto test process'
        
        self.dut_enable(0)
        time.sleep(0.5)
        print("\n",end='')
        _a_t_itla_cal_pcb_pn = self.script_get_itla_pcb_pn()
        _a_t_itla_cal_pcb_sn = self.script_get_itla_pcb_sn()
        PrintToTextApp.printC(self,"PCB PN：","INFO")
        print(_a_t_itla_cal_pcb_pn)
        print("\n",end='')
        time.sleep(0.01)
        PrintToTextApp.printC(self,"PCB SN：","INFO")
        print(_a_t_itla_cal_pcb_sn)
        print("\n",end='')

        all_channel_name = {
            0 : 'CP',
            1 : 'AP1',
            2 : 'AP2',
            3 : 'AP4',
            4 : 'AP5',
            5 : 'AP6',
            6 : 'AP7',
            7 : 'AP8',
            8 : 'SOA0',
            9 : 'SOA1',
            10: 'GAIN'
        }

        # 初始化校准参数表
        self.product_table()

        # 开放测试参数表
        self.get_read_setParam = self.read_set_parameter()

        smu_comPort_num = int(self.get_read_setParam['SMU_COM'])
        smu_comPort = 'COM' + str(smu_comPort_num)
        print('SMU COM: %s' % smu_comPort)
        

        # 初始化数字源表 
        self.connectSMU(comPort=smu_comPort)

        self.dut_enable(1)

        workbook = xl.Workbook()
        if 'Sheet' in workbook.sheetnames:
            workbook.remove(workbook['Sheet']) # 删除默认的Sheet

        try:
            now = datetime.now()
            new_formattedTime = now.strftime("%Y%m%d-%H%M")
            test_result_show_label = self.return_label()
            # 先验证各通道是否接通
            all_is_connect = self.verify_all_channel_connected()
            if all_is_connect > 0:
                self.get_test_conclusion(0)
                self.get_result_state("FAIL")
                self.set_result_state(test_result_show_label)
                end = datetime.now()
                end_formattedTime = end.strftime("%Y%m%d-%H%M")
                total_test_time = end - now
                total_test_time_float = total_test_time.total_seconds()
                ATE_REQUEST.auto_upload_test_result(
                        self,
                        serial_number=_a_t_itla_cal_pcb_sn,
                        test_result=False,
                        test_comments="线路检测未通过，需要排查工装",
                        test_duration=total_test_time_float,
                        test_result_data=None
                    )
                time.sleep(0.3)
                self.dut_enable(0)
                time.sleep(0.3)
                self._smu_itla.Beep(2500,2500,0.1)
                time.sleep(0.1)
                self._smu_itla.Beep(3000,3000,0.1)
                time.sleep(0.1)
                self._smu_itla.Beep(2500,2500,0.1)
                time.sleep(0.1)
                self._smu_itla.Beep(3000,3000,0.1)
                time.sleep(0.1)
                self._smu_itla.Beep(2500,2500,0.1)
                time.sleep(0.1)
                self._smu_itla.disconnect_com()
                self._smu_itla = None
                return
            
            
            print('LOG Start Time: %s \n' % new_formattedTime, end='\n')
            itla_cal_methods = [self.cal_SOA,
                                self.cal_CP,
                                self.cal_AP,
                                self.cal_GAIN]
            # 循环执行列表中的方法 依次调用每个方法，前一个完成后才会执行下一个
            for execute_method in itla_cal_methods:
                execute_method()
            end = datetime.now()
            end_formattedTime = end.strftime("%Y%m%d-%H%M")
            total_test_time = end - now
            total_test_time_float = total_test_time.total_seconds()
            self.case_fail_num = 0
            if self.case_fail_num > 0:
                self.get_test_conclusion(0)
                self.get_result_state("FAIL")
                self.set_result_state(test_result_show_label)
                ATE_REQUEST.auto_upload_test_result(
                        self,
                        serial_number=_a_t_itla_cal_pcb_sn,
                        test_result=False,
                        test_comments="校准校验未通过",
                        test_duration=total_test_time_float,
                        test_result_data=None
                    )
            else:
                self.get_test_conclusion(1)
                self.get_result_state("PASS")
                self.set_result_state(test_result_show_label)

                # 展示本次所有校准slope和offset
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                print('\n',end='')
                channel_data_list = []
                for i in range(0,11,1):
                    channel_num = all_channel_name[i]
                    print("Channel: %s" % channel_num,end='')
                    show_all_slope = ListToUint(self.read(cal_board_dut_i2c_addr,0x88+(i*8),4))
                    print("  Slope: %.8x" % show_all_slope, end='')
                    show_all_offset = ListToUint(self.read(cal_board_dut_i2c_addr,0x8C+(i*8),4))
                    print("  Offset: %.8x" % show_all_offset, end='')
                    print('\n',end='')

                    channel_dict = {
                        "Channel": channel_num,
                        "Slope": f"0x{show_all_slope:08x}",
                        "Offset": f"0x{show_all_offset:08x}"
                    }
                    channel_data_list.append(channel_dict)

                json_str = json.dumps(channel_data_list, ensure_ascii=False, indent=4)
                print(json_str)
                # 只有当测试通过时，才进行.bin文件备份
                # 读取数据转换为.bin文件
                aBuf = self.read(cal_board_dut_i2c_addr,0x80,128)   # 16 * 8 = 128
                byte_data = bytes(aBuf) 
                itla_pcb_output_bin_file = report.REPORT.save_bin_file(self, "ITLA-PCB-CAL",_a_t_itla_cal_pcb_sn) # "ITLA-PCB-CAL"
                try:
                    with open(itla_pcb_output_bin_file, "wb") as f:
                        f.write(byte_data)
                    print(f"成功将数据写入 {itla_pcb_output_bin_file} 文件！")
                    print(f"文件大小：{len(byte_data)} 字节")
                    # with open(itla_pcb_output_bin_file, "rb") as f:
                    #     read_data = list(f.read())

                    # 将过站结果上传到MES
                    ATE_REQUEST.auto_upload_test_result(
                        self,
                        serial_number=_a_t_itla_cal_pcb_sn,
                        test_result=True,
                        test_comments="校准校验通过",
                        test_duration=total_test_time_float,
                        test_result_data=json_str
                    )

                except Exception as e:
                    print(e)
            # # 进行测试记录备份
            # report.REPORT.get_test_conclusion(self,self.case_fail_num)



            # 上传部门EGMP
            # report.REPORT.reportTestCaseStatus(
            #     self,
            #     all_num=self.test_case_all_num,     # 测试用例总数
            #     success_num=self.test_case_run_num - self.case_fail_num,    # 测试用例通过数
            #     fail_num=self.case_fail_num,        # 测试用例失败数
            #     skip_num=self.test_case_skip_num    # 测试用例跳过数
            # )

            # report.REPORT.reportFile(
            #     self,
            #     wb = workbook,
            #     flieName = _vendorPN + "_" + new_formattedTime,
            #     toTestDrivcePN = _vendorPN,
            #     toTestDrivceSN = _vendorSN,
            #     toTestDriveName = _vendorPN + _vendorSN,
            #     toTestVD = _vendorName,
            #     toTaskName = self.device_uid,
            #     toTestTime = total_test_time,
            #     toTestNum = self.test_case_run_num,
            #     toTestUser = "Geralt.Liao",
            #     toTestProjecName = "ITLA",
            #     toDeviceType = "SFP28E-TEST"

            # )

            print('LOG End Time: %s \n' % end_formattedTime, end='\n')
        except Exception as e:
            print(e)
        

        time.sleep(0.5)
        self.dut_enable(0)

        self._smu_itla.Beep(2500,2500,0.1)
        time.sleep(0.1)
        self._smu_itla.Beep(3000,3000,0.1)
        time.sleep(0.1)
        self._smu_itla.Beep(2500,2500,0.1)
        time.sleep(0.1)
        self._smu_itla.Beep(3000,3000,0.1)
        time.sleep(0.1)
        self._smu_itla.Beep(2500,2500,0.1)
        time.sleep(0.1)
        self._smu_itla.disconnect_com()
        self._smu_itla = None

    def verify_all_channel_connected(self):

        all_channel = {
            0: 'CP',
            1: 'AP1',
            2: 'AP2',
            3: 'AP4',
            4: 'AP5',
            5: 'AP6',
            6: 'AP7',
            7: 'AP8',
            8: 'GAIN',
            9: 'SOA'

        }
        is_abnormal_connected = 0
        self._smu_itla.SetOutputState(False)
        self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
        self._smu_itla.SetSource(0)
        self._smu_itla.SetOutputState(True)

        for chanel_num in range(0,10,1):
            # 对应通道进行输出
            if(chanel_num < 8):
                self.chanel_switch(chanel_num,1,show_print_flag=False)
                time.sleep(0.2)
                self.write(cal_board_dut_i2c_addr,0x50+(chanel_num*2),UintToList(int(1000),16,8))
            else:
                self.chanel_switch(chanel_num,1,show_print_flag=False)
                self.write(cal_board_dut_i2c_addr,0x60+((9-chanel_num)*8),UintToList(int(1000),32,8))
            time.sleep(0.2)
            vI_SMU = - self._smu_itla.GetMeasure() * 1000 * 1000
            vI_SMU = vI_SMU /  1000.0
            # 如果测试电流不为0，则表示连接正常
            if (vI_SMU > 0.8) & (vI_SMU < 2.0):
                PrintToTextApp.printC(self,all_channel[chanel_num]+"  连接正常",["SUCCESS","BOLD"])    
                print("\n",end='')        
            else:
                PrintToTextApp.printC(self,all_channel[chanel_num]+"  连接异常",["ERROR","BOLD"])
                print("\n",end='')  
                is_abnormal_connected += 1
            
            # 输出置0
            if(chanel_num < 8):
                self.chanel_switch(chanel_num,1,show_print_flag=False)
                time.sleep(0.2)
                self.write(cal_board_dut_i2c_addr,0x50+(chanel_num*2),UintToList(int(0),16,8))
            else:
                self.chanel_switch(chanel_num,1,show_print_flag=False)
                self.write(cal_board_dut_i2c_addr,0x60+((9-chanel_num)*8),UintToList(int(0),32,8))
            time.sleep(1)

        return is_abnormal_connected



    # 对 驱动电流(CP) 进行校准测量
    def cal_CP(self):    
        """
        校准范围    精度      单位
        0 - 8       0.10      mA
        8 - 15      0.01      mA
        15 - 20     0.10      mA
        """
        aParamTable = {
            0: {
                'TestPoint'    : 'Icp',
                'I_CP_SET'     : 'RT_CTRL_IDAC_CP',
                'I_CP_DDM'     : 'RT_DDM_AD5770R_CP',
                'I_CP_SLOPE'   : 'Calibrate_IDAC_CP_Slope',
                'I_CP_OFFSET'  : 'Calibrate_IDAC_CP_Offset',
               },          
        }

        # get product information
        parameter_type  = self._productTable['CP']
        # cp_calibrateMap = parameter_type['CalibrateMap']        # 校准表
        # cp_verifyMap    = parameter_type['VerifyMap']           # 验证表
        cp_verifySpec   = parameter_type['VerifySpec']          # 验证规格


        get_CP_cal_Start = int(self.get_read_setParam['CpCalStart'])
        get_CP_cal_End = int(self.get_read_setParam['CpCalEnd'])
        get_CP_set_cal_Step =int(self.get_read_setParam['CpCalStep']) 

        get_CP_mea_Start = int(self.get_read_setParam['CpMeaStart'])
        get_CP_mea_End = int(self.get_read_setParam['CpMeaEnd'])
        get_CP_set_mea_Step = int(self.get_read_setParam['CpMeaStep'])


        for vLane in range(len(aParamTable)):
            calLaneName = f'cal_Icp_{vLane}'
            calLaneValue = getTestName[calLaneName]
            calLaneValue = int(calLaneValue)
            measureLaneName = f'mea_Icp_{vLane}'
            measureLaneValue = getTestName[measureLaneName]
            measureLaneValue = int(measureLaneValue)

            vParam = aParamTable[vLane]

            if calLaneValue == 1:
                print('现在进行 "%s"的校准 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(0,1)
                defult_slope  = 0x00001000
                defult_offset = 0x00000000
                print('写入默认斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].88-8B
                self.write(cal_board_dut_i2c_addr,0x88,UintToList(defult_slope,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].8C-8F
                self.write(cal_board_dut_i2c_addr,0x8C,UintToList(defult_offset,32,8))
                time.sleep(0.2)

                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                aCalcTable = []
                vICP_SMU0_List = []
                vICP_DAC0_List = []
                # 开始 按照校准参数表进行校准
                for vSet in range(get_CP_cal_Start,get_CP_cal_End+1,get_CP_set_cal_Step):
                    vSetP = vSet
                    print(' -> SET = %d  ' % vSetP, end='')

                    self.write(cal_board_dut_i2c_addr,0x50,UintToList(int(vSetP),16,8))
                    time.sleep(0.5)

                    vIcp_SMU = - self._smu_itla.GetMeasure() * 1000 * 1000  #  A * 1000 = mA    需要到的精度uA  那么配置时就需要到对应单位uA
                    print('    SMU=%7.3f(mA)  ' % (vIcp_SMU/1000), end='')
                    vICP_SMU0_List.append(vIcp_SMU)
                    time.sleep(0.2)

                    vIcp_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x50,2))
                    print('       DAC=%s    ' % vIcp_DAC, end='')
                    vICP_DAC0_List.append(vIcp_DAC)
                    time.sleep(0.2)

                    # vIcp_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x30,2))
                    # print('       RT_DDM_AD5770R_CP=%s    ' % vIcp_DDM_ADC, end='')

                    print('\n', end='')
                    vCalcData = (vIcp_SMU,vIcp_DAC)
                    aCalcTable.append(vCalcData)

                self.write(cal_board_dut_i2c_addr,0x50,UintToList(int(0),16,8))
                time.sleep(0.5)

                print('\n生成查找表: (Icp)\n', end='')
                vSlope = None
                vOffset = None
                vSlopeDUT = None
                vOffsetDUT = None
                
                coeffs = np.polyfit(vICP_SMU0_List, vICP_DAC0_List, 1)  # 返回 [斜率, 截距]  (vICP_SMU0_List, vICP_DAC0_List, 1)

                vSlope     = coeffs[0]
                vOffset    = coeffs[1]

                vSlopeDUT  = int(round(vSlope*4096))  & 0xFFFFFFFF
                vOffsetDUT = int(round(vOffset)) & 0xFFFFFFFF
                print('SLOPE = %10.6f/%.8x \n' % (vSlope,vSlopeDUT), end='')
                print('OFFSET = %10.6f/%.8x \n' % (vOffset,vOffsetDUT), end='')
                time.sleep(1)
                print('写入斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].88-8B
                self.write(cal_board_dut_i2c_addr,0x88,UintToList(vSlopeDUT,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].8C-8F
                self.write(cal_board_dut_i2c_addr,0x8C,UintToList(vOffsetDUT,32,8))
                time.sleep(0.2)

                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # readback_slope = ListToUint(self.read(cal_board_dut_i2c_addr,0x88,4))
                # readback_offset = ListToUint(self.read(cal_board_dut_i2c_addr,0x8C,4))
                # print('回读斜率与截距: %.8x/%.8x\n' % (readback_slope,readback_offset), end='')


            if measureLaneValue == 1:
                print('现在进行 "%s"的测量 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(0,1)
                time.sleep(1)
                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)
                cp_set_list = []
                cp_smu_List = []
                cp_dac_list = []
                cp_delta_list = []

                mea_delta = 0

                for mSet in range(get_CP_mea_Start,get_CP_mea_End-1,-get_CP_set_mea_Step):
                    time.sleep(0.3)
                    mSetP = mSet
                    print(' -> SET = %7.3f(mA)  ' % (mSetP/1000), end='')
                    self.write(cal_board_dut_i2c_addr,0x50,UintToList(int(mSetP),16,8))
                    time.sleep(0.1)
                    cp_set_list.append(mSetP/1000)

                    mIcp_SMU = - self._smu_itla.GetMeasure() * 1000 *1000 #  A * 1000 = mA    mA * 100 = 0.01 mA
                    print('    SMU=%7.3f(mA)  ' % (mIcp_SMU/1000), end='')
                    cp_smu_List.append(mIcp_SMU/1000)
                    time.sleep(0.1)

                    mIcp_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x50,2))
                    print('       DAC=%s    ' % mIcp_DAC, end='')
                    cp_dac_list.append(mIcp_DAC)
                    time.sleep(0.1)

                    mIcp_Delta = ((mSetP) - (mIcp_SMU)) /1000
                    cp_delta_list.append(mIcp_Delta)
                    print('delta=%6.3f(mA)' % mIcp_Delta, end='')
                    mea_delta +=self._getDeltaColor(mIcp_Delta,mSetP,cp_verifySpec)
                    


                    # mIcp_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x30,2))
                    # print('       RT_DDM_AD5770R_CP=%s    ' % mIcp_DDM_ADC, end='')

                    print('\n', end='') 
                if(mea_delta > 0):
                        self.case_fail_num += 1
                report.REPORT().record_itla_dc_data(
                    CASE_ID=getTestIdDict[measureLaneName],
                    SET_List=cp_set_list,
                    SMU_List=cp_smu_List,
                    DAC_List=cp_dac_list,
                    Delta_List=cp_delta_list
                )
            time.sleep(0.2)
            self.write(cal_board_dut_i2c_addr,0x50,UintToList(int(0),16,8))
            time.sleep(0.3)

            self._smu_itla.SetOutputState(False)
    
    # 对 驱动电流(AP) 进行校准测量
    def cal_AP(self):    
        """
        校准范围    精度      单位
        0 - 8       0.10      mA
        8 - 15      0.01      mA
        15 - 20     0.10      mA
        """
        aParamTable = {
            0: {
                'TestPoint'    : 'Iap_1',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP1',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP1',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP1_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP1_Offset',
               }, 
            1: {
                'TestPoint'    : 'Iap_2',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP2',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP2',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP2_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP2_Offset',
               }, 
            2: {
                'TestPoint'    : 'Iap_4',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP4',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP4',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP4_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP4_Offset',
               }, 
            3: {
                'TestPoint'    : 'Iap_5',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP5',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP5',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP5_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP5_Offset',
               }, 
            4: {
                'TestPoint'    : 'Iap_6',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP6',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP6',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP6_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP6_Offset',
               },  
            5: {
                'TestPoint'    : 'Iap_7',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP7',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP7',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP7_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP7_Offset',
               }, 
            6: {
                'TestPoint'    : 'Iap_8',

                'I_AP_SET'     : 'RT_CTRL_IDAC_AP8',
                'I_AP_DDM'     : 'RT_DDM_AD5770R_AP8',
                'I_AP_SLOPE'   : 'Calibrate_IDAC_AP8_Slope',
                'I_AP_OFFSET'  : 'Calibrate_IDAC_AP8_Offset',
               },   
        }

        # get product information
        parameter_type  = self._productTable['AP']
        # ap_calibrateMap = parameter_type['CalibrateMap']        # 校准表
        # ap_verifyMap    = parameter_type['VerifyMap']           # 验证表
        ap_verifySpec   = parameter_type['VerifySpec']          # 验证规格

        get_AP_cal_Start = int(self.get_read_setParam['ApCalStart'])
        get_AP_cal_End = int(self.get_read_setParam['ApCalEnd'])
        get_AP_set_cal_Step = int(self.get_read_setParam['ApCalStep'])

        get_AP_mea_Start = int(self.get_read_setParam['ApMeaStart'])
        get_AP_mea_End = int(self.get_read_setParam['ApMeaEnd'])
        get_AP_set_mea_Step = int(self.get_read_setParam['ApMeaStep'])

        for vLane in range(len(aParamTable)):
            calLaneName = f'cal_Iap_{vLane}'
            calLaneValue = getTestName[calLaneName]
            calLaneValue = int(calLaneValue)
            measureLaneName = f'mea_Iap_{vLane}'
            measureLaneValue = getTestName[measureLaneName]
            measureLaneValue = int(measureLaneValue)

            vParam = aParamTable[vLane]
            ap_channel = vLane+1 

            if calLaneValue == 1:
                print('现在进行 "%s"的校准 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(ap_channel,1)
                time.sleep(1)
                defult_slope  = 0x00001000
                defult_offset = 0x00000000
                print('写入默认斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].90-93 98-9B A0-A3 A8-AB B0-B3 B8-BB C0-C3
                self.write(cal_board_dut_i2c_addr,0x90+(vLane*8),UintToList(defult_slope,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].94-97 9C-9F A4-A7 AC-AF B4-B7 BC-BF C4-C7
                self.write(cal_board_dut_i2c_addr,0x94+(vLane*8),UintToList(defult_offset,32,8))
                time.sleep(0.2)

                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                aCalcTable = []
                vIAP_SMU0_List = []
                vIAP_DAC0_List = []
                # 开始 按照校准参数表进行校准
                for vSet in range(get_AP_cal_Start,get_AP_cal_End+1,get_AP_set_cal_Step):
                    vSetP = vSet
                    print(' -> SET = %d  ' % vSetP, end='')

                    self.write(cal_board_dut_i2c_addr,0x52+(vLane*2),UintToList(int(vSetP),16,8))
                    time.sleep(0.5)

                    vIap_SMU = - self._smu_itla.GetMeasure() * 1000 * 1000  #  A * 1000 = mA    需要到的精度uA  那么配置时就需要到对应单位uA
                    print('    SMU=%7.3f(mA)  ' % (vIap_SMU/1000), end='')
                    vIAP_SMU0_List.append(vIap_SMU)
                    time.sleep(0.2)

                    vIap_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x52+(vLane*2),2))
                    print('       DAC=%s    ' % vIap_DAC, end='')
                    vIAP_DAC0_List.append(vIap_DAC)
                    time.sleep(0.2)

                    # vIap_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x32+(vLane*2),2))
                    # print('       RT_DDM_AD5770R_AP=%s    ' % vIap_DDM_ADC, end='')

                    print('\n', end='')
                    vCalcData = (vIap_SMU,vIap_DAC)
                    aCalcTable.append(vCalcData)

                print('\n生成查找表: (Iap)\n', end='')
                vSlope = None
                vOffset = None
                vSlopeDUT = None
                vOffsetDUT = None
                self.write(cal_board_dut_i2c_addr,0x52+(vLane*2),UintToList(int(0),16,8))
                time.sleep(0.3)
                
                coeffs = np.polyfit(vIAP_SMU0_List, vIAP_DAC0_List, 1)  # 返回 [斜率, 截距]  (vICP_SMU0_List, vICP_DAC0_List, 1)

                vSlope     = coeffs[0]
                vOffset    = coeffs[1]
                vSlopeDUT  = int(round(vSlope*4096))  & 0xFFFFFFFF
                vOffsetDUT = int(round(vOffset)) & 0xFFFFFFFF

                print('SLOPE = %10.6f/%.8x \n' % (vSlope,vSlopeDUT), end='')
                print('OFFSET = %10.6f/%.8x \n' % (vOffset,vOffsetDUT), end='')

                print('写入斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].88-8B
                # slope I2C.A0[80].90-93 98-9B A0-A3 A8-AB B0-B3 B8-BB C0-C3
                self.write(cal_board_dut_i2c_addr,0x90+(vLane*8),UintToList(vSlopeDUT,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].94-97 9C-9F A4-A7 AC-AF B4-B7 BC-BF C4-C7
                self.write(cal_board_dut_i2c_addr,0x94+(vLane*8),UintToList(vOffsetDUT,32,8))
                time.sleep(0.2)

                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # readback_slope = ListToUint(self.read(cal_board_dut_i2c_addr,0x90+(vLane*8),4))
                # readback_offset = ListToUint(self.read(cal_board_dut_i2c_addr,0x94+(vLane*8),4))
                # print('回读斜率与截距: %.8x/%.8x\n' % (readback_slope,readback_offset), end='')

            if measureLaneValue == 1:
                print('现在进行 "%s"的测量 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(ap_channel,1)
                time.sleep(1)
                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                ap_set_list = []
                ap_smu_List = []
                ap_dac_list = []
                ap_delta_list = []
                mea_delta = 0

                for mSet in range(get_AP_mea_Start,get_AP_mea_End-1,-get_AP_set_mea_Step):
                    time.sleep(0.3)
                    mSetP = mSet
                    print(' -> SET = %7.3f(mA)  ' % (mSetP/1000), end='')
                    ap_set_list.append(mSetP/1000)
                    self.write(cal_board_dut_i2c_addr,0x52+(vLane*2),UintToList(int(mSetP),16,8))
                    time.sleep(0.1)

                    mIap_SMU = - self._smu_itla.GetMeasure() * 1000 *1000 #  A * 1000 = mA    mA * 100 = 0.01 mA
                    print('    SMU=%7.3f(mA)  ' % (mIap_SMU/1000), end='')
                    ap_smu_List.append(mIap_SMU/1000)
                    time.sleep(0.1)

                    mIap_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x52+(vLane*2),2))
                    ap_dac_list.append(mIap_DAC)
                    print('       DAC=%s    ' % mIap_DAC, end='')
                    time.sleep(0.1)

                    mIap_Delta = ((mSetP) - (mIap_SMU)) /1000
                    ap_delta_list.append(mIap_Delta)
                    print('delta=%6.3f(mA)' % mIap_Delta, end='')
                    mea_delta += self._getDeltaColor(mIap_Delta,mSetP,ap_verifySpec)
                    

                    # mIap_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x32+(vLane*2),2))
                    # print('       RT_DDM_AD5770R_AP=%s    ' % mIap_DDM_ADC, end='')

                    print('\n', end='') 

                if(mea_delta > 0):
                        self.case_fail_num += 1
                report.REPORT().record_itla_dc_data(
                    CASE_ID=getTestIdDict[measureLaneName],
                    SET_List=ap_set_list,
                    SMU_List=ap_smu_List,
                    DAC_List=ap_dac_list,
                    Delta_List=ap_delta_list
                )

            time.sleep(0.2)
            self.write(cal_board_dut_i2c_addr,0x52+(vLane*2),UintToList(int(0),16,8))
            time.sleep(0.3)

            self._smu_itla.SetOutputState(False)

    # 对 驱动电流（GAIN）进行校准测量
    def cal_GAIN(self):    
        """
        校准范围    精度      单位
        0 - 150     1.00      mA
        """
        aParamTable = {
            0: {
                'TestPoint'    : 'IGain',
                'I_GAIN_SET'     : 'RT_CTRL_IDAC_GAIN',
                'I_GAIN_DDM'     : 'RT_DDM_AD5770R_GAIN',
                'I_GAIN_SLOPE'   : 'Calibrate_IDAC_GAIN_Slope',
                'I_GAIN_OFFSET'  : 'Calibrate_IDAC_GAIN_Offset',
               },          
        }
        # get product information
        parameter_type  = self._productTable['GAIN']
        # gain_calibrateMap = parameter_type['CalibrateMap']        # 校准表
        # gain_verifyMap    = parameter_type['VerifyMap']           # 验证表
        gain_verifySpec   = parameter_type['VerifySpec']          # 验证规格

        get_GAIN_cal_Start = int(self.get_read_setParam['GainCalStart'])
        get_GAIN_cal_End = int(self.get_read_setParam['GainCalEnd'])
        get_GAIN_set_cal_Step =int(self.get_read_setParam['GainCalStep'])


        get_GAIN_mea_Start = int(self.get_read_setParam['GainMeaStart'])
        get_GAIN_mea_End = int(self.get_read_setParam['GainMeaEnd'])
        get_GAIN_set_mea_Step =int(self.get_read_setParam['GainMeaStep'])


        for vLane in range(len(aParamTable)):
            calLaneName = f'cal_Igain_{vLane}'
            calLaneValue = getTestName[calLaneName]
            calLaneValue = int(calLaneValue)
            measureLaneName = f'mea_Igain_{vLane}'
            measureLaneValue = getTestName[measureLaneName]
            measureLaneValue = int(measureLaneValue)

            vParam = aParamTable[vLane]

            if calLaneValue == 1:
                print('现在进行 "%s"的校准 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(8,1)
                time.sleep(1)
                defult_slope  = 0x00001000
                defult_offset = 0x00000000
                print('写入默认斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].D8-DB
                self.write(cal_board_dut_i2c_addr,0xD8,UintToList(defult_slope,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].DC-DF
                self.write(cal_board_dut_i2c_addr,0xDC,UintToList(defult_offset,32,8))
                time.sleep(0.2)

                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.16)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                aCalcTable = []
                vIGAIN_SMU0_List = []
                vIGAIN_DAC0_List = []
                # 开始 按照校准参数表进行校准
                for vSet in range(get_GAIN_cal_Start,get_GAIN_cal_End+1,get_GAIN_set_cal_Step):
                    vSetP = vSet
                    print(' -> SET = %d  ' % vSetP, end='')

                    self.write(cal_board_dut_i2c_addr,0x68,UintToList(int(vSetP),32,8))
                    time.sleep(0.5)

                    vIgain_SMU = - self._smu_itla.GetMeasure() * 1000 * 1000  #  A * 1000 = mA    需要到的精度uA  那么配置时就需要到对应单位uA
                    print('    SMU=%7.3f(mA)  ' % (vIgain_SMU/1000), end='')
                    vIGAIN_SMU0_List.append(vIgain_SMU)
                    time.sleep(0.2)

                    vIgain_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x68,4))
                    print('       DAC=%s    ' % vIgain_DAC, end='')
                    vIGAIN_DAC0_List.append(vIgain_DAC)
                    time.sleep(0.2)

                    # vIgain_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x44,2))
                    # print('       RT_DDM_AD5770R_GAIN=%s    ' % vIgain_DDM_ADC, end='')

                    print('\n', end='')
                    vCalcData = (vIgain_SMU,vIgain_DAC)
                    aCalcTable.append(vCalcData)

                print('\n生成查找表: (Igain)\n', end='')
                self.write(cal_board_dut_i2c_addr,0x68,UintToList(int(0),32,8))
                time.sleep(0.1)
                vSlope = None
                vOffset = None
                vSlopeDUT = None
                vOffsetDUT = None
                coeffs = np.polyfit(vIGAIN_SMU0_List, vIGAIN_DAC0_List, 1)  # 返回 [斜率, 截距]  (vICP_SMU0_List, vICP_DAC0_List, 1)


                vSlope     = coeffs[0]
                vOffset    = coeffs[1]

                vSlopeDUT  = int(round(vSlope*4096))  & 0xFFFFFFFF
                vOffsetDUT = int(round(vOffset)) & 0xFFFFFFFF

                print('SLOPE = %10.6f/%.8x \n' % (vSlope,vSlopeDUT), end='')
                print('OFFSET = %10.6f/%.8x \n' % (vOffset,vOffsetDUT), end='')

                print('写入斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].88-8B
                self.write(cal_board_dut_i2c_addr,0xD8,UintToList(vSlopeDUT,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].8C-8F
                self.write(cal_board_dut_i2c_addr,0xDC,UintToList(vOffsetDUT,32,8))
                time.sleep(0.2)

                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                readback_slope = ListToUint(self.read(cal_board_dut_i2c_addr,0xD8,4))
                readback_offset = ListToUint(self.read(cal_board_dut_i2c_addr,0xDC,4))
                # print('回读斜率与截距: %.8x/%.8x\n' % (readback_slope,readback_offset), end='')


            if measureLaneValue == 1:
                print('现在进行 "%s"的测量 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(8,1)
                time.sleep(1)
                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.16)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                gain_set_list = []
                gain_smu_List = []
                gain_dac_list = []
                gain_delta_list = []
                mea_delta = 0

                for mSet in range(get_GAIN_mea_Start,get_GAIN_mea_End-1,-get_GAIN_set_mea_Step):
                    time.sleep(0.3)
                    mSetP = mSet
                    print(' -> SET = %7.3f(mA)  ' % (mSetP/1000), end='')
                    gain_set_list.append(mSetP/1000)

                    self.write(cal_board_dut_i2c_addr,0x68,UintToList(int(mSetP),32,8))
                    time.sleep(0.1)

                    mIgain_SMU = - self._smu_itla.GetMeasure() * 1000 *1000 #  A * 1000 = mA    mA * 100 = 0.01 mA
                    gain_smu_List.append(mIgain_SMU/1000)
                    print('    SMU=%7.3f(mA)  ' % (mIgain_SMU/1000), end='')
                    time.sleep(0.1)

                    mIgain_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x68,4))
                    gain_dac_list.append(mIgain_DAC)
                    print('       DAC=%s    ' % mIgain_DAC, end='')
                    time.sleep(0.1)

                    mIgain_Delta = ((mSetP) - (mIgain_SMU)) /1000
                    gain_delta_list.append(mIgain_Delta)
                    print('delta=%6.3f(mA)' % mIgain_Delta, end='')
                    mea_delta += self._getDeltaColor(mIgain_Delta,mSetP,gain_verifySpec)
                    

                    # mIgain_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x44,2))
                    # print('       RT_DDM_AD5770R_GAIN=%s    ' % mIgain_DDM_ADC, end='')

                    print('\n', end='') 
                if(mea_delta > 0):
                        self.case_fail_num += 1
                report.REPORT().record_itla_dc_data(
                    CASE_ID=getTestIdDict[measureLaneName],
                    SET_List=gain_set_list,
                    SMU_List=gain_smu_List,
                    DAC_List=gain_dac_list,
                    Delta_List=gain_delta_list
                )
            time.sleep(0.2)
            self.write(cal_board_dut_i2c_addr,0x68,UintToList(int(0),32,8))
            time.sleep(0.3)

            self._smu_itla.SetOutputState(False)

    # 对 驱动电流（SOA）进行校准测量
    def cal_SOA(self):
        """
        校准范围    精度      单位
        0 - 150     1.00      mA
        0 - 150     1.00      mA
        """
        aParamTable = {
            0: {
                'TestPoint'      : 'ISOA_0',
                'I_SOA0_SET'     : 'RT_CTRL_IDAC_SOA0',
                'I_SOA0_DDM'     : 'RT_DDM_AD5770R_SOA0',
                'I_SOA0_SLOPE'   : 'Calibrate_IDAC_SOA0_Slope',
                'I_SOA0_OFFSET'  : 'Calibrate_IDAC_SOA0_Offset',
               },    
            1: {
                'TestPoint'      : 'ISOA_1',
                'I_SOA1_SET'     : 'RT_CTRL_IDAC_SOA1',
                'I_SOA1_DDM'     : 'RT_DDM_AD5770R_SOA1',
                'I_SOA1_SLOPE'   : 'Calibrate_IDAC_SOA1_Slope',
                'I_SOA1_OFFSET'  : 'Calibrate_IDAC_SOA1_Offset',
               },      
        }
        # get product information
        parameter_type  = self._productTable['SOA']
        # soa_calibrateMap = parameter_type['CalibrateMap']        # 校准表
        # soa_verifyMap    = parameter_type['VerifyMap']           # 验证表
        soa_verifySpec   = parameter_type['VerifySpec']          # 验证规格

        get_SOA_cal_Start = int(self.get_read_setParam['SoaCalStart'])
        get_SOA_cal_End = int(self.get_read_setParam['SoaCalEnd'])
        get_SOA_set_cal_Step = int(self.get_read_setParam['SoaCalStep'])

        get_SOA_mea_Start = int(self.get_read_setParam['SoaMeaStart'])
        get_SOA_mea_End = int(self.get_read_setParam['SoaMeaEnd'])
        get_SOA_set_mea_Step = int(self.get_read_setParam['SoaMeaStep'])

        for vLane in range(len(aParamTable)):
            calLaneName = f'cal_Isoa_{vLane}'
            calLaneValue = getTestName[calLaneName]
            calLaneValue = int(calLaneValue)
            measureLaneName = f'mea_Isoa_{vLane}'
            measureLaneValue = getTestName[measureLaneName]
            measureLaneValue = int(measureLaneValue)

            vParam = aParamTable[vLane]
            if calLaneValue == 1:
                print('现在进行 "%s"的校准 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(9,1)
                time.sleep(1)
                defult_slope  = 0x00001000
                defult_offset = 0x00000000
                print('写入默认斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].C8-CB D0-D3
                self.write(cal_board_dut_i2c_addr,0xC8+(vLane*8),UintToList(defult_slope,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].CC-CF D4-D7
                self.write(cal_board_dut_i2c_addr,0xCC+(vLane*8),UintToList(defult_offset,32,8))
                time.sleep(0.2)

                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.16)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                aCalcTable = []
                vISOA_SMU0_List = []
                vISOA_DAC0_List = []
                # 开始 按照校准参数表进行校准
                for vSet in range(get_SOA_cal_Start,get_SOA_cal_End+1,get_SOA_set_cal_Step):
                    vSetP = vSet
                    print(' -> SET = %d  ' % vSetP, end='')

                    self.write(cal_board_dut_i2c_addr,0x60+(vLane*4),UintToList(int(vSetP),32,8))
                    time.sleep(0.5)

                    vIsoa_SMU = - self._smu_itla.GetMeasure() * 1000 * 1000  #  A * 1000 = mA    需要到的精度uA  那么配置时就需要到对应单位uA
                    print('    SMU=%7.3f(mA)  ' % (vIsoa_SMU/1000), end='')
                    vISOA_SMU0_List.append(vIsoa_SMU)
                    time.sleep(0.2)

                    vIsoa_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x60+(vLane*4),4))
                    print('       DAC=%s    ' % vIsoa_DAC, end='')
                    vISOA_DAC0_List.append(vIsoa_DAC)
                    time.sleep(0.2)

                    # vIsoa_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x40+(vLane*2),2))
                    # print('       RT_DDM_AD5770R_SOA=%s    ' % vIsoa_DDM_ADC, end='')

                    print('\n', end='')
                    vCalcData = (vIsoa_SMU,vIsoa_DAC)
                    aCalcTable.append(vCalcData)

                all_zero = all(value < 1.0 for value in vISOA_SMU0_List)
                if all_zero:
                    # 全为0时显示告警信息并退出循环
                    print("警告：请检查模块连接！")
                    break
                print('\n生成查找表: (Isoa)\n', end='')
                self.write(cal_board_dut_i2c_addr,0x60+(vLane*4),UintToList(int(0),32,8))
                time.sleep(0.5)
                vSlope = None
                vOffset = None
                vSlopeDUT = None
                vOffsetDUT = None
                
                coeffs = np.polyfit(vISOA_SMU0_List, vISOA_DAC0_List, 1)  # 返回 [斜率, 截距]  (vICP_SMU0_List, vICP_DAC0_List, 1)

                vSlope     = coeffs[0]
                vOffset    = coeffs[1]
                vSlopeDUT  = int(round(vSlope*4096))  & 0xFFFFFFFF
                vOffsetDUT = int(round(vOffset)) & 0xFFFFFFFF

                print('SLOPE = %10.6f/%.8x \n' % (vSlope,vSlopeDUT), end='')
                print('OFFSET = %10.6f/%.8x \n' % (vOffset,vOffsetDUT), end='')

                print('写入斜率与截距...... \n', end='')
                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # slope I2C.A0[80].C8-CB D0-D3
                self.write(cal_board_dut_i2c_addr,0xC8+(vLane*8),UintToList(vSlopeDUT,32,8))
                time.sleep(0.2)
                # offset I2C.A0[80].CC-CF D4-D7
                self.write(cal_board_dut_i2c_addr,0xCC+(vLane*8),UintToList(vOffsetDUT,32,8))
                time.sleep(0.2)

                self.switchPageSelf(cal_board_dut_i2c_addr,0x80)
                self.EnterPwdSelf(cal_board_dut_i2c_addr,PWD.FACTORY)
                # readback_slope = ListToUint(self.read(cal_board_dut_i2c_addr,0xC8+(vLane*8),4))
                # readback_offset = ListToUint(self.read(cal_board_dut_i2c_addr,0xCC+(vLane*8),4))
                # print('回读斜率与截距: %.8x/%.8x\n' % (readback_slope,readback_offset), end='')


            if measureLaneValue == 1:
                print('现在进行 "%s"的测量 \n' % vParam['TestPoint'], end='')
                self.chanel_switch(9,1)
                time.sleep(1)
                self._smu_itla.SetOutputState(False)
                self._smu_itla.SetMode('V','I',0.16)  # maximum 20mA
                self._smu_itla.SetSource(0)
                self._smu_itla.SetOutputState(True)

                soa_set_list = []
                soa_smu_List = []
                soa_dac_list = []
                soa_delta_list = []

                mea_delta = 0

                for vMea in range(get_SOA_mea_Start,get_SOA_mea_End-1,-get_SOA_set_mea_Step):
                    mSet = vMea
                    print(' -> SET = %7.3f(mA)  ' % (mSet/1000), end='')
                    soa_set_list.append(mSet/1000)

                    self.write(cal_board_dut_i2c_addr,0x60+(vLane*4),UintToList(int(mSet),32,8))
                    time.sleep(0.5)

                    mIsoa_SMU = - self._smu_itla.GetMeasure() * 1000 *1000 #  A * 1000 = mA    mA * 100 = 0.01 mA
                    print('    SMU=%7.3f(mA)  ' % (mIsoa_SMU/1000), end='')
                    soa_smu_List.append(mIsoa_SMU/1000)
                    time.sleep(0.2)

                    mIsoa_DAC = ListToUint(self.read(cal_board_dut_i2c_addr,0x60+(vLane*4),4))
                    soa_dac_list.append(mIsoa_DAC)
                    print('       DAC=%s    ' % mIsoa_DAC, end='')
                    time.sleep(0.2)

                    mIsoa_Delta = ((mSet) - (mIsoa_SMU)) /1000
                    soa_delta_list.append(mIsoa_Delta)
                    print('delta=%6.3f(mA)' % mIsoa_Delta, end='')
                    mea_delta += self._getDeltaColor(mIsoa_Delta,mSet,soa_verifySpec)

                    # mIsoa_DDM_ADC = ListToUint(self.read(cal_board_dut_i2c_addr,0x40+(vLane*2),2))
                    # print('       RT_DDM_AD5770R_SOA=%s    ' % mIsoa_DDM_ADC, end='')

                    print('\n', end='') 
                if(mea_delta > 0):
                        self.case_fail_num += 1
                report.REPORT().record_itla_dc_data(
                    CASE_ID=getTestIdDict[measureLaneName],
                    SET_List=soa_set_list,
                    SMU_List=soa_smu_List,
                    DAC_List=soa_dac_list,
                    Delta_List=soa_delta_list
                )
            time.sleep(0.2)
            self.write(cal_board_dut_i2c_addr,0x60+(vLane*4),UintToList(int(0),32,8))
            time.sleep(0.3)

            self._smu_itla.SetOutputState(False)
 
    def dut_enable(self,flag):
        self.CFG_SET('RT_DUT_CTRL_VCC_EN', flag)
        time.sleep(0.5)

    # 校准相关 end ####################################################
    def set_smu(self):

        # 初始化数字源表 
        self.connectSMU(comPort='COM28')
        time.sleep(1)
        self._smu_itla.SetOutputState(False)
        self._smu_itla.SetMode('V','I',0.02)  # maximum 20mA
        self._smu_itla.SetSource(0)
        self._smu_itla.SetOutputState(True)

        while True:
            mIcp_SMU = - self._smu_itla.GetMeasure() * 1000 *1000 #  A * 1000 = mA    mA * 100 = 0.01 mA
            print('    SMU=%7.3f(mA)  ' % (mIcp_SMU), end='')
            print('\n',end='')
            time.sleep(2)
