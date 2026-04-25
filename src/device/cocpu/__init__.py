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
 *    Device-CoCPU Library.
 * HISTORY:
 *   2019.06.10        Panda.Xiong          Create
 *
******************************************************************************
"""

from common.utility import *
from common.converter import *


class _CoCPU(object):
    'CoCPU: basic API'

    def __init__(self, vInterface, vAddr):
        self._if   = vInterface
        self._addr = vAddr

        self._supportedCoCPU = {
            '110-0001-02' : 'EFM8LB1',
            '110-0137-01' : 'EFM8LB1',
        }
        self._name = self.GetName()

    def Probe(self):
        return self._if.Probe(self._addr)

    def Read(self, vRegNo, vReadLen=1):
        return self._if.Read(self._addr, vRegNo, vReadLen)

    def Write(self, vRegNo, aWriteBuf):
        self._if.Write(self._addr, vRegNo, aWriteBuf)

    def ReadBit(self, vRegNo, vBit, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vRegNo)
        return ((vTmpData>>vBit) & vMask)

    def WriteBit(self, vRegNo, vBit, vVal, vBitLen=1):
        vMask    = GetMask(vBit,vBitLen,False)
        vTmpData = self.Read(vRegNo)
        vTmpData = (ClearBit(vTmpData,vBit,vBitLen) | ((vVal&vMask)<<vBit))
        self.Write(vRegNo, vTmpData)

    def GetFwVersion(self):
        return ToFwVersion(self.Read(0xF8,8))

    def GetFwId(self):
        return self.GetFwVersion()[:11]

    def GetName(self):
        sFwId = self.GetFwId()
        if sFwId in self._supportedCoCPU:
            return self._supportedCoCPU[sFwId]
        else:
            return 'Unknown'


class CoCPU_GPIO(object):
    'CoCPU: GPIO related API'

    def __init__(self, vInterface, vAddr):
        self._cocpu = _CoCPU(vInterface, vAddr)

    def GetConfig(self):
        'GPIO: Get Config'

        if self._cocpu._name == 'EFM8LB1':
            vPortMax  = 3
            vBitMax   = 8
            vPortAbbr = 0
        else:
            raise Exception('Unsupported CoCPU Detected!')

        return [vPortMax,vBitMax,vPortAbbr]

    def ReadPort(self, vPort):
        'GPIO: Read IO Port Value'

        return self._cocpu.Read(0x08+vPort)

    def WritePort(self, vPort, vVal):
        'GPIO: Write IO Port Value'

        self._cocpu.Write(0x00+vPort, vVal)

    def ReadPin(self, vPort, vBit):
        'GPIO: Read IO Pin Value'

        return (self._cocpu.ReadPort(vPort) >> vBit) & 0x1

    def WritePin(self, vPort, vBit, vVal):
        'GPIO: Write IO Pin Value'

        vPortVal = self.ReadPort(vPort)
        vNewPortVal = (vPortVal&~(1<<vBit)) | (vVal<<vBit)
        self.WritePort(vPort, vNewPortVal)


class CoCPU_ADC(object):
    'CoCPU: ADC related API'

    def __init__(self, vInterface, vAddr):
        self._cocpu = _CoCPU(vInterface, vAddr)

    def GetConfig(self):
        'ADC: Get Config'

        if self._cocpu._name == 'EFM8LB1':
            vChannelMax = 23
            vResolution = 14
            vVREF_mV    = 3300
        else:
            raise Exception('Unsupported CoCPU Detected!')

        return [vChannelMax,vResolution,vVREF_mV]

    def Read(self, vChannel):
        'ADC: Read Channel Value'

        return ListToUint(self._cocpu.Read(0x10+(vChannel<<1), 2))


class CoCPU_VDAC(object):
    'CoCPU: VDAC related API'

    def __init__(self, vInterface, vAddr):
        self._cocpu = _CoCPU(vInterface, vAddr)

    def GetConfig(self):
        'VDAC: Get Config'

        if self._cocpu._name == 'EFM8LB1':
            vChannelMax = 3
            vResolution = 12
            vVREF_mV    = 2400
        else:
            raise Exception('Unsupported CoCPU Detected!')

        return [vChannelMax,vResolution,vVREF_mV]

    def Read(self, vChannel):
        'VDAC: Read Channel Value'

        return ListToUint(self._cocpu.Read(0x50+(vChannel<<1), 2))

    def Write(self, vChannel, vVal):
        'VDAC: Write Channel Value'

        self._cocpu.Write(0x50+(vChannel<<1), UintToList(vVal,16))


class CoCPU_IDAC(object):
    'CoCPU: IDAC related API'

    def __init__(self, vInterface, vAddr):
        self._cocpu = _CoCPU(vInterface, vAddr)

    def GetConfig(self):
        'IDAC: Get Config'

        if self._cocpu._name == 'EFM8LB1':
            vChannelMax = -1
            vResolution = 12
            vVREF_mV    = 2500
        else:
            raise Exception('Unsupported CoCPU Detected!')

        return [vChannelMax,vResolution,vVREF_mV]

    def Read(self, vChannel):
        'IDAC: Read Channel Value'

        # unsupported yet
        return 0x0000

    def Write(self, vChannel, vVal):
        'IDAC: Write Channel Value'

        # unsupported yet
        pass
