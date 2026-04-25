"""
 ******************************************************************************
 *
 * 该部分的py代码是用于做脚本自动化测试使用
 * v0.1  第一版，自制单模/多模 4通道(4进4出) 光衰减器项目 适配自动化测试平台
 * 校准OPM (校验OPM)  -- 如果硬件支持
 * 校准VOA 校验VOA
 OSW_OUT1_OPM 光源原始值
 OSW_VOA_OUT2_OPM VOA2 VOA输出值
 光源原始值 - VOA输出值 = 衰减值
 *
 /* ===========================================================================
EEPROM 校准数据映射
    0~1         波长
    2~3         校准点数（自动根据 Excel 行数） max 200 
    4~5         手动偏移
    16~19       校准日期
    32~47       校准人员
总计：48B。

    48~447      gate 数组       默认截距   0xFFFF
    448~1247    slope 数组      默认斜率   0x00004000
    1248~2047   offset 数组     默认截距   0x00000000
总计：400 + 800 + 800 = 2000B；metadata(48B) + payload(2000B) = 2048B。

注意： 每次更新eeprom需要重启设备

=========================================================================== */
#if DEV_EEPROM_SUPPORT

enum EEPROM_CH {
    ENUM_EEPROM_CH_VOA0,
    ENUM_EEPROM_CH_VOA1,
    ENUM_EEPROM_CH_VOA2,
    ENUM_EEPROM_CH_VOA3,
    ENUM_EEPROM_CH_OPM0,
    ENUM_EEPROM_CH_OPM1,
    ENUM_EEPROM_CH_OPM2,
    ENUM_EEPROM_CH_OPM3,
    ENUM_EEPROM_CH_MAX,
};
******************************************************************************
"""

import time
import collections
import statistics
from common.converter import *
from device.eeprom.i2c import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD
from dut.evb_i2cm import PROJECT_CMD as EVB_I2CM_PRO_CMD
from rdi.i2cm import cmd as _RDI_I2CM_CMD
import instrument
from instrument import i2cm

from instrument.opm.opm  import *
from instrument.osw.osw2 import *
from instrument.osc      import *
from instrument.voa.voa2      import VOA2

from common.testReport import report
import openpyxl as xl
from common.autoTest.parameter_cfg import PARAMETER_CFG
from common.autoTest.option_select import OPTION_SELECT
import datetime

from common.autoTest.sUI_execute_test.aTs_show_log import PrintToTextApp
from common.autoTest.parameter_cfg import PARAMETER_CFG as pCFG
from common.autoTest.option_select import OPTION_SELECT as oSelect
from common.autoTest.sUI_generate_report.aTs_report_generate import GENERATE_REPORT
from common.autoTest.sUI_database.aTs_upload_log import UPLOAD_LOG

OPM_VERIFY_SPEC = [
    # start  stop   alarm_TH   warn_TH
    # ( 99.9,  40.1,    0.50,      0.25 ),
    ( 60.0,   -0.1,    0.20,      0.1 ),
]
is_voa_type = 1  # 1 单模 2 多模

class PWD(object):
    NORMAL  = 0x00000000
    FACTORY = 0xD1E95B93
    DIAG    = 0xC215D5F3

    VENDOR  = 0xE3AAC7A2
    REBOOT  = 0xE37A97A1

