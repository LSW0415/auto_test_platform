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
 *   Instrument Driver: MDIOM
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
import time
from ctypes import *
from common.utility import *
from common import converter
from instrument import bridge

# define all export modules
__all__ = ['cmd']


class MDIOM():
    'MDIOM Instrument Driver'

    def __init__(self, vInstrument, vWriteDelayMs=0, vWriteMaxLen=8, sName='MDIOM'):
        'Init MDIOM Driver'

        # Instrument Key
        self.InstrumentKey = 'MDIOM'

        self._bridge       = vInstrument._bridge
        self._writeDelayMs = vWriteDelayMs
        self._writeMaxLen  = vWriteMaxLen
        self._name         = sName
        self._cellBitWidth = 16

        # Instrument-MDIOM internal init
        self.Init()

    def SetWriteDelay(self, vWriteDelayMs):
        'MDIOM Set Write Delay (ms)'

        self._writeDelayMs = vWriteDelayMs

    def GetWriteDelay(self):
        'MDIOM Get Write Delay (ms)'

        return self._writeDelayMs

    def Init(self):
        'MDIOM Internal Init'

        # reset the current active device SN
        self._devSN = None
        self.devSN  = None

        (devSN, self._devList) = bridge.GetActiveMaster(self._bridge, 'MDIOM', self._name)
        self.ActiveMaster(devSN)

    def GetMasterList(self):
        'Get All Available MDIOM Device List'

        return self._devList

    def ActiveMaster(self, devSN):
        'Active Specific MDIOM Device'

        if devSN in self._devList:
            self.devSN  = devSN
            self._devSN = byref(create_string_buffer(devSN.encode()))
        else:
            raise Exception('Invalid MDIOM Device "%s"!', devSN)

    def GetActiveMaster(self, bOnlyDevSN=True):
        'Get Current Actived MDIOM Device'

        if bOnlyDevSN:
            return self.devSN
        else:
            return (self.devSN, self._devList[self.devSN])

    def FrameAddr(self, addr, offset):
        'MDIOM FrameAddr'

        self._bridge.MDIOM_FrameAddr(self._devSN, addr, offset)

    def FrameWrite(self, addr, data):
        'MDIOM FrameWrite'

        self._bridge.MDIOM_FrameWrite(self._devSN, addr, data)

    def FrameRead(self, addr):
        'MDIOM FrameRead'

        _data  = c_short(0xFFFF)
        if not self._bridge.MDIOM_FrameRead(self._devSN, addr, byref(_data)):
            raise Exception('%s: MDIOM FrameRead [%.4X] Failed!' % (self.GetActiveMaster(), addr))
        return _data.value

    def FramePRIA(self, addr):
        'MDIOM FramePRIA'

        _data  = c_short(0xFFFF)
        if not self._bridge.MDIOM_FramePRIA(self._devSN, addr, byref(_data)):
            raise Exception('%s: MDIOM FramePRIA [%.4X] Failed!' % (self.GetActiveMaster(), addr))
        return _data.value

    def Probe(self, addr):
        'MDIOM Probe Slave'

        return self._bridge.MDIOM_Probe(self._devSN, addr)

    def Read(self, addr, offset, cnt=1):
        'MDIOM Read Words(s)'

        if isinstance(offset, int):
            _readBuf = (c_ushort*cnt) ()
            if not self._bridge.MDIOM_Read(self._devSN, addr, offset, cnt, byref(_readBuf)):
                raise Exception('%s: MDIOM Read [%.4X] Failed!' % (self.GetActiveMaster(), addr))
        else:
            raise NotImplementedError('Unsupported MDIOM.Read() parameter(s)!')

        if cnt == 1:
            buf = int(_readBuf[0])
        else:
            buf = converter.ToList(_readBuf)

        return buf

    def write(self, addr, offset, buf):
        'MDIOM Write Words(s)'

        buf = converter.ToList(buf)

        if isinstance(offset, int):
            _writeBuf = (c_ushort*len(buf)) ()
            for i in range(len(buf)):
                _writeBuf[i] = buf[i]
            if not self._bridge.MDIOM_Write(self._devSN, addr, offset, len(_writeBuf), byref(_writeBuf)):
                raise Exception('%s: MDIOM Write [%.4X] Failed!' % (self.GetActiveMaster(), addr))
        else:
            raise NotImplementedError('Unsupported MDIOM.Write() parameter(s)!')

        # wait for writing done
        if self._writeDelayMs > 0:
            time.sleep(self._writeDelayMs/1000.0)

    def Write(self, vAddr, vOffset, aWriteBuf):
        'MDIOM Write Word(s)'

        aWriteBuf = converter.ToList(aWriteBuf)

        while aWriteBuf != []:
            writeLen  = min(len(aWriteBuf), self._writeMaxLen)
            writeBuf  = aWriteBuf[:writeLen]
            self.write(vAddr, vOffset, writeBuf)
            aWriteBuf = aWriteBuf[writeLen:]
            vOffset  += writeLen

    def ReadBit(self, vAddr, vOffset, vBit, vBitLen=1):
        'MDIOM Read Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        'MDIOM Write Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vAddr, vOffset, vTmpData)
