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
 *    Instrument-BERT library. (2CH-QDD56-BERT, PG4 Solution)
 * HISTORY:
 *   2023.05.19        Karl.Ren          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import i2cm

class _BERT(object):
    '400G-BERT: Basic'

    def __init__(self, vInstrument, vAddr=0xFFFFFFFF, sName='400G-BERT', vLogLevel=logger.WARN):
        '400G-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = '400G-BERT'
        self._if    = i2cm.I2CM(vInstrument, sName=sName)
        self._addr  = vAddr
        self._log  = logger.Logger(sName, vLogLevel)

        self._workMode = {
            "Disable"  : 0,   # 失能
            "BERT"     : 1,   # 误码测试模式
            "Loopback" : 2,   # 回环模式
        }

        self._dateRateTable = {
            '25.78G' : 0,
            '26.56G' : 1,
            '26.63G' : 2,
            '27.95G' : 3,
            '28.08G' : 4,
            '53.125G' : 5,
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

        if self.Read(0x7D) != 0x20:  #0x20是初始代码中的  0x02是为了适配Combo-PON OLT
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

    def applyRule(self, vDut):
        # force apply rules
        vRegNo = 0x80 + 0x10*vDut

        self.SwitchPage(0x00)
        self.WriteBit(vRegNo, 7, 1)

        # wait for rules are really applied (self-clear)
        while self.ReadBit(vRegNo, 7) != 0:
            pass

    def GlobalConfig(self, sDateRate='26.56G', sSignalType='PAM4', vDut=0):   # PAM4 四电平脉冲幅度调制
        'BERT Global Configuration'

        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        if not sSignalType in self._signalTypeTable:
            raise Exception('Invalid Parameter: "sSignalType"!')

        vRegNo = 0x80 + 0x10*vDut

        self.SwitchPage(0x00)
        vRegVal = self.Read(vRegNo)
        vRegVal = WriteBit(vRegVal, 3, self._dateRateTable[sDateRate], vBitLen=3)
        vRegVal = WriteBit(vRegVal, 6, self._signalTypeTable[sSignalType])
        self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule(vDut)



    def getCtrlPage(self, vDut = 0, vLane=0):
        'PPG Ctrl Or ED Stat Page'

        vPage = (0x10 + vDut*2) + vLane/4
        return int(vPage)

    def getBerPage(self, vDut = 0, vLane=0):
        'Ber Count Stat Page'

        vPage = (0x18 + vDut*2) + vLane/4
        return int(vPage)

class _PPG(_BERT):
    '400G-BERT: PPG'

    def __init__(self, vInstrument, vMaxDut=2, sName='BERT-PPG'):
        '400G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._laneNum = 8
        self._maxDut  = vMaxDut

        # disable all PPG
        self.Disable()

    def getDutRange(self, vDut):
        if vDut == -1:
            vDutStart = 0
            vDutEnd   = self._maxDut
        else:
            if (vDut < 0) or (vDut >= self._maxDut):
                raise Exception('Invalid Parameter: "vDut"!')
            vDutStart = vDut
            vDutEnd   = vDut + 1
        return (vDutStart, vDutEnd)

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

    def Config(self, vDut=-1, vLane = -1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-PPG Configuration (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # switch page
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                # apply config
                vRegNo  = 0x80 + (vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vRegVal = WriteBit(vRegVal, 1, bInvert)
                vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
                vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
                self.Write(vRegNo, [vRegVal])
            # apply rule
            self.applyRule(vDut)

    def Enable(self, vDut=-1, vLane = -1, bEnable=True):
        'BERT-PPG Enable/Disable (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # switch page
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                vRegNo  = 0x80 + (vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vRegVal = WriteBit(vRegVal, 0, bEnable)
                self.Write(vRegNo, [vRegVal])

    def Disable(self, vDut=-1, vLane = -1):
        'BERT-PPG Disable (vDut=-1 means all Dut, vLane=-1 means all Lane)'
        
        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                self.Enable(vDut, vLane, False)

    def Restart(self, vDut=-1):
        'BERT-PPG Restart (vDut=-1 means all Dut)'

        self.Disable(vDut)
        time.sleep(0.2)
        self.Enable(vDut)


class _ED(_BERT):
    '400G-BERT: ED'

    def __init__(self, vInstrument, vMaxDut=2, sName='BERT-ED'):
        '400G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._laneNum = 8
        self._maxDut  = vMaxDut

        # record Previous ED Status
        self._edStat_Prev = None

        # disable all ED
        self.Disable()

    def getDutRange(self, vDut):
        if vDut == -1:
            vDutStart = 0
            vDutEnd   = self._maxDut
        else:
            if (vDut < 0) or (vDut >= self._maxDut):
                raise Exception('Invalid Parameter: "vDut"!')
            vDutStart = vDut
            vDutEnd   = vDut + 1
        return (vDutStart, vDutEnd)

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

    def Config(self, vDut=-1, vLane = -1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-ED Configuration (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # switch page
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                vRegNo  = 0x80 + (vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
                self.Write(vRegNo, [vRegVal])

                vRegNo  = 0x9D + (vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vRegVal = WriteBit(vRegVal, 1, bInvert)
                vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
                self.Write(vRegNo, [vRegVal])
            # apply rule
            self.applyRule(vDut)

    def Enable(self, vDut=-1, vLane = -1, bEnable=True):
        'BERT-ED Enable/Disable (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # switch page
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                vRegNo  = 0x9D + (vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vRegVal = WriteBit(vRegVal, 0, bEnable)
                self.Write(vRegNo, [vRegVal])
                self._edStat_Prev = None

    def Disable(self, vDut=-1, vLane = -1):
        'BERT-ED Disable (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)

        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                self.Enable(vDut, vLane, False)

    def Restart(self, vDut=-1):
        'BERT-ED Restart (vDut=-1, means all Dut)'

        (vDutStart, vDutEnd) = self.getDutRange(vDut)

        for vDut in range(vDutStart, vDutEnd, 1):
            self.Disable(vDut)
            time.sleep(0.2)
            self.Enable(vDut)

    def ClearCount(self, vDut=-1, vLane = -1):
        'BERT-ED Clear Record (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # switch page
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                vRegNo = 0x9D+(vLane%4)*0x20
                self.WriteBit(vRegNo, 6, 0x2, vBitLen=2)
                while self.ReadBit(vRegNo,6,vBitLen=2) != 0:
                    time.sleep(0.01)

    def GetState(self, vDut=-1, vLane = -1):
        'BERT-ED Get State (vDut=-1 means all Dut, vLane=-1 means all Lane)'

        # defined as vEdStat[_maxDut][_laneNum]
        vEdStat = {}
        vEdStat['RXLOS']       = [[False for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['RXLOL']       = [[False for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['TotalBit']    = [[0.0   for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['ErrorBit']    = [[0.0   for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['ErrorBitLSB'] = [[0.0   for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['BER_RT']      = [[0.0   for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['BER_AVG']     = [[0.0   for i in range(self._laneNum)] for j in range(self._maxDut)]
        vEdStat['PRBS_Mode']   = [[False for i in range(self._laneNum)] for j in range(self._maxDut)]  # create by lsw   模式检测
        vEdStat['BER_Lock']    = [[False for i in range(self._laneNum)] for j in range(self._maxDut)]  # create by lsw   信号检测
        vEdStat['BER_Pattern'] = [[False for i in range(self._laneNum)] for j in range(self._maxDut)]  # create by lsw   码型检测

        (vDutStart,  vDutEnd)  = self.getDutRange(vDut)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)


        for vDut in range(vDutStart,  vDutEnd,  1):
            for vLane in range(vLaneStart, vLaneEnd, 1):
                # force sync. raw count
                vPage = self.getCtrlPage(vDut, vLane)
                self.SwitchPage(vPage)

                vRegNo = 0x9D+(vLane%4)*0x20
                self.WriteBit(vRegNo, 6, 0x1, vBitLen=2)
                while self.ReadBit(vRegNo,6,vBitLen=2) != 0:
                    time.sleep(0.01)

                vRegNo  = 0x9F+(vLane%4)*0x20
                vRegVal = self.Read(vRegNo)
                vLock   = ReadBit(vRegVal, 6)
                vLoss   = ReadBit(vRegVal, 7)

                vEdStat['RXLOS'][vDut][vLane] = vLoss
                vEdStat['RXLOL'][vDut][vLane] = vLock

                vPage = self.getBerPage(vDut, vLane)
                self.SwitchPage(vPage)
                # TotalBit
                vTotalBit = ListToUint(self.Read(0x80+(vLane%4)*0x20,8), vWidth=8)
                vEdStat['TotalBit'][vDut][vLane] = vTotalBit

                # ErrorBit
                vErrorBit = ListToUint(self.Read(0x88+(vLane%4)*0x20,8), vWidth=8)
                vEdStat['ErrorBit'][vDut][vLane] = vErrorBit

                # ErrorBitLSB
                vErrorBitLSB = ListToUint(self.Read(0x90+(vLane%4)*0x20,8), vWidth=8)
                vEdStat['ErrorBitLSB'][vDut][vLane] = vErrorBitLSB

                # 获取模式   LSW CREATE
                self.SwitchPage(self.getCtrlPage(vLane))
                vRegNo_PrbsMode = 0x9F+(vLane%4)*0x20
                vRegVal_PrbsMode = self.Read(vRegNo_PrbsMode)
                vPrbsMode = ReadBit(vRegVal_PrbsMode,1)
                vEdStatSd = ReadBit(vRegVal_PrbsMode,7)
                for count in self._prbsModeTable:
                    if vPrbsMode in self._prbsModeTable.values():
                        vEdStat['PRBS_Mode'][vDut][vLane] = count
                
                # 获取信号 LSW CREATE
                vEdStat['BER_Lock'][vDut][vLane] = vEdStatSd

                # 获取码型 LSW CREATE BER_Pattern
                self.SwitchPage(self.getCtrlPage(vLane))
                vRegNo_Pattern = 0x9E+(vLane%4)*0x20
                vRegVal_Pattern = self.Read(vRegNo_Pattern)
                vEdStatPattern = ReadBit(vRegVal_Pattern,4)
                for count in self._patternTable:
                    if vEdStatPattern in self._patternTable.values():
                        vEdStat['BER_Pattern'][vDut][vLane] = count

                # BER (Averaged)
                if vTotalBit == 0:
                    vBER_AVG = 0.0
                else:
                    vBER_AVG = float(vErrorBit) / float(vTotalBit)
                    if vBER_AVG > 1.0:
                        vBER_AVG = 1.0
                vEdStat['BER_AVG'][vDut][vLane] = vBER_AVG

                # BER (Run-Time)
                if self._edStat_Prev is None:
                    vBER_RT = vBER_AVG
                else:
                    vTotalBitDelta = vTotalBit - self._edStat_Prev['TotalBit'][vDut][vLane]
                    vErrorBitDelta = vErrorBit - self._edStat_Prev['ErrorBit'][vDut][vLane]
                    if vTotalBitDelta == 0:
                        vBER_RT = 0.0
                    else:
                        vBER_RT = float(vErrorBitDelta) / float(vTotalBitDelta)
                        if vBER_RT > 1.0:
                            vBER_RT = 1.0
                vEdStat['BER_RT'][vDut][vLane] = vBER_RT

                self._log.Info('Dut[%d].[%d]: TotalBit=%.16X, ErrorBit=%.16X, BER_RT=%.8E, BER_AVG=%.8E' %
                                (vDut,vLane,vTotalBit,vErrorBit,vBER_RT,vBER_AVG))
                # record Previous ED Status
                self._edStat_Prev = vEdStat
        return vEdStat
    def GetErrorCount(self,vLane = -1):  # 获取参考误码
        vGetErrorCount = {}
        vGetErrorCount['ErrorCount_AVG'] = [False   for i in range(self._laneNum)]
        
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        
        for vLane in range(vLaneStart, vLaneEnd, 1):
            addrOffset = 0xD0 + (vLane*0x02)
            vA0ErrorCount = ListToUint(self.Read(addrOffset+(vLane%8)*0x20,2), vWidth=1)
            vGetErrorCount['ErrorCount_AVG'][vLane] = vA0ErrorCount

        return vGetErrorCount

class PPG(_PPG):
    '400G-BERT: PPG'

    def __init__(self, vInstrument, sName='BERT-PPG'):
        'PPG Init Driver'

        _PPG.__init__(self, vInstrument, sName=sName)


class ED(_ED):
    '400G-BERT: ED'

    def __init__(self, vInstrument, sName='BERT-ED'):
        'ED Init Driver'

        _ED.__init__(self, vInstrument, sName=sName)
