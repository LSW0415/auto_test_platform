"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2017      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Instrument-OPM library. (Self-Made OPM)
 * HISTORY:
 *   2018.09.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import math
import statistics
from bitstring import *
from common.converter import *
from instrument._interface.ins_nin1 import Instrument as _Instrument


class OPM2(_Instrument):
    'Instrument-OPM Driver'

    def __init__(self, vInstrument, sType='OPM', sName='OPM', vPowerOffset=0.0):
        'OPM Init Driver'

        self._powerOffset = vPowerOffset
        
        _Instrument.__init__(self, vInstrument, sType, sName)

        # Instrument Key
        self.InstrumentKey = 'OPM'

        self.aWavelengthTable = {
            # Hardware Version: RevA
            'OPM-7100A': [1296,1300,1305,1309],
            'OPM-8100A': [1270,1290,1310,1330],
            'OPM-G109A': [1342,1490,1577],
            'OPM-G109B': [1342,1490,1577],

            # Hardware Version: RevB
            'OPM-6100B': [1270,1290,1296,1300,1305,1309,1310,1330,1511,1550,1577,1625],
            'OPM-7100B': [1296,1300,1305,1309],
            'OPM-8100B': [1270,1290,1310,1330],

            # Hardware Version: RevC
            'OPM-7100C': [1296,1300,1305,1309],
            # 'OPM-7100C': [1366,1342,1490,1577],
            'OPM-8100C': [1270,1290,1310,1330],
            'OPM-E100C': [1270,1290,1310,1330,1350,1370],
            'OPM-H100C': [1351,1371,1391,1411],
            'OPM-J100C': [1511,1531,1551,1571],
            'OPM-I100C': [1431,1451,1471,1491],
            'OPM-K100C': [1271,1291,1311,1331,1351,1371,1391,1411,1431,1451,1471,1491,1511,1531,1551,1571],

            # test OPM Hardware Version :
            # 'OPM-G100C': [1270,1290,1310,1330],
            'OPM-G100C' : [1304,1306,1309,1311],
            'OPM-G1002C': [1270,1290,1310,1330],
            'PWR-BOARD': [1296,1300,1305,1309],
        }

        if self._type not in self.aWavelengthTable:
            raise Exception('Unsupported %s Type: %s' %
                            (self.InstrumentKey, self._type))

        self._wavelengthTable = self.aWavelengthTable[self._type]
        if self._ifRev in [0,1]:
            # self._maxLane = 4
            self._maxLane = 16
        elif self._ifRev == 2:
            self._maxLane = 8
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

    def GetMaxLane(self):
        'OPM Get Maximum vLane'

        return self._maxLane

    def getPower(self, vLane=0):
        'OPM Get Power (dBm)'

        if vLane >= self._maxLane:
            raise Exception('Unsupported Lane[%d] Detected!' % vLane)

        vPower = ListToUint(self.Read(0x40+vLane*2, 2))
        vPower = BitArray('0x%.4X'%vPower).int      # force to int16_t

        return vPower/100.0

    def SetWavelength(self, vWavelength, vLane=0):
        'OPM Set Wavelength (nm)'

        vWavelength = int(round(vWavelength))

        if vLane >= self._maxLane:
            raise Exception('Unsupported Lane[%d] Detected!' % vLane)
        if vWavelength not in self._wavelengthTable:
            raise Exception('Unsupported Wavelength[%d] Detected!' % vWavelength)

        if self._ifRev in [0,1]:
            self.Write(0x58+vLane*2, [(vWavelength>>8)&0xFF, (vWavelength>>0)&0xFF])
        elif self._ifRev == 2:
            self.Write(0x50+vLane*2, [(vWavelength>>8)&0xFF, (vWavelength>>0)&0xFF])
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        time.sleep(0.1)

    def GetWavelength(self, vLane=0):
        'OPM Get Wavelength (nm)'

        if vLane >= self._maxLane:
            raise Exception('Unsupported Lane[%d] Detected!' % vLane)

        if self._ifRev in [0,1]:
            vWavelength = ListToUint(self.Read(0x58+vLane*2, 2))
        elif self._ifRev == 2:
            vWavelength = ListToUint(self.Read(0x50+vLane*2, 2))
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        return vWavelength

    def GetPower(self, vLane=0, vWavelength=-1, vTolerance=0.02): # 功率稳定的贡茶范围（默认0.02）。
        'OPM Get Power (dBm)'
        
        # 通道合法性检查 避免访问无效通道
        if vLane >= self._maxLane:
            raise Exception('Unsupported Lane[%d] Detected!' % vLane)

        if (vLane == -1) and (vWavelength != -1):
            # 变更逻辑为通过波长查找对应的通道
            for vLane in range(self._maxLane):
                if abs(self.GetWavelength(vLane)-vWavelength) <= 2:
                    # 若某个通道的波长与目标vWavelength的差值绝对值≤2，则认为找到匹配通道，跳出循环。
                    break
            else:
                raise Exception('Unsupported OPM Detected!')

        aOpmBuf = [100.0 for i in range(5)]  # 初始化5个元素的缓冲区[100.0, 100.0, 100.0, 100.0, 100.0]
        # 最多采样50次 50*0.1=5s
        for i in range(5000//100):  # 5000//100
            time.sleep(0.1)  # 间隔0.1秒（100ms），避免高频采样
            vOPM = self.getPower(vLane) # 获取当前通道的实时功率
            # 更新缓冲区：将旧数据前移，最新数据放入到最后一位
            for j in range(len(aOpmBuf)-1):
                aOpmBuf[j] = aOpmBuf[j+1]
            aOpmBuf[len(aOpmBuf)-1] = vOPM
            # 检查缓冲区中的功率值最大波动是否小于等于公差
            if abs(max(aOpmBuf)-min(aOpmBuf)) <= vTolerance:
                # OPM stable
                vPower = statistics.mean(aOpmBuf)  # 稳定时取均值
                break
        else:
            # time.sleep(0.5)
            # 若5秒内功率始终未稳定（波动超过公差），则再强制采集5次数据（每次间隔0.1秒），直接取这5次的平均值作为vPower
            for i in range(5):
                time.sleep(0.1)
                aOpmBuf[i] = self.getPower(vLane)
            vPower = statistics.mean(aOpmBuf)

        # make sure will not return Inf/NaN 避免返回无穷大或NaN（无效值）
        if math.isinf(vPower) or math.isnan(vPower):
            return -99.99

        return vPower + self._powerOffset
