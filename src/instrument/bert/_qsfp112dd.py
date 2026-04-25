"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2023       TAC-GENRAY INC.       All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Instrument-BERT library. (QSFP112DD-BERT, SpicaPlus Solution)
 * HISTORY:
 *   2024.12.24        Karl.Ren          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import i2cm
import math

class _BERT(object):
    'QSFP112DD-BERT: Basic'

    def __init__(self, vInstrument, vAddr=0xFFFFFFFF, sName='QSFP112DD-BERT', vLogLevel=logger.WARN):
        'QSFP112DD-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = 'QSFP112DD-BERT'
        self._if    = i2cm.I2CM(vInstrument, sName=sName)
        self._addr  = vAddr
        self._log   = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            '25.78G'  : 0,
            '53.125G' : 1,
        }

        self._signalTypeTable = {
            'NRZ'    : 0,
            'PAM4'   : 1,
        }

        self._prbsModeTable = {
            'MSB'    : 0,
            'CMB'    : 1,
        }

        self._patternTable = {
            'PRBS31' : 0x0,
            'PRBS7'  : 0x1,
            'PRBS11' : 0x4,
            'PRBS15' : 0x6,
            'PRBS23' : 0x7,
        }

        if self.Read(0x7D) != 0x20:
            # BERT is not ready, force aborting
            raise Exception('BERT is Not-Ready!')

    def Read(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def Write(self, vOffset, aBuf=[]):
        self._if.Write(self._addr, vOffset, aBuf)

    def ReadBit(self, vOffset, vBit, vBitLen=1):
        return self._if.ReadBit(self._addr, vOffset, vBit, vBitLen)

    def WriteBit(self, vOffset, vBit, vVal, vBitLen=1):
        self._if.WriteBit(self._addr, vOffset, vBit, vVal, vBitLen)

    def SwitchPage(self, vPage):
        self.Write(0x7F, vPage)
        time.sleep(0.01)

    def applyRule(self):
        # force apply rules
        vRegNo = 0x80

        self.SwitchPage(0x00)
        self.WriteBit(vRegNo, 7, 1)

        # wait for rules are really applied (self-clear)
        while self.ReadBit(vRegNo, 7) != 0:
            pass

    def GlobalConfig(self, sDateRate='53.125G', sSignalType='PAM4'):
        'BERT Global Configuration'

        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        if not sSignalType in self._signalTypeTable:
            raise Exception('Invalid Parameter: "sSignalType"!')

        vRegNo = 0x80
        self.SwitchPage(0x00)
        vRegVal = self.Read(vRegNo)
        vRegVal = WriteBit(vRegVal, 2, self._dateRateTable[sDateRate])
        vRegVal = WriteBit(vRegVal, 3, self._signalTypeTable[sSignalType])
        self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def getCtrlPage(self, vLane=0):
        'PPG ctrl or ED stat page'

        vPage = 0x10 + vLane/4
        return int(vPage)

    def getBerPage(self, vLane=0):
        'BER count stat page'

        vPage = 0x18 + vLane/4
        return int(vPage)

class _PPG(_BERT):   # 发送
    'QSFP112DD-BERT: PPG'

    def __init__(self, vInstrument, sName='BERT-PPG'):
        'QSFP112DD-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._laneNum = 8

        # disable all PPG
        self.Disable()

    def getLaneRange(self, vLane=-1):
        if vLane == -1:
            vLaneStart = 0
            vLaneEnd   = self._laneNum
        else:
            if (vLane < 0) or (vLane >= self._laneNum):
                raise Exception('Invalid Parameter: "vLane[%d]"!' % vLane)
            vLaneStart = vLane
            vLaneEnd   = vLane + 1
        return (vLaneStart, vLaneEnd)

    def Config(self, vLane = -1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-PPG configuration (vLane=-1 means all Lane)'

        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vLane in range(vLaneStart, vLaneEnd, 1):
            # switch page
            self.SwitchPage(self.getCtrlPage(vLane))

            # apply config
            vRegNo  = 0x80 + (vLane%4)*0x20
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])

    def Enable(self, vLane = -1, bEnable=True):
        'BERT-PPG enable/disable (vLane=-1 means all Lane)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            # switch page
            vPage = self.getCtrlPage(vLane)
            self.SwitchPage(vPage)

            vRegNo  = 0x80 + (vLane%4)*0x20
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])

    def Disable(self, vLane = -1):
        'BERT-PPG disable (vLane=-1 means all Lane)'

        self.Enable(vLane, False)

    def Restart(self, vLane = -1):
        'BERT-PPG restart'

        self.Disable(vLane)
        time.sleep(0.2)
        self.Enable(vLane)


