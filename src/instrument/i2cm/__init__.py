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
 *    Instrument-I2CM library.
 * HISTORY:
 *   2018.03.16        Panda.Xiong          Create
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


class I2CM():
    'Instrument-I2CM Driver'

    def __init__(self, vInstrument, vWriteDelayMs=0, vWriteMaxLen=8, sName='I2CM'):
        'I2CM Init Driver'

        # Instrument Key
        self.InstrumentKey = 'I2CM'

        self._bridge       = vInstrument._bridge
        self._writeDelayMs = vWriteDelayMs
        self._writeMaxLen  = vWriteMaxLen
        self._name         = sName
        self._cellBitWidth = 8

        # Instrument-I2CM internal init
        self.Init()

    def SetWriteDelay(self, vWriteDelayMs):
        'I2CM Set Write Delay (ms)'

        self._writeDelayMs = vWriteDelayMs

    def GetWriteDelay(self):
        'MDIOM Get Write Delay (ms)'
        return self._writeDelayMs

    def Init(self):
        'I2CM Internal Init'

        # reset the current active device SN
        self._devSN = None
        self.devSN  = None

        (devSN, self._devList) = bridge.GetActiveMaster(self._bridge, 'I2CM', self._name,ifChoose=False)
        self.ActiveMaster(devSN)

    def GetMasterList(self):
        'Get All Available I2CM Device List'

        return self._devList

    def ActiveMaster(self, devSN):
        'Active Specific I2CM Device'

        if devSN in self._devList:
            self.devSN  = devSN
            self._devSN = byref(create_string_buffer(devSN.encode()))
        else:
            raise Exception('Invalid I2CM Device "%s"!', devSN)

    def GetActiveMaster(self, bOnlyDevSN=True):
        'Get Current Actived I2CM Device'
        if bOnlyDevSN:
            return self.devSN
        else:
            return (self.devSN, self._devList[self.devSN], self._devList)

    def GetSlaveList(self):
        'Get All Available I2CM Slave List'

        vBusCount      = self.GetActiveMaster(False)[1]
        vMaxSlaveCount = ((vBusCount>>16)&0xFF) * ((vBusCount>>8)&0xFF) * ((vBusCount>>8)&0xFF) * 256

        aAddrBuf    = (c_uint32*vMaxSlaveCount)()
        vSlaveCount = self._bridge.I2CM_GetSlaveList(self._devSN, byref(aAddrBuf))

        return [aAddrBuf[i] for i in range(vSlaveCount)]

    def Probe(self, vAddr):
        'I2CM Probe Slave'

        probed = self._bridge.I2CM_Probe(self._devSN, vAddr)
        return probed

    def Stream(self, vAddr, aWriteBuf, vReadLen):
        'I2CM Stream'
        
        _writeBuf = (c_ubyte*len(aWriteBuf)) ()
        for i in range(len(aWriteBuf)):
            _writeBuf[i] = aWriteBuf[i]
        _readBuf  = (c_ubyte*vReadLen) ()
        if not self._bridge.I2CM_Stream(self._devSN, vAddr,
                                        len(_writeBuf), byref(_writeBuf),
                                        vReadLen, byref(_readBuf)):
            raise Exception('%s: I2CM Stream [%.8X] Failed!' %
                            (self.GetActiveMaster(), vAddr))
        return converter.ToList(_readBuf)

    def Read(self, vAddr, vOffset, vReadLen=1):
        'I2CM Read Byte(s), with/without offset'

        if vOffset is None:
            vOffset = []
        elif isinstance(vOffset, int):
            vOffset = [vOffset]
        elif isinstance(vOffset, list):
            pass

        buf = self.Stream(vAddr, vOffset, vReadLen)

        if vReadLen == 1:
            return int(buf[0])
        else:
            return buf

    def write(self, vAddr, vOffset, aBuf, writeDelayMs):
        'I2CM Write Byte(s), with/without offset'

        if vOffset is None:
            writeBuf = []
        elif isinstance(vOffset, int):
            writeBuf = [vOffset]
        elif isinstance(vOffset, list):
            writeBuf = vOffset
        else:
            raise Exception('Unsupported "vOffset" parameter(s)!')
        writeBuf += aBuf

        self.Stream(vAddr, writeBuf, 0)

        # wait for writing done
        if writeDelayMs > 0:
            # fixed write-delay time
            time.sleep(writeDelayMs/1000.0)
        elif writeDelayMs == -1:
            # auto write-delay time, use ack-polling (maximum 1000ms)
            for vElaspedTime in range(0,1000,5):
                if self.Probe(vAddr):
                    break
                time.sleep(0.005)
            else:
                raise Exception('I2CM Write[%.8X] Timeout!' % vAddr)

    def Write(self, vAddr, vOffset, aWriteBuf, bAckpolling=False):
        'I2CM Write Byte(s), with/without offset'

        writeDelayMs = -1 if bAckpolling else self._writeDelayMs
        aWriteBuf = converter.ToList(aWriteBuf)

        if vOffset is None:
            while aWriteBuf != []:
                writeLen  = min(len(aWriteBuf), self._writeMaxLen)
                writeBuf  = aWriteBuf[:writeLen]
                self.write(vAddr, vOffset, writeBuf, writeDelayMs)
                aWriteBuf = aWriteBuf[writeLen:]
        else:
            aOffsetBuf = converter.ToList(vOffset)

            offset = 0
            for i in aOffsetBuf:
                offset = (offset<<8) | (i&0xFF)

            while aWriteBuf != []:
                offsetBuf = []
                for i in range(len(aOffsetBuf)):
                    offsetBuf.append((offset>>((len(aOffsetBuf)-1-i)*8))&0xFF)
                writeLen  = min(len(aWriteBuf), self._writeMaxLen)
                writeBuf  = aWriteBuf[:writeLen]
                self.write(vAddr, offsetBuf, writeBuf, writeDelayMs)
                aWriteBuf = aWriteBuf[writeLen:]
                offset   += writeLen

    def ReadBit(self, vAddr, vOffset, vBit, vBitLen=1):
        'I2CM Read Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        'I2CM Write Bit Data'

        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vAddr, vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vAddr, vOffset, vTmpData)
