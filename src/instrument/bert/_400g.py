"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2020       TAC-GENRAY INC.       All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Instrument-BERT library. (CFP2/QDD-BERT)
 * HISTORY:
 *   2019.01.10        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import mdiom
from instrument import i2cm


class _BERT(object):
    '400G-BERT: Basic'

    def __init__(self, vInstrument, vAddr=0xFFFFFFFF, sName='400G-BERT', vLogLevel=logger.WARN):
        '400G-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = '400G-BERT'

        self._if   = i2cm.I2CM(vInstrument, sName=sName) #mdiom.MDIOM(vInstrument, sName=sName)
        self._addr = vAddr

        self._log  = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            'KR4': 0,
            'KP4': 1,
        }

        self._signalTypeTable = {
            'PAM4': 0,
            'NRZ' : 1,
        }

        if self.Read(0xA07D) != 0x20:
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

    def applyRule(self):
        # force apply rules
        self.WriteBit(0xA070, 0xF, 1)

        # wait for rules are really applied (self-clear)
        while self.ReadBit(0xA070,0xF) == 1:
            pass

    def SwitchPage(self, vPage):
        self.Write(0x7F, vPage)
        time.sleep(0.01)

    def GlobalConfig(self, sDateRate='KP4', **args):
        'BERT Global Configuration'

        # set date rate
        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        self.WriteBit(0xA070, 4, self._dateRateTable[sDateRate])

        # apply rule
        self.applyRule()

    def getCtrlPage(self, vLane=0):
        'PPG ctrl or ED stat page'

        vPage = 0x10 + vLane/4  # -1/4=0
        return int(vPage)