class _ED(_BERT):
    'QSFP112DD-BERT: ED'

    def __init__(self, vInstrument, sName='BERT-ED'):
        'QSFP112DD-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._laneNum = 8

        # record Previous ED Status
        self._edStat_Prev = None

        # disable all ED
        self.Disable()

    def getLaneRange(self, vLane=-1):
        if vLane == -1:
            vLaneStart = 0
            vLaneEnd   = self._laneNum
        else:
            if (vLane < 0) or (vLane >= self._laneNum):
                raise Exception('Invalid Parameter: "vLane"!')
            vLaneStart = vLane
            vLaneEnd   = vLane + 1
        return (vLaneStart, vLaneEnd)

    def Config(self, vLane = -1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-ED configuration (vLane=-1 means all Lane)'

        # print('vLane = %d, sPrbsMode = %s, sPattern = %s \n' % (vLane,sPrbsMode,sPattern))
        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')
        
        slave1_addr = 0xA0

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            # switch page
            vPage = self.getCtrlPage(vLane)
            self.SwitchPage(vPage)
            vRegNo  = 0x9E
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, self._patternTable[sPattern], vBitLen=4)
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])
                

            vRegNo  = 0x9D 
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
            self.Write(vRegNo, [vRegVal])

            # 获取参考误码率
            self.SwitchPage(0x13)
            self._if.Write(slave1_addr,0x98,0xFF)
            # print('0x98 = 0x%x' % self._if.Read(slave1_addr,0x98))
            self._if.Write(slave1_addr,0xA8,0xFF)
            # print('0xA8 = 0x%x' % self._if.Read(slave1_addr,0xA8))

            self.SwitchPage(0x14)
            self._if.Write(slave1_addr,0x80,1)
            # print('0x80 = 0x%x' % self._if.Read(slave1_addr,0x80))

    def Enable(self, vLane = -1, bEnable=True):
        'BERT-ED enable/disable (vLane=-1 means all Lane)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vLane in range(vLaneStart, vLaneEnd, 1):
            # switch page
            vPage = self.getCtrlPage(vLane)
            self.SwitchPage(vPage)

            vRegNo  = 0x9D + (vLane%4)*0x20
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])
            self._edStat_Prev = None

    def Disable(self, vLane = -1):
        'BERT-ED disable (vLane=-1 means all Lane)'

        self.Enable(vLane, False)

    def Restart(self, vLane = -1):
        'BERT-ED restart'

        # (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        # for vLane in range(vLaneStart, vLaneEnd, 1):
        self.Disable(vLane)
        time.sleep(0.2)
        self.Enable(vLane)
            

    def ClearCount(self, vLane = -1):
        'BERT-ED clear record (vLane=-1 means all Lane)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            # switch page
            vPage = self.getCtrlPage(vLane)
            self.SwitchPage(vPage)

            vRegNo = 0x9D+(vLane%4)*0x20
            self.WriteBit(vRegNo, 6, 0x2, vBitLen=2)
            while self.ReadBit(vRegNo,6,vBitLen=2) != 0:
                time.sleep(0.01)

    def GetState(self, vLane = -1):
        'BERT-ED get state (vLane=-1 means all Lane)'

        slave1_addr = 0xA0
        vEdStat = {}
        vEdStat['RXLOS']       = [False for i in range(self._laneNum)]
        vEdStat['RXLOL']       = [False for i in range(self._laneNum)]
        vEdStat['TotalBit']    = [0.0   for i in range(self._laneNum)]
        vEdStat['ErrorBit']    = [0.0   for i in range(self._laneNum)]
        vEdStat['ErrorBitLSB'] = [0.0   for i in range(self._laneNum)]
        vEdStat['BER_RT']      = [0.0   for i in range(self._laneNum)]
        vEdStat['BER_AVG']     = [0.0   for i in range(self._laneNum)]
        vEdStat['PRBS_Mode']   = [False for i in range(self._laneNum)]  # create by lsw   模式检测
        vEdStat['BER_Lock']    = [False for i in range(self._laneNum)]  # create by lsw   信号检测
        vEdStat['BER_Pattern'] = [False for i in range(self._laneNum)]  # create by lsw   码型检测
        vEdStat['ErrorCount_AVG'] = [0.0 for i in range(self._laneNum)] # create by lsw   参考误码
 
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            # force sync. raw count
            vPage = self.getCtrlPage(vLane)
            self.SwitchPage(vPage)

            vRegNo = 0x9D+(vLane%4)*0x20
            self.WriteBit(vRegNo, 6, 0x1, vBitLen=2)
            while self.ReadBit(vRegNo,6,vBitLen=2) != 0:
                time.sleep(0.01)

            vRegNo  = 0x9F+(vLane%4)*0x20
            vRegVal = self.Read(vRegNo)
            vEdStat['RXLOL'][vLane] = not ReadBit(vRegVal, 6)
            vEdStat['RXLOS'][vLane] = not ReadBit(vRegVal, 7)

            self.SwitchPage(self.getBerPage(vLane))
            # TotalBit
            vTotalBit = ListToUint(self.Read(0x80+(vLane%4)*0x20,8), vWidth=8)
            vEdStat['TotalBit'][vLane] = vTotalBit

            # ErrorBit
            vErrorBit = ListToUint(self.Read(0x88+(vLane%4)*0x20,8), vWidth=8)
            vEdStat['ErrorBit'][vLane] = vErrorBit

            # ErrorBitLSB
            vErrorBitLSB = ListToUint(self.Read(0x90+(vLane%4)*0x20,8), vWidth=8)
            vEdStat['ErrorBitLSB'][vLane] = vErrorBitLSB

            # 获取模式   LSW CREATE
            self.SwitchPage(self.getCtrlPage(vLane))
            readED0StatAddr = 0x9F+(vLane%4)*0x20
            readED0Stat = self.Read(readED0StatAddr)
            vPrbsMode = ReadBit(readED0Stat,1)
            vEdStatSd = ReadBit(readED0Stat,7)

            for count in self._prbsModeTable:
                if vPrbsMode in self._prbsModeTable.values():
                    vEdStat['PRBS_Mode'][vLane] = count
                
            # 获取信号 LSW CREATE
            vEdStat['BER_Lock'][vLane] = vEdStatSd

            # 获取码型 LSW CREATE BER_Pattern
            self.SwitchPage(self.getCtrlPage(vLane))
            vRegNo_Pattern = 0x9E+(vLane%4)*0x20
            vRegVal_Pattern = self.Read(vRegNo_Pattern)
            vEdStatPattern = ReadBit(vRegVal_Pattern,4)
            vEdStat['BER_Pattern'][vLane] = vEdStatPattern

            # 获取参考误码率
            self.SwitchPage(0x14)
            addrOffset = 0xD0 + (vLane%8)*0x02
            vA0ErrorCount = ListToUint(self._if.Read(0xA0,addrOffset,2), vWidth=2)
            vEdStat['ErrorCount_AVG'][vLane] = vA0ErrorCount

            # BER (Averaged)
            if vTotalBit == 0:
                vBER_AVG = 0.0
            else:
                vBER_AVG = float(vErrorBit) / float(vTotalBit)
                if vBER_AVG > 1.0:
                    vBER_AVG = 1.0
            vEdStat['BER_AVG'][vLane] = vBER_AVG

            # BER (Run-Time)
            if self._edStat_Prev is None:
                vBER_RT = vBER_AVG
            else:
                vTotalBitDelta = vTotalBit - self._edStat_Prev['TotalBit'][vLane]
                vErrorBitDelta = vErrorBit - self._edStat_Prev['ErrorBit'][vLane]
                if vTotalBitDelta == 0:
                    vBER_RT = 0.0
                else:
                    vBER_RT = float(vErrorBitDelta) / float(vTotalBitDelta)
                    if vBER_RT > 1.0:
                        vBER_RT = 1.0
            vEdStat['BER_RT'][vLane] = vBER_RT

            self._log.Info('Lane[%d]: TotalBit=%.16X, ErrorBit=%.16X, BER_RT=%.8E, BER_AVG=%.8E' %
                            (vLane,vTotalBit,vErrorBit,vBER_RT,vBER_AVG))
        # record Previous ED Status
        self._edStat_Prev = vEdStat
        return vEdStat
    
    def GetErrorCount(self,vLane = -1):  # 获取参考误码
        vGetErrorCount = {}
        vGetErrorCount['ErrorCount_AVG'] = [0.0 for i in range(self._laneNum)]
        
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        self.SwitchPage(0x14)
        
        for vLane in range(vLaneStart, vLaneEnd, 1):
            addrOffset = 0xD0 + (vLane%4)*0x20
            vA0ErrorCount = ListToUint(self._if.Read(0xA0,addrOffset,2), vWidth=8)
            vA0ReferenceError_DEC = hex(vA0ErrorCount)   #将获取的数据进行转换 转换为十进制
            
            # =(BITAND(HEX2DEC(A3),255)+(BITAND(BITRSHIFT(HEX2DEC(A3),8),7))*256)*10^(BITRSHIFT(BITRSHIFT(HEX2DEC(A3),8),3)-24)
            vA0ReferenceErrorBit1 = vA0ReferenceError_DEC & 255
            # 将vA0ReferenceError_DEC右移8位
            vA0ReferenceError_DEC_R8 = vA0ReferenceError_DEC >> 8
            vA0ReferenceErrorBit2_And7 = vA0ReferenceError_DEC_R8 & 7
            vA0ReferenceErrorBit2 = vA0ReferenceErrorBit2_And7 * 256
            vA0ReferenceErrorBit3_DEC_R3 = vA0ReferenceError_DEC_R8 >> 3
            vA0ReferenceErrorBit3_Negative_24 = vA0ReferenceErrorBit3_DEC_R3 - 24
            vA0ReferenceErrorBit3 = math.pow(10,vA0ReferenceErrorBit3_Negative_24)

            vA0ReferenceErrorBit_Add = vA0ReferenceErrorBit1 + vA0ReferenceErrorBit2
            vA0ReferenceErrorBit = vA0ReferenceErrorBit_Add * vA0ReferenceErrorBit3

            vGetErrorCount['ErrorCount_AVG'][vLane] = vA0ReferenceErrorBit
            # 对读取到的数据进行转换
            
        return vGetErrorCount

class PPG(_PPG):
    'QSFP112DD-BERT: PPG'

    def __init__(self, vInstrument, sName='BERT-PPG'):
        'PPG Init Driver'

        _PPG.__init__(self, vInstrument, sName=sName)


class ED(_ED):
    'QSFP112DD-BERT: ED'

    def __init__(self, vInstrument, sName='BERT-ED'):
        'ED Init Driver'

        _ED.__init__(self, vInstrument, sName=sName)