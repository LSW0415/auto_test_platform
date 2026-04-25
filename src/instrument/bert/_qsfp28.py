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
 *    Instrument-BERT library. (2CH-QSFP28-BERT)
 * HISTORY:
 *   2020.04.23        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import i2cm


class _BERT(object):
    '2CH-QSFP28: Basic'

    def __init__(self, vInstrument, vDutId, vAddr=0xFFFFFFFF, sName='2CH-QSFP28', vLogLevel=logger.WARN):
        '22CH-QSFP28 Init Driver'

        # Instrument Key
        self.InstrumentKey = '2CH-QSFP28'

        self._if    = i2cm.I2CM(vInstrument, sName=sName)
        self._addr  = vAddr
        self._dutId = vDutId

        self._log  = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            '40GE' : 0,
            '100GE': 1,
            'OTU4' : 2,
            'KR4'  : 3,
            'KP4'  : 4,
            '64GFC': 5,
        }

        if self.Read(0x7D) != 0x20:
            # BERT is not ready, force aborting
            raise Exception('BERT is Not-Ready!')

    def Read(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def read_dut(self,dut_addr,dut_vOffset,dut_vLen):
        return self._if.Read(dut_addr, dut_vOffset, dut_vLen)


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
        self.WriteBit(0x79+self._dutId, 7, 1)

        # wait for rules are really applied (self-clear)
        while self.ReadBit(0x79+self._dutId,7) != 0:
            pass

    def GlobalConfig(self, sDateRate='100GE', **args):
        'BERT Global Configuration'

        # set date rate
        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        self.WriteBit(0x79+self._dutId, 1, self._dateRateTable[sDateRate], vBitLen=3)

        # apply rule
        self.applyRule()


class _PPG(_BERT):
    '200G-BERT: PPG'

    def __init__(self, vInstrument, vDutId, vMaxLane=4, sName='BERT-PPG'):
        '200G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vDutId, sName=sName)
        self._maxLane  = vMaxLane
        self._laneBase = self._dutId*self._maxLane

        self._patternTable = {
            'PRBS7'  : 0,
            'PRBS9'  : 1,
            'PRBS15' : 2,
            'PRBS23' : 3,
            'PRBS31' : 4,
        }

        # disable all PPG
        self.Disable()

    def getLaneRange(self, vLane):
        if vLane == -1:
            vLaneStart = self._laneBase
            vLaneEnd   = vLaneStart+self._maxLane
        else:
            if (vLane < 0) or (vLane >= self._maxLane):
                raise Exception('Invalid Parameter: "vLane"!')
            vLaneStart = vLane
            vLaneEnd   = vLane+1

        return (vLaneStart, vLaneEnd)

    def Config(self, vLane=-1, sSignalType='NRZ', sPattern='PRBS31', bInvert=False):
        'BERT-PPG Configuration (vLane=-1, means all lanes)'

        if sSignalType != 'NRZ':
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        self.SwitchPage(0x00)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = 0x80 + vLane*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._patternTable[sPattern], vBitLen=3)
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-PPG Enable/Disable (vLane=-1, means all lanes)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        self.SwitchPage(0x00)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = 0x80 + vLane*0x10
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


