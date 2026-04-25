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
 *    Instrument-BERT library. (100G-CFP2-BERT)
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


class _BERT(object):
    '100G-BERT: Basic'

    def __init__(self, vInstrument, vAddr=0x1F1F, sName='100G-BERT', vLogLevel=logger.WARN):
        '100G-BERT Init Driver'

        # Instrument Key
        self.InstrumentKey = '100G-BERT'

        self._if           = mdiom.MDIOM(vInstrument, sName=sName)
        self._addr         = vAddr
        self._responseTime = 0.1

        self._log  = logger.Logger(sName, vLogLevel)

        self._dateRateTable = {
            '100GE' : 0,
            '40GE'  : 1,
            'OUT4'  : 3,
            'KR4'   : 0,
            'KP4'   : 6,
        }

        self._patternTable = {
            'PRBS7'  : 0x0,
            'PRBS9'  : 0x4,
            'PRBS15' : 0x1,
            'PRBS23' : 0x2,
            'PRBS31' : 0x3,
        }

        if self.ReadBit(0xA07F,0xF) != 1:
            # raw count format is unsupported, force aborting
            raise Exception('Please upgrade BERT firmware first!')

        if self.Read(0xA016) != 0x20:
            # BERT is not ready, force aborting
            raise Exception('BERT is Not-Ready!')

    def Read(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def Write(self, vOffset, aBuf=[]):
        self._if.Write(self._addr, vOffset, aBuf)
        time.sleep(self._responseTime)

    def ReadBit(self, vOffset, vBit, vBitLen=1):
        return self._if.ReadBit(self._addr, vOffset, vBit, vBitLen)

    def WriteBit(self, vOffset, vBit, vVal, vBitLen=1):
        self._if.WriteBit(self._addr, vOffset, vBit, vVal, vBitLen)
        time.sleep(self._responseTime)

    def GlobalConfig(self, sDateRate='100GE', **args):
        'BERT Global Configuration'

        # set date rate
        if not sDateRate in self._dateRateTable:
            raise Exception('Unsupported Date Rate!')
        self.WriteBit(0xA011, 1, self._dateRateTable[sDateRate], vBitLen=3)


class _PPG(_BERT):
    '100G-BERT: PPG'

    def __init__(self, vInstrument, vAddr=0x1F1F, sName='BERT-PPG'):
        '100G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vAddr, sName)

        self._maxLane     = 4
        self._maxLaneMask = (1<<self._maxLane)-1

        # globally disable PPG
        self.Disable()

    def Config(self, vLane=-1, sSignalType='NRZ', sPattern='PRBS31', bInvert=False):
        'BERT-PPG Configuration (vLane=-1, means all lanes)'

        if vLane != -1:
            raise Exception('Invalid Parameter: "vLane"!')
        if sSignalType != 'NRZ':
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')
        if bInvert != False:
            raise Exception('Invalid Parameter: "bInvert"!')

        # pattern
        self.WriteBit(0xA015, 0xF, (self._patternTable[sPattern]>>2)&0x1)
        self.WriteBit(0xA011, 0xC, (self._patternTable[sPattern]>>0)&0x3, vBitLen=2)

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-PPG Enable/Disable (vLane=-1, means all lanes)'

        if vLane == -1:
            self.Write(0xA013, (self._maxLaneMask,0x0)[bEnable])
        else:
            self.WriteBit(0xA013, vLane, (1,0)[bEnable])

        # globally disable PPG, while all lanes are disabled
        if self.Read(0xA013) == self._maxLaneMask:
            self.WriteBit(0xA011, 0xE, 0)
        else:
            self.WriteBit(0xA011, 0xE, 1)

    def Disable(self, vLane=-1):
        'BERT-PPG Disable (vLane=-1, means all lanes)'

        self.Enable(vLane, False)

    def Restart(self, vLane=-1):
        'BERT-PPG Restart (vLane=-1, means all lanes)'

        self.Disable(vLane)
        time.sleep(0.2)
        self.Enable(vLane)


class _ED(_BERT):
    '100G-BERT: ED'

    def __init__(self, vInstrument, vAddr=0x1F1F, sName='BERT-ED'):
        '100G-BERT PPG Init Driver'

        _BERT.__init__(self, vInstrument, vAddr, sName)

        self._maxLane     = 4
        self._maxLaneMask = (1<<self._maxLane)-1

        # globally disable ED
        self.Disable()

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

        if vLane != -1:
            raise Exception('Invalid Parameter: "vLane"!')
        if sSignalType != 'NRZ':
            raise Exception('Invalid Parameter: "sSignalType"!')
        if not sPattern in self._patternTable:
            raise Exception('Invalid Parameter: "sPattern"!')
        if bInvert != False:
            raise Exception('Invalid Parameter: "bInvert"!')

        # pattern
        self.WriteBit(0xA015, 0xE, (self._patternTable[sPattern]>>2)&0x1)
        self.WriteBit(0xA012, 0xC, (self._patternTable[sPattern]>>0)&0x3, vBitLen=2)

    def Enable(self, vLane=-1, bEnable=True):
        'BERT-ED Enable/Disable (vLane=-1, means all lanes)'

        if vLane != -1:
            raise Exception('Invalid Parameter: "vLane"!')

        # globally enable/disable ED
        self.WriteBit(0xA012, 0xE, bEnable)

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
        self.WriteBit(0xA07F, 0x0, 0x1)
        while self.ReadBit(0xA07F,0x0) == 0x1:
            time.sleep(0.01)

        aFS       = self.Read(0xA210, self._maxLane)
        aFS_Latch = self.Read(0xA230, self._maxLane)
        (vLaneStart, vLaneEnd) = self.getLaneRange(vLane)
        for vLane in range(vLaneStart, vLaneEnd, 1):
            vRXLOS = ReadBit(aFS[vLane],4) | ReadBit(aFS_Latch[vLane],4)
            vRXLOL = ReadBit(aFS[vLane],3) | ReadBit(aFS_Latch[vLane],3)

            vEdStat['RXLOS'][vLane] = vRXLOS
            vEdStat['RXLOL'][vLane] = vRXLOL

            # TotalBit
            vTotalBit = ListToUint(self.Read(0xA070,self._maxLane), vWidth=16)
            vEdStat['TotalBit'][vLane] = vTotalBit

            # ErrorBit
            vErrorBit = ListToUint(self.Read(0xA060+vLane*4,self._maxLane), vWidth=16)
            vEdStat['ErrorBit'][vLane] = vErrorBit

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


class PPG(_PPG):
    '100G-BERT: PPG'

    def __init__(self, vInstrument, vAddr=0x1F1F, sName='BERT-PPG'):
        'PPG Init Driver'

        _PPG.__init__(self, vInstrument, vAddr, sName)


class ED(_ED):
    '100G-BERT: ED'

    def __init__(self, vInstrument, vAddr=0x1F1F, sName='BERT-ED'):
        'ED Init Driver'

        _ED.__init__(self, vInstrument, vAddr, sName)
