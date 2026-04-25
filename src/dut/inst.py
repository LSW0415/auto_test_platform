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
 *    DUT-Instrument library.
 * HISTORY:
 *   2020.04.23        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility   import *
from common import logger
from instrument import i2cm


class Instrument(object):
    'Instrument-Basic Driver'

    def __init__(self, vInstrument, vDutAddr=0xFFFFFFFF, sName='Instrument', vLogLevel=logger.WARN):
        'Instrument-Basic Init Driver'

        self._log     = logger.Logger(sName, vLogLevel)
        self._if      = i2cm.I2CM(vInstrument, sName=sName)
        self._dutAddr = vDutAddr
        self._name    = sName

        # check whether instrument is ready
        if self.ReadBit(0x74,7) != 1:
            raise Exception('%s is Not-Ready!' % self._name)

    def probe(self, vAddr):
        return self._if.Probe(vAddr)

    def read(self, vAddr, vOffset, vLen=1):
        return self._if.Read(vAddr, vOffset, vLen)

    def write(self, vAddr, vOffset, aBuf):
        self._if.Write(vAddr, vOffset, aBuf)

    def readBit(self, vAddr, vOffset, vBit, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.read(vAddr,vOffset)
        return ((vTmpData>>vBit) & vMask)

    def writeBit(self, vAddr, vOffset, vBit, vVal, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.read(vAddr,vOffset)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.write(vAddr, vOffset, vTmpData)

    def GetDeviceName(self):
        return self._if.GetActiveMaster()

    def Probe(self):
        return self.probe(self._dutAddr)

    def Read(self, vOffset, vLen=1):
        return self.read(self._dutAddr, vOffset, vLen)

    def Write(self, vOffset, aBuf):
        self.write(self._dutAddr, vOffset, aBuf)

    def ReadBit(self, vOffset, vBit, vBitLen=1):
        return self.readBit(self._dutAddr, vOffset, vBit, vBitLen)

    def WriteBit(self, vOffset, vBit, vVal, vBitLen=1):
        self.writeBit(self._dutAddr, vOffset, vBit, vVal, vBitLen)

    def EnterPwd(self, vPwd):
        self.Write(0x7B, UintToList(vPwd))
        time.sleep(0.01)

    def SwitchPage(self, vPage):
        if self.Read(0x7F) != vPage:
            self.Write(0x7F, [vPage])
            time.sleep(0.01)

    def Reboot(self, vPwd=0xE37A97A2):
        self.EnterPwd(vPwd)

    def GetFwVersion(self):
        self.SwitchPage(0xFF)
        return ToFwVersion(self.Read(0xF8,8))

    def GetFwId(self):
        return self.GetFwVersion()[:11]

    def GetVendorName(self):
        aBuf = self.Read(0x10,0x10)
        return ToAscii(aBuf).strip()

    def getVendorPN(self):
        aBuf = self.Read(0x20,0x10)
        return ToAscii(aBuf).strip()

    def GetVendorPN(self):
        return self._type

    def GetVendorSN(self):
        aBuf = self.Read(0x30,0x10)
        return ToAscii(aBuf).strip()