class _PPG(_BERT):
    '400G-BERT: PPG'

    def __init__(self, vInstrument, vAddr=0x1F1F, vMaxLane=8, vRegBase=0xC000, sName='BERT-PPG'):
        '400G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vAddr, sName)
        self._maxLane  = vMaxLane
        self._regBase  = vRegBase

        self._patternTable = {
            'PRBS7'  : 0,
            'PRBS9.4': 1,
            'PRBS9.5': 2,
            'PRBS11' : 3,
            'PRBS13' : 4,
            'PRBS15' : 5,
            'PRBS16' : 6,
            'PRBS23' : 7,
            'PRBS31' : 8,
            'PRBS58' : 9,
            'JP03B'  : 12,
            'LIN'    : 13,
            'CJT'    : 14,
            'SSPRQ'  : 15,
        }
        self._swingTable = {
            '60%'  : 0,
            '70%'  : 1,
            '80%'  : 2,
            '90%'  : 3,
            '100%' : 4,
            '110%' : 5,
            '120%' : 6,
        }

    def getLaneRange(self, vLane):
        if vLane == -1:
            vLaneStart = 0
            vLaneEnd   = self._maxLane
        else:
            if (vLane < 0) or (vLane >= self._maxLane):
                raise Exception('Invalid Parameter: "vLane"!')
            vLaneStart = vLane
            vLaneEnd   = vLane+1

        return (vLaneStart, vLaneEnd)

    def Config(self, vLane=-1, sSignalType='NRZ', sPattern='PRBS31', bInvert=False):
        'BERT-PPG Configuration (vLane=-1, means all lanes)'

        if not sSignalType in self._signalTypeTable:
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = self._regBase + vLane*8 + 0x0
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, self._signalTypeTable[sSignalType])
            vRegVal = WriteBit(vRegVal, 2, bInvert)
            vRegVal = WriteBit(vRegVal, 3, 1)  # only support combined mode
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-PPG Enable/Disable (vLane=-1, means all lanes)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = self._regBase + vLane*8 + 0x0
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])

    def Disable(self, vLane=-1):
        'BERT-PPG Disable (vLane=-1, means all lanes)'

        self.Enable(vLane, False)

    def Restart(self, vLane=-1):
        'BERT-PPG Restart (vLane=-1, means all lanes)'

        self.Disable(vLane)
        time.sleep(0.2)
        self.Enable(vLane)

    def EyeTune(self, vLane=-1, sSwing='100%',
                vPreTap=-50, vMainTap=1000, vPostTap=-150,
                vInnerEye1=1000, vInnerEye2=2000):
        'BERT-PPG Eye Tuning'

        if not sSwing in self._swingTable:
            raise Exception('Invalid Parameter: "sSwing"!')
        if (vPreTap < -1000) or (vPreTap > 1000):
            raise Exception('Invalid Parameter: "vPreTap"!')
        if (vMainTap < -1000) or (vMainTap > 1000):
            raise Exception('Invalid Parameter: "vMainTap"!')
        if (vPostTap < -1000) or (vPostTap > 1000):
            raise Exception('Invalid Parameter: "vPostTap"!')
        if (vInnerEye1 < 500) or (vInnerEye1 > 1500):
            raise Exception('Invalid Parameter: "vInnerEye1"!')
        if (vInnerEye2 < 1500) or (vInnerEye2 > 2500):
            raise Exception('Invalid Parameter: "vInnerEye2"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo = self._regBase + vLane*8 + 0x1
            self.Write(vRegNo, [vPreTap,
                                vMainTap,
                                vPostTap,
                                vInnerEye1,
                                vInnerEye2,
                                self._swingTable[sSwing]])

        if bApply:
            self.ApplyRule()


class _ED(_BERT):
    '400G-BERT: ED'

    def __init__(self, vInstrument, vAddr=0xFFFFFFFF, vMaxLane=8, vRegBase=0xC100, sName='BERT-ED'):
        '400G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vAddr, sName)
        self._maxLane  = vMaxLane
        self._regBase  = vRegBase

        self._patternTable = {
            'PRBS7'  : 0,
            'PRBS9.4': 1,
            'PRBS9.5': 2,
            'PRBS11' : 3,
            'PRBS13' : 4,
            'PRBS15' : 5,
            'PRBS16' : 6,
            'PRBS23' : 7,
            'PRBS31' : 8,
            'PRBS58' : 9,

            0 : 'PRBS7'  ,
            1 : 'PRBS9.4',
            2 : 'PRBS9.5',
            3 : 'PRBS11' ,
            4 : 'PRBS13' ,
            5 : 'PRBS15' ,
            6 : 'PRBS16' ,
            7 : 'PRBS23' ,
            8 : 'PRBS31' ,
            9 : 'PRBS58' ,
        }

        # record Previous ED Status
        self._edStat_Prev = None

    def getLaneRange(self, vLane):
        if vLane == -1:
            vLaneStart = 0
            vLaneEnd   = self._maxLane
        else:
            if (vLane < 0) or (vLane >= self._maxLane):
                raise Exception('Invalid Parameter: "vLane"!')
            vLaneStart = vLane
            vLaneEnd   = vLane+1

        return (vLaneStart, vLaneEnd)

    def Config(self, vLane=-1, sSignalType='NRZ', sPattern='PRBS31', bInvert=False):
        'BERT-ED Configuration (vLane=-1, means all lanes)'

        if not sSignalType in self._signalTypeTable:
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = self._regBase + vLane*4 + 0x0
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, self._signalTypeTable[sSignalType])
            vRegVal = WriteBit(vRegVal, 2, bInvert)
            vRegVal = WriteBit(vRegVal, 3, 1)  # only support combined mode
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-ED Enable/Disable (vLane=-1, means all lanes)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = self._regBase + vLane*4 + 0x0
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])

        self._edStat_Prev = None

    def Disable(self, vLane=-1):
        'BERT-ED Disable (vLane=-1, means all lanes)'

        self.Enable(vLane, False)

    def Restart(self, vLane=-1):
        'BERT-ED Restart (vLane=-1, means all lanes)'

        self.Disable(vLane)
        time.sleep(0.2)
        self.Enable(vLane)

    def GetState(self, vLane=-1):
        'BERT-ED Get State (vLane=-1, means all lanes)'

        vEdStat = {}
        vEdStat['RXLOS']    = [False for i in range(self._maxLane)]
        vEdStat['RXLOL']    = [False for i in range(self._maxLane)]
        vEdStat['TotalBit'] = [0.0   for i in range(self._maxLane)]
        vEdStat['ErrorBit'] = [0.0   for i in range(self._maxLane)]
        vEdStat['BER_RT']   = [0.0   for i in range(self._maxLane)]
        vEdStat['BER_AVG']  = [0.0   for i in range(self._maxLane)]
        vEdStat['PRBS_Mode']   = [False for i in range(self._laneNum)]  # create by lsw   模式检测
        vEdStat['BER_Lock']    = [False for i in range(self._laneNum)]  # create by lsw   信号检测
        vEdStat['BER_Pattern'] = [False for i in range(self._laneNum)]  # create by lsw   码型检测

        # force sync. raw count
        self.WriteBit(0xA070, 0xE, 0x1)
        while self.ReadBit(0xA070,0xE) != 0:
            time.sleep(0.01)

        aStatus = self.Read(self._regBase+0x40, self._maxLane)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vFwLock = ReadBit(aStatus[vLane], 0xE)
            vSD     = ReadBit(aStatus[vLane], 0xF)

            vEdStat['RXLOS'][vLane] = not vSD
            vEdStat['RXLOL'][vLane] = not vFwLock

            # TotalBit
            vTotalBit = ListToUint(self.Read(self._regBase+0x100+vLane*0x10+0x0,4), vWidth=16)
            vEdStat['TotalBit'][vLane] = vTotalBit

            # ErrorBit
            vErrorBit = ListToUint(self.Read(self._regBase+0x100+vLane*0x10+0x4,4), vWidth=16)
            vEdStat['ErrorBit'][vLane] = vErrorBit

            # 获取模式   LSW CREATE
            self.SwitchPage(self.getCtrlPage(vLane))
            vRegNo_PrbsMode = 0x9F+(vLane%4)*0x20
            vRegVal_PrbsMode = self.Read(vRegNo_PrbsMode)
            vPrbsMode = ReadBit(vRegVal_PrbsMode,1)
            vEdStatSd = ReadBit(vRegVal_PrbsMode,7)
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
            for count in self._patternTable:
                if vEdStatPattern in self._patternTable.values():
                     vEdStat['BER_Pattern'][vLane] = count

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

            self._log.Info('Lane[%d]: TotalBit=%.5E, ErrorBit=%.5E, BER_RT=%.8E, BER_AVG=%.8E' %
                            (vLane,vTotalBit,vErrorBit,vBER_RT,vBER_AVG))

        # record Previous ED Status
        self._edStat_Prev = vEdStat

        return vEdStat


class PPG(_PPG):
    '400G-BERT: PPG'

    def __init__(self, vInstrument, vAddr=0x1F1F, sInterface='CFP2', sName='BERT-PPG'):
        'PPG Init Driver'

        aRegBase = {'CFP2': 0xC000,
                    'QDD' : 0xB000,
                   }

        if sInterface not in aRegBase:
            raise Exception('Unsupported Interface "%s"!' % sInterface)

        _PPG.__init__(self,
                      vInstrument=vInstrument,
                      vAddr=vAddr,
                      vMaxLane=8,
                      vRegBase=aRegBase[sInterface],
                      sName=sName)


class ED(_ED):
    '400G-BERT: ED'

    def __init__(self, vInstrument, vAddr=0x1F1F, sInterface='CFP2', sName='BERT-ED'):
        'ED Init Driver'

        aRegBase = {'CFP2': 0xC100,
                    'QDD' : 0xB100,
                   }

        if sInterface not in aRegBase:
            raise Exception('Unsupported Interface "%s"!' % sInterface)

        _PPG.__init__(self,
                      vInstrument=vInstrument,
                      vAddr=vAddr,
                      vMaxLane=8,
                      vRegBase=aRegBase[sInterface],
                      sName=sName)
