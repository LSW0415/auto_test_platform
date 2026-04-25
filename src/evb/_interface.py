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
 *    DUT-Interface library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys
import time
from common.converter import *
from common.utility   import *
from common.memmap.accesser import ACCESSER as _ACCESS


class EVB(_ACCESS):
    def __init__(self, vInterface, vAddr=0xFF, sMemmap=None, sName='EVB'):
        self._if   = vInterface
        self._addr = vAddr

        _ACCESS.__init__(self, self._if, sMemmap)

        if self._if.InstrumentKey.startswith('I2CM'):
            # EVB-I2CM
            self._offsetPwd  = 0x7B
            self._offsetPage = 0x7F
        elif self._if.InstrumentKey.startswith('MDIOM'):
            # EVB-MDIOM
            self._offsetPwd  = 0xA07D
            self._offsetPage = 0xA07F

        # refresh EVB information
        self._vendorName = self.GetVendorName()
        self._vendorPN   = self.GetVendorPN()
        self._vendorSN   = self.GetVendorSN()
        self._dateCode   = self.GetDateCode()
        self._fwId       = self.GetFwId()
        self._fwVersion  = self.GetFwVersion()

    def Read(self, vOffset, vLen=1):
        return self._if.Read(self._addr, vOffset, vLen)

    def Write(self, vOffset, aBuf=[]):
        self._if.Write(self._addr, vOffset, aBuf)

    def ReadBit(self, vOffset, vBit, vBitLen=1):
        return self._if.ReadBit(self._addr, vOffset, vBit, vBitLen)

    def WriteBit(self, vOffset, vBit, vVal, vBitLen=1):
        self._if.WriteBit(self._addr, vOffset, vBit, vVal, vBitLen)

    def EnterPwd(self, aPwd):
        self.Write(self._offsetPwd, aPwd)
        time.sleep(0.05)

    def SwitchPage(self, vPage):
        self.Write(self._offsetPage, [vPage])
        time.sleep(0.05)

    def Reboot(self, vPwd=0xE37A97A2):
        self.EnterPwd(vPwd)

    def GetStateMachine(self):
        # unsupported by EVB
        return "(N/A)"

    def GetFwVersion(self):
        self.SwitchPage(0xFF)
        return ToFwVersion(self.Read(0xF8,8))

    def GetFwId(self):
        return self.GetFwVersion()[:11]

    def GetVendorName(self):
        aBuf = self.Read(0x10,0x10)
        return ToAscii(aBuf).strip()

    def GetVendorPN(self):
        aBuf = self.Read(0x20,0x10)
        return ToAscii(aBuf).strip()

    def GetVendorSN(self):
        aBuf = self.Read(0x30,0x10)
        return ToAscii(aBuf).strip()

    def GetDateCode(self):
        # unsupported by EVB
        return "(N/A)"
