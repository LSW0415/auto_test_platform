"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.3  代码适配 ITLA 老化   适配自动化测试平台UI
 * 1、EN 上电
 * 2、对应通道 stat abs 1 模块在位  
 * 3、RT_DUT0_CTRL_ChLsb 设置 00页 0x80 0x81 0301
 * 4、对应通道的模块在位  则将00页的 0x84 0x85 先写0x0001  再写0x0008（可以先不实现）
 * 5、监控模块温度  DDM_DUT0_CaseTemp  I2C.FF[10].9A-9B  1LSB = 1/100 C  默认72℃
 * (RT_EVB_CTRL_DUT_CaseTEMP 设置默认温度)
 *
 * 主板 0 2 4
 * 子板 5 7 9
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
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG


class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

all_dut_address = {
    0 : 0x000000A0,
    1 : 0x000001A0,
    2 : 0x000002A0,
    3 : 0x000003A0,
    4 : 0x000004A0,
    5 : 0x000005A0,
    6 : 0x000006A0,
    7 : 0x000007A0,
}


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
        testFilePath = 'project/TEST/_A_T_BUN_C06CN6A/cfg/'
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
        print("PN: %s \n" % _vendorPN, end='')
        print("SN: %s \n" % _vendorSN, end='')
        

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
            # 进入到自动测试流程
            # 获取UID
            self.device_uid = UPLOAD_LOG().return_get_uid()
            print("dev_uid: %s \n" % self.device_uid)

            # 设置fileName
            self.fileName = _vendorPN
            # 设置toTestDriveName
            self.toTestDriveName = "BUN"
            # 设置toTaskName
            self.toTaskName = "ITLA老化工装"
            # 设置toTestTime
            self.toTestTime = None
            # 设置toTestNum
            self.toTestNum = self.test_case_all_num
            # 设置toTestUser
            self.toTestUser = "TAC GENRAY INC."
            # 设置toTestProjecName
            self.toTestProjecName = "BUN-ITLA"
            # 设置toDeviceType
            self.toDeviceType = "ITLA"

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
        time.sleep(0.05)

    # 通道选择和温度设置
    def select_channel_set_temperature(self,ch,target_temp):
        channel_num_addr = {
             0: 0x870,
             1: 0x872,
             2: 0x874,
             3: 0x876,
             4: 0x878,
             5: 0x87A,
             6: 0x87C,
             7: 0x87E,
        }

        select_channel_addr = channel_num_addr[ch]

        # 需要先将对应通道的0x70 置1
        self.write(select_channel_addr,0x70,0x01)
        time.sleep(0.05)
        
        
        # 先设置目标温度  转换为int类型
        target_tempH_int = int(target_temp * 256)
        target_tempH_list = UintToList(target_tempH_int,16,8)
        # 在对应通道的0x71中设置温度
        self.write(select_channel_addr,0x71,target_tempH_list)
        time.sleep(0.05)

        # 回读设置温度
        reread_target_temp = self.read(select_channel_addr,0x71,1)
        print('已设置目标温度: %7.3f(℃)' % reread_target_temp, end='')
        time.sleep(0.05)


    # 2025-12-11 由于模块需要特殊处理，需要对模块地址 0x000000A0 0x13页 0x98 0xA8 设置为0xFF
    def handle_osfp_dut_max_power(self,power, ch):

        dut_address = all_dut_address[ch]

        # 切页到 13页
        self.write(dut_address,0x7F,0x13)
        time.sleep(0.05)

        # 0x98 写 0xFF
        self.write(dut_address,0x98,power)
        time.sleep(0.05)
        self.write(dut_address,0xA8,power)
        time.sleep(0.05)

        # 回读设置值
        # 切页到 13页
        self.write(dut_address,0x7F,0x13)
        time.sleep(0.05)
        reread_value_1 = self.read(dut_address,0x98,1)
        reread_value_2 = self.read(dut_address,0xA8,1)
        print('已模块(0x%02X)设置0x98 0xA8 值为: 0x%02X 0x%02X' % (dut_address,reread_value_1,reread_value_2), end='')

    # 选择对应通道，只需要设置0（非使能）  1（使能）
    def dut_ctrl_mod(self,ch,flag):
        dut_ctrl_mod_channel_num_addr = {
             0: 0x870,
             1: 0x872,
             2: 0x874,
             3: 0x876,
             4: 0x878,
             5: 0x87A,
             6: 0x87C,
             7: 0x87E,
         }
        
        select_channel_addr = dut_ctrl_mod_channel_num_addr[ch]

        # 在0x40置flag
        self.write(select_channel_addr,0x40,int(flag))
        time.sleep(0.05)

    # 3、读取模块温度  A0.0E-0F  读取模块壳温
    def readDutCaseTemp(self,ch):
        dut_address = all_dut_address[ch]
        rt_dut_case_temp = ToTemperature(ListToUint(self.read(dut_address,0x0E,2)))
        print('模块温度: %7.3f(℃)' % rt_dut_case_temp , end='')
        print('\n', end='')
        return rt_dut_case_temp
    # 4、回读其他信息  FF.6A-6B  读取传感器温度
    def readOtherInfo(self):
        # 循环读取
        self.switchPageSelf(0xFFFFFFFF,0x00)
        print('\n', end='')

        EVB_STATUS_BITS = {
            "RT_EVB_STAT_EVB_TEMP_Ready": (0x74, 0),
            "RT_EVB_STAT_EVB_VCC3V3_Ready": (0x74, 1),
            "RT_EVB_STAT_DUT_VCC_Ready": (0x74, 2),
            "RT_EVB_STAT_DUT_ICC_Ready": (0x74, 3),
            "RT_EVB_STAT_DUT_CaseTEMP_Ready": (0x74, 4),
            "RT_EVB_STAT_MLX90614_Ready": (0x74, 5),
            "RT_EVB_STAT_Global_Ready": (0x74, 7),
        }

        not_ready_list = []
    # 先读取0x74和0x75寄存器的值
        reg_74 = self.read(0xFFFFFFFF, 0x74, 1)
        
        while True:
            try:
                # 读取TEMP 
                now = datetime.datetime.now()
                now_str = now.strftime("%Y-%m-%d %H:%M:%S")
                print('****** %s ******\n' % now_str , end='')

                for status_name, (reg, bit) in EVB_STATUS_BITS.items():
                    # 选择对应的寄存器值
                    reg_val = reg_74
                    # 检测该位是否为0
                    if (reg_val & (1 << bit)) == 0:
                        not_ready_list.append(status_name)
                
                self.switchPageSelf(0xFFFFFFFF,0x00)

                DDM_EVB_TEMP = ToTemperature(ListToUint(self.read(0xFFFFFFFF,0x60,2)))
                print('DDM_EVB_TEMP = %7.3f(C) \n' % DDM_EVB_TEMP, end='')

                DDM_EVB_VCC3V3 = ListToUint(self.read(0xFFFFFFFF,0x62,2))
                print('DDM_EVB_VCC3V3 = %7.3f \n' % DDM_EVB_VCC3V3, end='')
                

                DDM_DUT_VCC = ListToUint(self.read(0xFFFFFFFF,0x64,2))
                print('DDM_DUT_VCC = %7.3f \n' % DDM_DUT_VCC, end='')
                

                DDM_DUT_ICC = ListToUint(self.read(0xFFFFFFFF,0x66,2))
                print('DDM_DUT_ICC = %7.3f \n' % DDM_DUT_ICC, end='')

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
   
    def read_set_parameter(self):
        testFilePath = 'project/TEST/_A_T_BUN_C06CN6A/cfg/'
        testFileName = 'parameterData.xlsx'
        read_set_param = self.testP_cfg.getSetParameter_excel(testFilePath,testFileName)
        return read_set_param
    
    def time_title(self):
       time_title = time.strftime(" -> %Y%m%d-%H%M%S", time.localtime())
       return time_title
    
    def check_value_range(self,data_list, target=70, error_range=0.5):
        new_data_list = data_list[1:]   # 去除第一个过冲的数据
        max_val = max(new_data_list)
        min_val = min(new_data_list)
        
        max_diff = max_val - target
        min_diff = min_val - target
        
        max_in_range = abs(max_diff) <= error_range
        min_in_range = abs(min_diff) <= error_range

        print("\n", end='')
        print("本轮测试温度最大值：%7.3f(℃)\n" % (max_val), end='')
        print("本轮测试温度最小值：%7.3f(℃)\n" % (min_val), end='')
        print("正差值：%7.3f(℃)  负差值：%7.3f(℃)\n" % (max_diff,min_diff), end='')

        if max_in_range and min_in_range:
            self.fail_num = 1

    def delta_time(self,start_t,end_t):
        delta_time = end_t - start_t

        # 转换为小时、分钟、秒
        hours = int(delta_time // 3600)
        minutes = int((delta_time % 3600) // 60)
        seconds = delta_time % 60

        # 格式化输出
        time_str = []
        if hours > 0:
            time_str.append(f"{hours}小时")
        if minutes > 0:
            time_str.append(f"{minutes}分钟")
        time_str.append(f"{seconds:.2f}秒")

        print('达到目标温度用时：', end='')
        print(f"{''.join(time_str)}")
        print('\n', end='')
    
    # 开始自动化校准/测试
    def do_auto_test(self,args):
        'auto_test --- auto test'
        get_test_case_H_temperature = int(getTestName['test_case_0'])
        # 获取到设定的参数值
        get_read_setParam = self.read_set_parameter()
        # 壳温告警温度
        self.alarmCaseTempMax = get_read_setParam['alarmCaseTempMax']
        # 最大常温
        self.normalTempMax = get_read_setParam['normalTempMax']
        # 最小常温
        self.normalTempMin = get_read_setParam['normalTempMin']
        # 高温目标温度
        self.targetTempH = get_read_setParam['targetTempH']
        # 测试通道选择
        self.select_channel = int(get_read_setParam['select_channel'])
        # 测试时长
        self.testDuration = int(get_read_setParam['testDuration'])

        # 允许的误差范围
        error_range = 0.5
        self.fail_num = 0

        test_result_show_label = self.return_label()
        try:
            if get_test_case_H_temperature == 1:

                # 主板 0 2 4
                # 子板 5 7 9
                bun_itla_channel = [
                    0,
                    2,
                    4,
                    5,
                    7,
                    9
                ]
                for vLane in range(len(bun_itla_channel)):
                    vParam = bun_itla_channel[vLane]
                    tBUN_ITLA_CH_TEMP = f'test_temp_{vLane}'
                    tg_ch_temp = int(getTestName[tBUN_ITLA_CH_TEMP])

                    # print("vParam = %s %s\n" % (vParam,type(vParam)), end='')
                    # print("tBUN_ITLA_CH_TEMP = %s %s\n" % (tBUN_ITLA_CH_TEMP,type(tBUN_ITLA_CH_TEMP)), end='')
                    # print("tg_ch_temp = %s %s\n" % (tg_ch_temp,type(tg_ch_temp)), end='')

                    if tg_ch_temp == 1:
                        print('-----------进行CH%d测试-----------\n' % vParam, end='')

                        # 1、CTRL_MOD_PWR_EN 上电 置1
                        self.CFG_SET(f'RT_DUT'+str(vParam)+'_CTRL_MOD_PWR_EN',1)
                        time.sleep(0.1)
                        is_rt_dut_ctrl_mod_pwr_en_ready = self.CFG_GET(f'RT_DUT'+str(vParam)+'_CTRL_MOD_PWR_EN')
                        if is_rt_dut_ctrl_mod_pwr_en_ready == 1:
                            time.sleep(3)
                            is_RT_DUT_ABS = self.CFG_GET(f'RT_DUT'+str(vParam)+'_ABS')
                            # 1-1、abs 检测模块是否在位 
                            if is_RT_DUT_ABS == 1:
                                print('CH%d设置EN完成,模块在位\n' % vParam, end='')
                            else:
                                print('CH%d设置EN完成,模块不在位\n' % vParam, end='')
                                continue
                        else:
                            print('CH%d设置EN失败\n' % vParam, end='')
                            self.fail_num = 1
                            continue

                        # 2、设置RT_DUT0_CTRL_ChLsb 0x301
                        self.CFG_SET(f'RT_DUT'+str(vParam)+'_CTRL_ChLsb',0x301)


                        # 3、开始计时
                        self.start_time = time.time()
                        test_duration_seconds = (1 / 6) * 3600.0  # 转换为秒

                        # 4、测试监测温度 1LSB=100C
                        case_temp = self.CFG_GET(f'DDM_DUT' + str(vParam) + '_CaseTemp')
                        bun_itla_monitor_ch_temp = ToTemperature_100(case_temp)
                        print('监测温度：%7.3f(℃)\n' % (bun_itla_monitor_ch_temp), end='')
                        # 存储温度数据
                        record_case_temp_list = []
                        flog = 0
                        while True:
                            # 检查是否超过运行时长
                            elapsed_time = time.time() - self.start_time
                            if elapsed_time > test_duration_seconds:  # 半小时
                                print(f"\n运行时间已达{elapsed_time/3600:.1f}小时，超过设定时间，控温停止\n")
                                break
                            case_temp = self.CFG_GET(f'DDM_DUT' + str(vParam) + '_CaseTemp')
                            record_case_temp = ToTemperature_100(case_temp)
                            logTime = self.time_title()
                            print('%s -- ' % logTime, end='')
                            print('监测温度：%7.3f(℃)\n' % (record_case_temp), end='')
                            if (record_case_temp >= self.targetTempH) & (flog == 0):
                                # 5、测试温度能否稳定10分钟
                                temp_compliance_time = time.time()
                                self.delta_time(self.start_time, temp_compliance_time)
                                flog = 1

                            if flog == 1:
                                
                                record_case_temp_list.append(record_case_temp)
                            time.sleep(30)
                        # 6、CTRL_MOD_PWR_EN 下电 置0
                        self.CFG_SET(f'RT_DUT'+str(vParam)+'_CTRL_MOD_PWR_EN',0)
                        time.sleep(3)
                        # 6-2、设置RT_DUT0_CTRL_ChLsb 0x001
                        self.CFG_SET(f'RT_DUT'+str(vParam)+'_CTRL_ChLsb',0x001)
                        self.check_value_range(record_case_temp_list, self.targetTempH, error_range)
                        # 7、提供显示结果 UI显示
                        if self.fail_num > 0:
                            self.get_test_conclusion(0)
                            self.get_result_state("FAIL")
                            self.set_result_state(test_result_show_label)
                        else:
                            self.get_test_conclusion(1)
                            self.get_result_state("PASS")
                            self.set_result_state(test_result_show_label)
                        logTime = self.time_title()
                        print('%s -- ' % logTime, end='')
                        print("CH%d测试完成\n" % vParam, end='')
                #     # 进行测试记录备份
                report.REPORT.get_test_conclusion(self,self.fail_num)
                  
            else:
                print('未开启任何测试用例，请先选择测试用例！！！\n', end='')
        except Exception as e:
            print("\n程序出错：")
            print("详细的错误位置信息：")
            exc_type, exc_obj, exc_tb = sys.exc_info()
            filename = exc_tb.tb_frame.f_code.co_filename
            line_number = exc_tb.tb_lineno
            print(f"错误发生在文件: {filename} 的第 {line_number} 行")
            print(f"错误类型: {exc_type}")
            print(f"错误信息: {e}")