class _ED(_BERT):
    '200G-BERT: ED'

    def __init__(self, vInstrument, vDutId, vMaxLane=4, sName='BERT-ED'):
        '200G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vDutId, sName=sName)
        self._maxLane  = vMaxLane
        self._laneBase = self._dutId*self._maxLane

        self._patternTable = {
            'PRBS7'  : 0,
            'PRBS9'  : 1,
            'PRBS15' : 2,
            'PRBS23' : 3,
            'PRBS31' : 4,

            0 : 'PRBS7' ,
            1 : 'PRBS9' ,
            2 : 'PRBS15',
            3 : 'PRBS23',
            4 : 'PRBS31',
        }

        # record Previous ED Status
        self._edStat_Prev = None

        # disable all ED
        self.Disable()

    def getLaneRange(self, vLane):
        if vLane == -1:
            vLaneStart = self._laneBase
            vLaneEnd   = vLaneStart+self._maxLane
        else:
            if (vLane < 0) or (vLane >= self._maxLane):
                raise Exception('Invalid Parameter: "vLane"!')
            vLaneStart = vLane
            vLaneEnd   = vLane+1

        return (vLaneStart, vLaneEnd)

    def Config(self, vLane=-1, sSignalType='NRZ', sPattern='PRBS31', bInvert=False):
        'BERT-ED Configuration (vLane=-1, means all lanes)'

        if sSignalType != 'NRZ':
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        self.SwitchPage(0x00)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = 0x88 + vLane*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._patternTable[sPattern], vBitLen=3)
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-ED Enable/Disable (vLane=-1, means all lanes)'

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        self.SwitchPage(0x00)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRegNo  = 0x88 + vLane*0x10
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

        # force sync. raw count
        self.WriteBit(0x79+self._dutId, 5, 0x1, vBitLen=2)
        while self.ReadBit(0x79+self._dutId,5,vBitLen=2) != 0:
            time.sleep(0.01)

        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vLogLane = vLane - vLaneStart

            self.SwitchPage(0x00)

            vRegNo  = 0x8F + vLane*0x10
            vRegVal = self.Read(vRegNo)
            vLock = ReadBit(vRegVal, 0)

            vEdStat['RXLOS'][vLogLane] = False    # RXLOS is unsupported by BERT
            vEdStat['RXLOL'][vLogLane] = not vLock

            self.SwitchPage(0x01)

            # TotalBit
            vTotalBit = ListToUint(self.Read(0x80+vLane*0x10,8), vWidth=8)
            vEdStat['TotalBit'][vLogLane] = vTotalBit

            # ErrorBit
            vErrorBit = ListToUint(self.Read(0x88+vLane*0x10,8), vWidth=8)
            vEdStat['ErrorBit'][vLogLane] = vErrorBit

            # BER (Averaged)
            if vTotalBit == 0:
                vBER_AVG = 0.0
            else:
                vBER_AVG = float(vErrorBit) / float(vTotalBit)
                if vBER_AVG > 1.0:
                    vBER_AVG = 1.0
            vEdStat['BER_AVG'][vLogLane] = vBER_AVG

            # BER (Run-Time)
            if self._edStat_Prev is None:
                vBER_RT = vBER_AVG
            else:
                vTotalBitDelta = vTotalBit - self._edStat_Prev['TotalBit'][vLogLane]
                vErrorBitDelta = vErrorBit - self._edStat_Prev['ErrorBit'][vLogLane]
                if vTotalBitDelta == 0:
                    vBER_RT = 0.0
                else:
                    vBER_RT = float(vErrorBitDelta) / float(vTotalBitDelta)
                    if vBER_RT > 1.0:
                        vBER_RT = 1.0
            vEdStat['BER_RT'][vLogLane] = vBER_RT

            self._log.Info('Lane[%d]: TotalBit=%.16X, ErrorBit=%.16X, BER_RT=%.8E, BER_AVG=%.8E' %
                            (vLogLane,vTotalBit,vErrorBit,vBER_RT,vBER_AVG))

        # record Previous ED Status
        self._edStat_Prev = vEdStat

        return vEdStat


class PPG(_PPG):
    '200G-BERT: PPG'

    def __init__(self, vInstrument, vDutId=0, sName='BERT-PPG'):
        'PPG Init Driver'

        _PPG.__init__(self, vInstrument, vDutId, sName=sName)


class ED(_ED):
    '200G-BERT: ED'

    def __init__(self, vInstrument, vDutId=0, sName='BERT-ED'):
        'ED Init Driver'

        _ED.__init__(self, vInstrument, vDutId, sName=sName)
