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
 *    Instrument-BERT library. (4CH-SFP56-BERT)
 * HISTORY:
 *   2023.04.25        Karl.Ren          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from common import logger
from instrument import i2cm


class _BERT(object):
    '50G-BERT: Basic'

    def __init__(self, vInstrument, vAddr=0xFFFFFFFF, sName='50G-BERT', vLogLevel=logger.WARN):
        '50G-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = '50G-BERT'
        self._if    = i2cm.I2CM(vInstrument, sName=sName)
        self._addr  = vAddr
        self._log  = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            '2.50G'  : 0,
            '10.31G' : 1,
            '20.63G' : 2,
            '25.00G' : 3,
            '25.78G' : 4,
            '26.56G' : 5,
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
            'PRBS7'  : 0x0,
            'PRBS11' : 0x3,
            'PRBS15' : 0x5,
            'PRBS23' : 0x7,
            'PRBS31' : 0x8,
        }

        if self.Read(0x7D) != 0x02:    # 初始代码0x20
            # BERT is not ready, force aborting
            raise Exception('BERT is Not-Ready!')

    def Read(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def cal_opm_readbit(self, vAddr, vOffset, vBit, vBitLen=1):
        self._if.ReadBit(vAddr, vOffset, vBit, vBitLen)
    
    def cal_opm_writebit(self, vAddr,vOffset, vBit, vVal, vBitLen=1):
        self._if.WriteBit(vAddr, vOffset, vBit, vVal, vBitLen)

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
        self.WriteBit(0x79, 7, 1)

        # wait for rules are really applied (self-clear)
        while self.ReadBit(0x79, 7) != 0:
            pass

    def GlobalConfig(self, sDateRate='26.56G', sSignalType='PAM4'):
        'BERT Global Configuration'

        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        if not sSignalType in self._signalTypeTable:
            raise Exception('Invalid Parameter: "sSignalType"!')

        vRegVal = self.Read(0x79)
        vRegVal = WriteBit(vRegVal, 1, self._dateRateTable[sDateRate], vBitLen=3)
        vRegVal = WriteBit(vRegVal, 4, self._signalTypeTable[sSignalType])
        self.Write(0x79, [vRegVal])

        # apply rule
        self.applyRule()

class _PPG(_BERT):
    '50G-BERT: PPG'

    def __init__(self, vInstrument, vMaxDUT=4, sName='BERT-PPG'):
        '50G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._maxDut  = vMaxDUT

        # disable all PPG
        self.Disable()

    def getDUTRange(self, vDut):
        if vDut == -1:
            vDutStart = 0
            vDutEnd   = self._maxDut
        else:
            if (vDut < 0) or (vDut >= self._maxDut):
                raise Exception('Invalid Parameter: "vDut"!')
            vDutStart = vDut
            vDutEnd   = vDut+1

        return (vDutStart, vDutEnd)

    def Config(self, vDut=-1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-PPG Configuration (vDut=-1, means all DUT)'

        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vDutStart, vDutEnd) = self.getDUTRange(vDut)
        self.SwitchPage(0x00)

        for vDut in range(vDutStart, vDutEnd, 1):
            vRegNo  = 0x80 + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vDut=-1, bEnable=True):
        'BERT-PPG Enable/Disable (vDut=-1, means all DUT)'

        (vDutStart, vDutEnd) = self.getDUTRange(vDut)
        self.SwitchPage(0x00)
        for vDut in range(vDutStart, vDutEnd, 1):
            vRegNo  = 0x80 + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])

    def Disable(self, vDut=-1):
        'BERT-PPG Disable (vDut=-1, means all DUT)'

        self.Enable(vDut, False)

    def Restart(self, vDut=-1):
        'BERT-PPG Restart (vDut=-1, means all DUT)'

        self.Disable(vDut)
        time.sleep(0.2)
        self.Enable(vDut)