class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='VOA')

    def do_init(self, args):
        'init --- Init for VOA'

        # do basic configuration
        self.initBasicConfig()

        print('\n Reboot DUT  ........................... ')
        self.Reboot()
        print('Done.\n')

        print('\n (Done)\n')
        return False

    def _setVDAC(self, vLane, vDAC):
        # self.SwitchPage(0xC0)
        self.Write(0x40+(vLane*2), [(vDAC>>8)&0xFF, (vDAC>>0)&0xFF])
        time.sleep(0.5)

    def _strictly_increasing(self, L):
        return all(x<y for x, y in zip(L, L[1:]))

    def _strictly_decreasing(self, L):
        return all(x>y for x, y in zip(L, L[1:]))

    def _getDeltaColor(self, vDelta, vATT):
        for (vAttStart,vAttEnd,vAlarmTH,vWarnTH) in OPM_VERIFY_SPEC:
            if (vATT <= vAttStart) and (vATT >= vAttEnd):
                if abs(vDelta) > vAlarmTH:
                    print('             F', end='')
                    self.fail_num += 1
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    print('             W', end='')
                    self.pass_num += 1
                    return 'YELLOW'
                else:
                    print('             P', end='')
                    self.pass_num += 1
                    return 'NORMAL'
        return 'NORMAL'

    def _getATT(self, vLane, vDAC):
        # set VDAC
        self._setVDAC(vLane, vDAC)

        # read OPM power
        vOPM = round(self._opm.GetPower(),3)

        # attenuation
        vATT = round(vOPM,2)
        if vATT < 0.0:
            vATT = 0.0

        return (vOPM, vATT)

    def _scanATT(self, vLane, vVdacStart, vVdacEnd, vMaxATT=40.0, bOnlyFindMinATT=False):
        vVdacStep  = 0x20
        vDirection = 1

        # if self._darkVOA[vLane]:
        #     # dark mode, use the reversed sequence
        #     (vVdacStart, vVdacEnd) = (vVdacEnd, vVdacStart)
        #     vVdacStep  = -vVdacStep
        #     vDirection = -vDirection

        (vMinATT,vMinDAC) = (vMaxATT,vVdacStart)
        aScanTable = collections.OrderedDict()
        vATT_Prev = -1
        vDAC = vVdacStart
        while True:
            print('     DAC: %.4X' % vDAC,end='')
            (vOPM, vATT) = self._getATT(vLane, vDAC)
            print('     OPM: %7.3fdBm' % vOPM,end='')
            print('     ATT: %5.2fdB' % vATT,end='')

            # record this point
            vATT_ZoomIn = int(round(vATT*100))
            print('/%.4X   ' % vATT_ZoomIn,end='')
            if (vATT_ZoomIn > vATT_Prev) or bOnlyFindMinATT:
                aScanTable[vATT_ZoomIn] = [vDAC]
                print('         ')
            else:
                if vATT_ZoomIn == vATT_Prev:
                    aScanTable[vATT_ZoomIn].append(vDAC)
                    vDAC_Averaged = int(statistics.mean(aScanTable[vATT_ZoomIn]))
                    print('DAC[%.4X]'%vDAC_Averaged,end='')
                else:
                    print('(ignored)',end='')

                vDAC += vVdacStep
                print('     (step: %.4X)\n' % vVdacStep,end='')

                # end VDAC has reached, stopped
                # if self._darkVOA[vLane]:
                #     if vDAC <= vVdacEnd:
                #         break
                # else:
                #     if vDAC >= vVdacEnd:
                #         break

                continue

            # dynamic change DAC step
            vATT_Delta = abs(vATT_ZoomIn - vATT_Prev)
            vATT_Prev  = vATT_ZoomIn
            if vATT_Delta >= 10:
                vVdacStep -= 0x20 * vDirection
            elif vATT_Delta >= 5:
                pass
            else:
                vVdacStep += 0x10 * vDirection
            if vVdacStep * vDirection <= 0:
                # correct direction
                vVdacStep = 0x10 * vDirection
            print('     (step: %.4X)' % vVdacStep,end='')

            print('\n',end='')

            if bOnlyFindMinATT:
                if vATT <= vMinATT:
                    (vMinATT,vMinDAC) = (vATT,vDAC)
                else:
                    if vATT-vMinATT > 0.2:
                        return (vMinATT,vMinDAC)

            vDAC += vVdacStep

            # end attenuation has reached, stopped
            if vATT > vMaxATT:
                break

            # end VDAC has reached, stopped
            # if self._darkVOA[vLane]:
            #     if vDAC <= vVdacEnd:
            #         break
            # else:
            #     if vDAC >= vVdacEnd:
            #         break

        # only return the VOA monotonic attenuation range
        return self._getMonotonicRange(aScanTable)
    
    def _getMonotonicRange(self, aDict, bAscender=True):
        aResult = collections.OrderedDict()

        keys = list(aDict.keys())
        if bAscender:
            bp1 = min(keys)
            bp2 = max(keys)
        else:
            bp1 = max(keys)
            bp2 = min(keys)

        for k in keys[keys.index(bp1) : keys.index(bp2)+1]:
            aResult[k] = aDict[k]
        keys = list(aResult.keys())

        # make sure this is strict monotonic dict
        if ((bAscender and not self._strictly_increasing(keys)) or
            (not bAscender and not self._strictly_decreasing(keys))):
            self.Printf('-------------------------------------------------------------\n', bHighlight='RED')
            self.Printf('  Warning: Non-Strict Monotonic Range Detected !!!           \n', bHighlight='RED')
            self.Printf('-------------------------------------------------------------\n', bHighlight='RED')

        return aResult

    def _scanMinATT(self, vLane):
        'scan to find the minimum attenuation point'

        vMinVDAC = 0
        vMaxVDAC = 65535

        print(' -> Set VDAC to Pseudo Minimum Attenuation ... ')
        vDAC = (vMinVDAC,vMaxVDAC)[self._darkVOA[vLane]]
        self._setVDAC(vLane, vDAC)
        time.sleep(1)
        print('Done.\n')

        # get the possiable maximum value of minimum attenuation
        vOPM = self._opm.GetPower()
        vMinATT = self._oscPower - vOPM

        print(' -> Find the Minimum Attenuation VDAC Value:\n')
        (vMinATT,vMinDAC) = self._scanATT(vLane, vMinVDAC, vMaxVDAC, vMinATT+0.5, True)

        return (vMinATT, vMinDAC)

    def calibrate(self, vLane, vWavelength):
        aWavelengthRangeTable_single_mode = [1270,1290,1310,1330]
        aWavelengthRangeTable_multimodal = [850,850,850,850]
        if is_voa_type == 1:
            aWavelengthRangeTable = aWavelengthRangeTable_single_mode
        elif is_voa_type == 2:
            aWavelengthRangeTable = aWavelengthRangeTable_multimodal

        print(aWavelengthRangeTable[vWavelength])   

        print('\n======================== Wavelength [%d] ==========================================\n' % vWavelength, end='')

        # 对光源进行操作

        print('Set OPM Wavelength (%dnm) .............. ' % vWavelength)
        self._opm.SetWavelength(vWavelength)
        print('Done.\n')

        # print('Get OSC Output Power ..................... ')
        # self._osw.Activate([0,0])
        # vOscTXPWR = self._opm.GetPower() - self._oswIL[vWavelength]
        # print('Done.\n')
        # self._oscPower = round(vOscTXPWR,3)
        # print(' -> OSC Output Power: %.3f (dBm)\n' % self._oscPower)
        # self._osw.Activate([0,1])

        print('Locate LUT Start ......................... ')
        # if vLane == 850:

        vLUTSizeMax = 4096  #
        vLutStart = vLUTSizeMax*vLane
        vLutWavelength = vLutStart
        vLutNumStart = vLutStart + 0x2 
        vLutManualOffset = vLutStart + 0x4   # 手动偏移
        vLutGateStart = vLutStart + 0x30    # 48-447  
        vLutSlopeStart = vLutStart + 0x1C0  # slope
        vLutOffsetStart = vLutStart + 0x4E0 # offset

        print('(LutStart[%.4X]) \n' % vLutStart, end='')
        print('(vLutWavelength[%.4X]) \n' % vLutWavelength, end='')
        print('(vLutNumStart[%.4X]) \n' % vLutNumStart, end='')
        print('(vLutManualOffset[%.4X]) \n' % vLutManualOffset, end='')
        print('(vLutGateStart[%.4X]) \n' % vLutGateStart, end='')
        print('(vLutSlopeStart[%.4X]) \n' % vLutSlopeStart, end='')
        print('(vLutOffsetStart[%.4X]) \n' % vLutOffsetStart, end='')

        write_default_slope = []
        write_default_offset = []
        write_default_wavelength = []
        write_default_gate = []

        # 写入对应通道波长
        cal_wavelength = int(vWavelength)&0xFFFF
        cal_wavelength_low = int(cal_wavelength) & 0xFF
        cal_wavelength_high = int(cal_wavelength >>8) & 0xFF
        write_default_wavelength.append(cal_wavelength_low)
        write_default_wavelength.append(cal_wavelength_high)
        self._eeprom.Write(vLutWavelength, write_default_wavelength)
        time.sleep(0.2)

        # 写入默认截距
        default_gate_low = int(65535)&0xFF
        default_gate_high = int(65535 >>8)&0xFF
        write_default_gate.append(default_gate_low)
        write_default_gate.append(default_gate_high)
        self._eeprom.Write(vLutGateStart, write_default_gate)
        time.sleep(0.2)


        # 写入默认的斜率截距  斜率 0xFFFF  截距 0x0000
        
        default_slope_1 = int(16384) & 0xFFFFFFFF
        default_slope_2 = int(16384 >> 8) & 0xFFFFFFFF
        default_slope_3 = int(16384 >> 16) & 0xFFFFFFFF
        default_slope_4 = int(16384 >> 24) & 0xFFFFFFFF
        write_default_slope.append(default_slope_1)
        write_default_slope.append(default_slope_2)
        write_default_slope.append(default_slope_3)
        write_default_slope.append(default_slope_4)
        self._eeprom.Write(vLutSlopeStart, write_default_slope)
        time.sleep(0.2)
        # eeprom_slope = self._eeprom.Read(vLutSlopeStart, 100)
        # print("eeprom_slope: %s" % eeprom_slope, end='')

        default_offset_1 = int(0x0000) & 0xFFFFFFFF
        default_offset_2 = int(0x0000 >> 8) & 0xFFFFFFFF
        default_offset_3 = int(0x0000 >> 16) & 0xFFFFFFFF
        default_offset_4 = int(0x0000 >> 24) & 0xFFFFFFFF
        write_default_offset.append(default_offset_1)
        write_default_offset.append(default_offset_2)
        write_default_offset.append(default_offset_3)
        write_default_offset.append(default_offset_4)
        self._eeprom.Write(vLutOffsetStart, write_default_offset)
        time.sleep(0.2)

        # eeprom_offset = self._eeprom.Read(vLutOffsetStart, 100)
        # print("eeprom_offset: %s" % eeprom_offset, end='')

        # 重启设备
        print('写入初始数据，重启设备 等待设备重新连接 ', end='')
        self.Reboot()
        time.sleep(1)
        print('\n',end='')
        wait_time = 15
        for i in range(0,wait_time,1):
            print(' *', end='')
            time.sleep(1)
        print('Done.\n', end='')

        print('使能VOA输出 ........................ ')
        self.voa.write(0xFFFFFFFF,0x48,1)   # RT_EVB_CTRL_PWR_EN
        time.sleep(0.2)
        # 回读是否写入正确
        callback_voa_pwr_en = self.voa.read(0xFFFFFFFF,0x48,1)
        if callback_voa_pwr_en == 1:
            print("使能VOA输出成功！ value: %s" % callback_voa_pwr_en, end='')
        else:
            print("使能VOA输出失败！ value: %s, 退出测试" % callback_voa_pwr_en, end='')
            return
        print('Done.\n')

        time.sleep(0.1)

        print('开始校准: \n')
        # cal_min_dAC = 0
        # cal_max_dAC = 37677
        # cal_point_count = 100
        # # 计算固定步长（整数）
        # # 100 个点 → 99 个间隔
        # cal_step = (cal_max_dAC - cal_min_dAC) // (cal_point_count - 1)
        # # 生成校准点
        # aCalData = [cal_min_dAC + i * cal_step for i in range(cal_point_count)]
        # # 强制把最后一个点修正为 65535（避免整除误差）
        # aCalData[-1] = cal_max_dAC
        # for cal_dac in aCalData:

        # # 存储校准数据
        cal_num = 0
        aCalibrateTable = []
        self._calibrateMap = [   # 0 - 31920
            # ATT_START   ATT_END   ATT_STEP   380
            (0, 15200+1, 1520),         # 10个点
            (15200, 19760+1, 190),        # 24个点
            (19760, 31920+1, 95),         # 129个点   共计153个点
        ]
        
        for (vAttStart,vAttEnd,vAttStep) in self._calibrateMap:
            vAttStart = (int)(vAttStart)
            vAttEnd   = (int)(vAttEnd)
            vAttStep  = (int)(vAttStep)
            for vATT in [x for x in range(vAttStart,vAttEnd,vAttStep)]:
                # 先读取当前光源到参考功率计的值
                self.osw_6102c.Activate_osw_6102c([0,0])
                time.sleep(2)
                vOPM = self._opm.GetPower()
                read_ref_opm_value = round((vOPM),2)
                print('ref_opm: %.2f dBm  ' % read_ref_opm_value, end='')

                # 切换通道 读取不同dac值下的到参考功率计的值
                self.osw_6102c.Activate_osw_6102c([0,1])
                time.sleep(2)
                self._setVDAC(vLane, vATT)
                time.sleep(0.2)
                print('cal_dac: %d  ' % vATT, end='')
                # 回读
                read_back_value = ListToUint(self.voa.Read(0x40+vLane*2,2))
                print("回读dac: %d   " % (read_back_value),end='')
                # 读取当前参考功率值
                vOPM_2 = self._opm.GetPower()
                read_ref_opm_value_2 = round((vOPM_2),2)
                print('ref_opm_2: %.2f dBm ' % read_ref_opm_value_2, end='')

                # 两次opm差值
                opm_diff = read_ref_opm_value - read_ref_opm_value_2
                print('opm_diff: %.2f dBm \n' % opm_diff, end='')

                cal_num += 1
                cal_data = (vATT, (opm_diff*100))
                aCalibrateTable.append(cal_data)
                time.sleep(0.2)

        print('生成LUT内容 .................... \n', end='')
        print('校准点数：%d \n' % cal_num, end='')
        VOA_LUT_GATE_LIST = []
        VOA_LUT_SLOPE_LIST = []
        VOA_LUT_OFFSET_LIST = []
        VOA_LUT_CAL_NUM_LIST = []
        VOA_LUT_CAL_WAVELENGTH_LIST = []
        VOA_LUT_CAL_MANUAL_OFFSET_LIST = []
        for i in range(len(aCalibrateTable)-1):
            (CAL_DAC_0,CAL_OPM_DIFF_0) = aCalibrateTable[i]
            (CAL_DAC_1,CAL_OPM_DIFF_1) = aCalibrateTable[i+1]
            
            voa_slope = (CAL_DAC_1 - CAL_DAC_0) / int(CAL_OPM_DIFF_1 - CAL_OPM_DIFF_0)
            voa_offset = CAL_DAC_0 - voa_slope * CAL_OPM_DIFF_0

            voa_slope_hex = int(round(voa_slope * 16384)) & 0xFFFFFFFF
            voa_offset_hex = int(round(voa_offset)) & 0xFFFFFFFF

            print('Gate:   %.4x  ' % int(CAL_OPM_DIFF_1), end='')
            print('Slope:  %.8x  ' % (voa_slope_hex), end='')
            print('Offset: %.8x  ' % (voa_offset_hex), end='')
            print('\n', end='')

            # GATE
            voa_gate_low = (int(CAL_OPM_DIFF_1)>>0)&0xFF
            voa_gate_high = (int(CAL_OPM_DIFF_1)>>8)&0xFF
            VOA_LUT_GATE_LIST.append(voa_gate_low)
            VOA_LUT_GATE_LIST.append(voa_gate_high)

            # SLOPE
            voa_slope_low1 = int(voa_slope_hex) & 0xFF
            voa_slope_low2 = int(voa_slope_hex>>8) & 0xFF
            voa_slope_high1 = int(voa_slope_hex>>16) & 0xFF
            voa_slope_high2 = int(voa_slope_hex>>24) & 0xFF
            VOA_LUT_SLOPE_LIST.append(voa_slope_low1)
            VOA_LUT_SLOPE_LIST.append(voa_slope_low2)
            VOA_LUT_SLOPE_LIST.append(voa_slope_high1)
            VOA_LUT_SLOPE_LIST.append(voa_slope_high2)

            # OFFSET
            voa_offset_low1 = int(voa_offset_hex) & 0xFF
            voa_offset_low2 = int(voa_offset_hex>>8) & 0xFF
            voa_offset_high1 = int(voa_offset_hex>>16) & 0xFF
            voa_offset_high2 = int(voa_offset_hex>>24) & 0xFF
            VOA_LUT_OFFSET_LIST.append(voa_offset_low1)
            VOA_LUT_OFFSET_LIST.append(voa_offset_low2)
            VOA_LUT_OFFSET_LIST.append(voa_offset_high1)
            VOA_LUT_OFFSET_LIST.append(voa_offset_high2)

        # 设置 对应通道波长
        cal_wavelength = int(vWavelength)&0xFFFF
        cal_wavelength_low = int(cal_wavelength) & 0xFF
        cal_wavelength_high = int(cal_wavelength >>8) & 0xFF
        VOA_LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_low)
        VOA_LUT_CAL_WAVELENGTH_LIST.append(cal_wavelength_high)
        

        # 设置手动偏移
        manual_offset = 0x0
        cal_manual_offset_low = int(manual_offset) & 0xFF
        cal_manual_offset_high = int(manual_offset >>8) & 0xFF
        VOA_LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_low)
        VOA_LUT_CAL_MANUAL_OFFSET_LIST.append(cal_manual_offset_high)

        # 设置校准点数
        cal_num_flag_low = int(cal_num) & 0xFF
        cal_num_flag_high = int(cal_num >>8) & 0xFF
        VOA_LUT_CAL_NUM_LIST.append(cal_num_flag_low)
        VOA_LUT_CAL_NUM_LIST.append(cal_num_flag_high)

        print('在内存中写入LUT数据 ................ ')
        self._eeprom.Write(vLutWavelength, VOA_LUT_CAL_WAVELENGTH_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutManualOffset, VOA_LUT_CAL_MANUAL_OFFSET_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutNumStart, VOA_LUT_CAL_NUM_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutGateStart, VOA_LUT_GATE_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutSlopeStart, VOA_LUT_SLOPE_LIST)
        time.sleep(0.2)
        self._eeprom.Write(vLutOffsetStart, VOA_LUT_OFFSET_LIST)
        time.sleep(0.2)
        print('Done.\n')

        # 重启设备
        print('写入校准数据，重启设备 等待设备重新连接 ', end='')
        self.Reboot()
        time.sleep(1)
        for i in range(0,wait_time,1):
            print(' *', end='')
            time.sleep(1)
        print('Done.\n', end='')




    def verify(self, vLane, vWavelength):
        VERIFY_ATT_TABLE = [
            # AttStart AttEnd AttStep
            (0,  4000,   50),
        ]

        print('\n======================== Wavelength [%d] ==========================================\n' % vWavelength,end='')

        print('Set OPM Wavelength (%dnm) .............. ' % vWavelength,end='')
        self._opm.SetWavelength(vWavelength)
        print('Done.\n',end='')

        print('使能VOA输出 ......... ')
        self.voa.write(0xFFFFFFFF,0x48,1)   # RT_EVB_CTRL_PWR_EN
        # 回读是否写入正确
        callback_voa_pwr_en = self.voa.read(0xFFFFFFFF,0x48,1)
        if callback_voa_pwr_en == 1:
            print("使能VOA输出成功！ value: %s" % callback_voa_pwr_en, end='')
        else:
            print("使能VOA输出失败！ value: %s, 退出测试" % callback_voa_pwr_en, end='')
            return
        print('Done.\n')

        print('开始校验: \n')
        for (vAttStart,vAttEnd,vAttStep) in VERIFY_ATT_TABLE:
            print(' -----  衰减范围: [%5.3f, %5.3f, %5.3f]  ----- \n' % (vAttStart,vAttEnd/100,vAttStep/100),end='')
            vAttStart = (int)(vAttStart)
            vAttEnd   = (int)(vAttEnd)
            vAttStep  = (int)(vAttStep)
            for vATT in [x for x in range(vAttStart,vAttEnd,vAttStep)]:
                
                self.osw_6102c.Activate_osw_6102c([0,0])
                time.sleep(5)
                vOPM = self._opm.GetPower()
                read_ref_opm_value = round((vOPM),2)
                print('REF_OPM: %.2f (dBm)  ' % read_ref_opm_value, end='')

                # set attenuation
                self.SwitchPage(0x00)
                time.sleep(0.2)
                self._setVDAC(vLane, (vATT))
                vATT_d_100 = vATT/100
                print("    ATT: %.2f (dB)" % (vATT_d_100), end='')
                # read OPM power
                self.osw_6102c.Activate_osw_6102c([0,1])
                time.sleep(5)
                print('    OPM: ',end='')
                vOPM2 = round(self._opm.GetPower(),2)
                print('%6.2f (dBm)' % vOPM2, end='')

                # attenuation
                print('    Delta: ',end='')
                vDelta = round(vOPM-vOPM2,2) - vATT_d_100
                print('%5.2f (dB)' % vDelta, end='')
                bHighlight=self._getDeltaColor(vDelta,vATT_d_100)

                self.SwitchPage(0xC0)
                time.sleep(0.2)
                self.EnterPwdSelf(0xFFFFFFFF,PWD.FACTORY)
                time.sleep(0.2)
                read_back_ddm_dac_value = ListToUint(self.voa.Read(0x8A+vLane*2,2))
                print("   回读ddm_dac: %d   " % (read_back_ddm_dac_value),end='')

                print('\n')

        print('Disable VOA Output ......... ')
        self.voa.write(0xFFFFFFFF,0x48,0)   # RT_EVB_CTRL_PWR_EN
        # 回读是否写入正确
        callback_voa_pwr_en = self.voa.read(0xFFFFFFFF,0x48,1)
        if callback_voa_pwr_en == 0:
            print("失能VOA输出成功！ value: %s" % callback_voa_pwr_en, end='')
        else:
            print("失能VOA输出失败！ value: %s, 退出测试" % callback_voa_pwr_en, end='')
            return
        print('Done.\n')

    def EnterPwdSelf(self,i2cAddr,pwd):
        # I2C.FF.7B-7E
        self.write(i2cAddr,0x7B,UintToList(pwd,32,8))
        time.sleep(0.2)

    def do_calibrate(self, args):
        'calibrate {<lane>} --- Calibrate for VOA'

        _pass_num_this_test = 0
        _fail_num_this_test = 0
        _all_statistical_time = 0
        _cal_statistical_time_list = []
        _mea_statistical_time_list = []

        # re-connect RDI
        get_rdi.Connect()

        # show information


        # 根据参数，选择对应通道

        # 初始化参考功率计
        print('Init OPM ................................. ',end='')
        self._opm = OPM()
        print('Done. (DeviceName: %s)\n' % self._opm.GetDeviceName(),end='')

        # 初始化光开关
        # self.Printf('Init OSW ................................. ')
        # self._osw = OSW2(self._instrument, sType='OSW-6102')
        # self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        # 循环遍历待测试通道  4通道   0 多模全是850  1\2\3\4单模1270/1290/1310/1330
        chanel_table = [0,1,2,3]
        chanel_wavelength_single = [1270,1290,1310,1330]
        chanel_wavelength_multimodal = [850,850,850,850]
        if is_voa_type == 1:
            chanel_wavelength = chanel_wavelength_single
        elif is_voa_type == 2:
            chanel_wavelength = chanel_wavelength_multimodal

        for item in chanel_table:
            # 提取所有LaneID（每个元组的第一个元素）
            vLane = item
            print(item)
            cal_LaneName = f'calibrate_CH_{vLane}'
            calLaneValue = int(getTestName[cal_LaneName])
            measure_LaneName = f'measure_CH_{vLane}'
            measure_LaneValue = int(getTestName[measure_LaneName])

            print(cal_LaneName)
            print(calLaneValue)
            print(measure_LaneName)
            print(measure_LaneValue)
            
            if calLaneValue == 1:
                (cal_start_time,cal_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)
                print(chanel_wavelength[vLane])
                self.calibrate(vLane,chanel_wavelength[vLane])

                (cal_end_time,cal_end_time_str) = report.REPORT.getRportParameters_single_end_time_process(self)
                _cal_statistical_time_list.append((cal_end_time - cal_start_time)) 



            if measure_LaneValue == 1:
                (mea_start_time,mea_start_time_str) = report.REPORT.getRportParameters_single_start_time_process(self)
                self.verify(vLane,chanel_wavelength[vLane])
                
                if self.fail_num < 1:
                    _pass_num_this_test += 1
                    _fail_num_this_test = 0
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"PASS")
                    self.pass_num = 0
                elif (self.fail_num >= 1) and (self.fail_num < 6) :
                    _pass_num_this_test += 1
                    _fail_num_this_test = 0
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"PASS")
                    self.pass_num = 0    
                else:
                    _fail_num_this_test += 1
                    report.REPORT.getRportParameters_execute_pass_number(self,_pass_num_this_test)
                    report.REPORT.getRportParameters_execute_fail_number(self,_fail_num_this_test)
                    report.REPORT.get_test_conclusion(self,self.fail_num)
                    report.REPORT.getRportParameters_single_result(self,"FAIL")
                    self.pass_num = 0
                (mea_end_time,mea_end_time_str) = report.REPORT.getRportParameters_single_end_time_process(self)
                _mea_statistical_time_list.append((mea_end_time-mea_start_time))
        _all_statistical_time = int(sum(_cal_statistical_time_list)) + int(sum(_mea_statistical_time_list))
        report.REPORT.getRportParameters_execute_time(self,_all_statistical_time)
        
        print('测试执行流程结束。 \n', end='') 
        print('（建议）根据实际需求，手动进行测试日志保存\n', end='') 
        _pass_num_this_test = 0
        _fail_num_this_test = 0



    def transfer_connect_device_info(self):

        try:
            (pcj,info) = _RDI_CMD.get_connect_info(self)
            return (pcj,info)
        except Exception as e:
            print(e)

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
        testFilePath = 'project/TEST/_A_T_VOA_L14O04A/cfg/'
        testFileName = 'parameterConfig.xlsx'
        testOpFileName = 'testSelectionOption.xlsx'

        argBridgeName = None
        argServerMode = None
        _from__110_F001_20 = EVB_I2CM_PRO_CMD()
        
        _from__110_F001_20.cmdloop(argBridgeName,argServerMode,isloop=False)
        (get_i2cm,get_info) = self.transfer_connect_device_info()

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
        # print("get_info_vInterface: %s\n" % get_info_vInterface,end='')
        # print("get_info : %s\n" % get_info,end='')


        (get_rdi,get_m_i2c) = rdi_i2cm_cmd.preloop(
            vInterface=get_info_vInterface,
            vDutAddr=get_info['vDutAddr'],
            bCMIS=get_info['_bCMIS'],
            )
        
        self._instrument = instrument.Instrument()

        self._eeprom = EEPROM(get_m_i2c, 0xA0, 'AT24C512')

        testP_cfg = pCFG() # 创建一个参数配置类的实例
        testO_cfg = oSelect()  # 创建一个测试项类的实例
        self.mbert = None

        
        getParam  = testP_cfg.getParameterConfig_excel(testFilePath,testFileName)
        (getTestId,getTestName,getCaseSwith,getTestIdDict) = testO_cfg.getTestOptionConfig_excel(testFilePath,testOpFileName)
        
        getReportSwith = testO_cfg.getReportSwitch(testFilePath,testOpFileName)

        isRV = getParam['isReleaseVersion']  #根据设备是否处于研发阶段，关联对应的memmap
        memPath = getParam['localMemapFilePath']
        mamName = getParam['localMemapFileName']
        saveFileName = getParam['ReportFileName']

        self.voa = VOA2(self._instrument, sType='VOA', sName='VOA-L14O04A')  

        print('Init OSW ....... ')
        self.osw_6102c = OSW2(self._instrument, sType='ZOSW',sName='ZOSW-6102C')  
        _osw_device_name = self.osw_6102c.GetDeviceName()
        print(f'OSW DeviceName: {_osw_device_name}') 

        VOA_vendorPN = self.voa.getVendorPN()
        VOA_vendorSN = self.voa.GetVendorSN()
        print("设备信息：\n" , end='')
        print("设备PN: %s \n" % VOA_vendorPN , end='')
        print("设备SN: %s \n" % VOA_vendorSN , end='')    

        # 执行测试前，读取用例数等信息
        if getReportSwith == 1:
            # 获取测试用例总数
            self.test_case_all_num = report.REPORT.getRportParameters_all_test_case_number(self,testFilePath,testOpFileName)
            # 获取将要执行的测试用例数
            self.test_case_run_num = report.REPORT.getRportParameters_test_case_will_run(self,testFilePath,testOpFileName)
            self.test_case_skip_num = self.test_case_all_num  - self.test_case_run_num

        else:
            print('未开启测试报告保存，需要注意手动留存数据！！！！！！')

        report.REPORT.init_global_parameters(self)

        self.device_uid = UPLOAD_LOG().return_get_uid()
        print("Device UID: %s \n" % self.device_uid)
        self.do_calibrate(args="")  # 将args设置为空字符串