class _ED(_BERT):
    '50G-BERT: ED'

    def __init__(self, vInstrument, vMaxDUT=4, sName='BERT-ED'):
        '50G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, sName=sName)
        self._maxDUT  = vMaxDUT

        # record Previous ED Status
        self._edStat_Prev = None

        # disable all ED
        self.Disable()

    def getDUTRange(self, vDut):
        if vDut == -1:
            vDutStart = 0
            vDutEnd   = self._maxDUT
        else:
            if (vDut < 0) or (vDut >= self._maxDUT):
                raise Exception('Invalid Parameter: "vDut"!')
            vDutStart = vDut
            vDutEnd   = vDut+1

        return (vDutStart, vDutEnd)

    def Config(self, vDut=-1, sPrbsMode='CMB', sPattern='PRBS31', bInvert=False):
        'BERT-ED Configuration (vDut=-1, means all DUT)'

        if not sPrbsMode in self._prbsModeTable:
            raise Exception('Invalid Parameter: "sPrbsMode"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')

        (vDutStart, vDutEnd) = self.getDUTRange(vDut)
        self.SwitchPage(0x00)
        for vDut in range(vDutStart, vDutEnd, 1):
            vRegNo  = 0x80 + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 4, self._patternTable[sPattern], vBitLen=4)
            self.Write(vRegNo, [vRegVal])

            vRegNo  = 0x8D + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 1, bInvert)
            vRegVal = WriteBit(vRegVal, 2, self._prbsModeTable[sPrbsMode])
            self.Write(vRegNo, [vRegVal])

        # apply rule
        self.applyRule()

    def Enable(self, vDut=-1, bEnable=True):
        'BERT-ED Enable/Disable (vDut=-1, means all DUT)'

        (vDutStart, vDutEnd) = self.getDUTRange(vDut)
        self.SwitchPage(0x00)
        for vDut in range(vDutStart, vDutEnd, 1):
            vRegNo  = 0x8D + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vRegVal = WriteBit(vRegVal, 0, bEnable)
            self.Write(vRegNo, [vRegVal])

        self._edStat_Prev = None

    def Disable(self, vDut=-1):
        'BERT-ED Disable (vDut=-1, means all DUT)'

        self.Enable(vDut, False)

    def Restart(self, vDut=-1):
        'BERT-ED Restart (vDut=-1, means all DUT)'

        self.Disable(vDut)
        time.sleep(0.2)
        self.Enable(vDut)

    def ClearCount(self, vDut=-1):
        'BERT-ED Clear Record (vDut=-1, means all DUT)'

        (vDutStart, vDutEnd)= self.getDUTRange(vDut)
        for vDut in range(vDutStart, vDutEnd, 1):
            self.SwitchPage(0)
            self.WriteBit(0x8D+vDut*0x10, 6, 0x2, vBitLen=2)
            while self.ReadBit(0x8D+vDut*0x10,6,vBitLen=2) != 0:
                time.sleep(0.01)

    def GetState(self, vDut=-1):
        'BERT-ED Get State (vDut=-1, means all DUT)'

        vEdStat = {}
        vEdStat['RXLOS']       = [False for i in range(self._maxDUT)]
        vEdStat['RXLOL']       = [False for i in range(self._maxDUT)]
        vEdStat['TotalBit']    = [0.0   for i in range(self._maxDUT)]
        vEdStat['ErrorBit']    = [0.0   for i in range(self._maxDUT)]
        vEdStat['ErrorBitLSB'] = [0.0   for i in range(self._maxDUT)]
        vEdStat['BER_RT']      = [0.0   for i in range(self._maxDUT)]
        vEdStat['BER_AVG']     = [0.0   for i in range(self._maxDUT)]

        (vDutStart, vDutEnd)= self.getDUTRange(vDut)

        for vDut in range(vDutStart, vDutEnd, 1):
            # force sync. raw count
            self.SwitchPage(0)
            self.WriteBit(0x8D+vDut*0x10, 6, 0x1, vBitLen=2)
            while self.ReadBit(0x8D+vDut*0x10,6,vBitLen=2) != 0:
                time.sleep(0.01)

            self.SwitchPage(0)
            vRegNo  = 0x8F + vDut*0x10
            vRegVal = self.Read(vRegNo)
            vLock   = ReadBit(vRegVal, 6)
            vLoss   = ReadBit(vRegVal, 7)

            vEdStat['RXLOS'][vDut] = vLoss   
            vEdStat['RXLOL'][vDut] = vLock

            self.SwitchPage(0x01)
            # TotalBit
            vTotalBit = ListToUint(self.Read(0x80+vDut*0x20,8), vWidth=8)
            vEdStat['TotalBit'][vDut] = vTotalBit

            # ErrorBit
            vErrorBit = ListToUint(self.Read(0x88+vDut*0x20,8), vWidth=8)
            vEdStat['ErrorBit'][vDut] = vErrorBit

            # ErrorBitLSB
            vErrorBitLSB = ListToUint(self.Read(0x90+vDut*0x20,8), vWidth=8)
            vEdStat['ErrorBitLSB'][vDut] = vErrorBitLSB

            # BER (Averaged)
            if vTotalBit == 0:
                vBER_AVG = 0.0
            else:
                vBER_AVG = float(vErrorBit) / float(vTotalBit)
                if vBER_AVG > 1.0:
                    vBER_AVG = 1.0
            vEdStat['BER_AVG'][vDut] = vBER_AVG

            # BER (Run-Time)
            if self._edStat_Prev is None:
                vBER_RT = vBER_AVG
            else:
                vTotalBitDelta = vTotalBit - self._edStat_Prev['TotalBit'][vDut]
                vErrorBitDelta = vErrorBit - self._edStat_Prev['ErrorBit'][vDut]
                if vTotalBitDelta == 0:
                    vBER_RT = 0.0
                else:
                    vBER_RT = float(vErrorBitDelta) / float(vTotalBitDelta)
                    if vBER_RT > 1.0:
                        vBER_RT = 1.0
            vEdStat['BER_RT'][vDut] = vBER_RT

            self._log.Info('DUT[%d]: TotalBit=%.16X, ErrorBit=%.16X, BER_RT=%.8E, BER_AVG=%.8E' %
                            (vDut,vTotalBit,vErrorBit,vBER_RT,vBER_AVG))

        # record Previous ED Status
        self._edStat_Prev = vEdStat

        return vEdStat


class PPG(_PPG):
    '50G-BERT: PPG'

    def __init__(self, vInstrument, sName='BERT-PPG'):
        'PPG Init Driver'

        _PPG.__init__(self, vInstrument, sName=sName)


class ED(_ED):
    '50G-BERT: ED'

    def __init__(self, vInstrument, sName='BERT-ED'):
        'ED Init Driver'

        _ED.__init__(self, vInstrument, sName=sName)
