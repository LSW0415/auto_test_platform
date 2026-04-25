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
 *    Instrument-VOA library. (Self-Made VOA)
 * HISTORY:
 *   2018.09.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from bitstring import *
from common.converter import *
from instrument._interface.ins_nin1 import Instrument as _Instrument


class VOA2(_Instrument):
    'Instrument-VOA Driver'

    def __init__(self, vInstrument, sType='VOA', sName='VOA'):
        'VOA Init Driver'

        _Instrument.__init__(self, vInstrument, sType, sName)

        # Instrument Key
        self.InstrumentKey = 'VOA'

        # maximum attenuation table
        self.aMaxAttTable = {
            # Hardware Version: RevA
            'VOA-6100A' : 60,

            # Hardware Version: RevB
            'VOA-6106B' : 60,

            # Hardware Version: RevC
            'VOA-1203C' : 30,
            'VOA-1203CD': 30,
            'VOA-1203CQ': 30,
            'VOA-1206C' : 60,
            'VOA-6104C' : 40,
            'VOA-6104CD': 40,
            'VOA-6104CQ': 40,
            'VOA-6105C' : 50,
            'VOA-6106C' : 60,
            'VOA-L14O04A' : 40,

        }

        if self._type not in self.aMaxAttTable:
            raise Exception('Unsupported %s Type: %s' %
                            (self.InstrumentKey, self._type))
        self._maxATT = self.aMaxAttTable[self._type]

        self._maxCH = 1
        if len(self._type) == 10:
            if self._type[9] == 'D':
                self._maxCH = 2
            elif self._type[9] == 'Q':
                self._maxCH = 4

        # default, set to maximum attenuation, and enable output
        for vLane in range(self._maxCH):
            self.SetAttenuation(self._maxATT, vLane)
            self.SetOutputEnable(True, vLane)

    def GetMaxAttenuation(self):
        'VOA Get Maximum Supported Attenuation (dB)'

        return self._maxATT

    def GetMaxChannel(self):
        'VOA Get Maximum Supported Channel'

        return self._maxCH

    def SetWavelength(self, vWavelength, vLane=0):
        'VOA Set Wavelength (nm)'

        if (vLane < 0) or (vLane >= self._maxCH):
            raise Exception('Invalid VOA Lane[%d] Detected!' % vLane)

        vWavelength = int(round(vWavelength))

        if self._ifRev == 0:
            aWavelengthTable = {
                 850: 0,
                1310: 1,
                1490: 2,
                1550: 3,
            }
            if vWavelength not in aWavelengthTable:
                raise Exception('Unsupported Wavelength %d!' % vWavelength)
            self.WriteBit(0x5F, 6, aWavelengthTable[vWavelength], vBitLen=2)
        elif self._ifRev == 1:
            self.Write(0x5E, [(vWavelength>>8)&0xFF, (vWavelength>>0)&0xFF])
        elif self._ifRev == 2:
            self.Write(0x50+vLane*2, [(vWavelength>>8)&0xFF, (vWavelength>>0)&0xFF])
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        time.sleep(0.1)

    def GetWavelength(self, vLane=0):
        'VOA Get Wavelength (nm)'

        if (vLane < 0) or (vLane >= self._maxCH):
            raise Exception('Invalid VOA Lane[%d] Detected!' % vLane)

        if self._ifRev == 0:
            aWavelengthTable = {
                0: 850,
                1: 1310,
                2: 1490,
                3: 1550,
            }
            vWavelength = aWavelengthTable[self.ReadBit(0x5F,6,vBitLen=2)]
        elif self._ifRev == 1:
            vWavelength = ListToUint(self.Read(0x5E,2))
        elif self._ifRev == 2:
            vWavelength = ListToUint(self.Read(0x50+vLane*2,2))
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        return vWavelength

    def SetAttenuation(self, vAttenuation, vLane=0):
        'VOA Set Attenuation (dB)'

        if (vLane < 0) or (vLane >= self._maxCH):
            raise Exception('Invalid VOA Lane[%d] Detected!' % vLane)

        if self._ifRev in [0,1]:
            vLane = 0
        elif self._ifRev == 2:
            pass
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        if vAttenuation < 0:
            vAttenuation = 0
        if vAttenuation > self._maxATT:
            vAttenuation = self._maxATT
        vAttenuation = int(round(vAttenuation*100))
        vAttenuation = BitArray('0x%.4X'%vAttenuation).uint # force to uint16_t
        self.Write(0x40+vLane*2, [(vAttenuation>>8)&0xFF, (vAttenuation>>0)&0xFF])
        time.sleep(0.1)

    def GetAttenuation(self, vLane=0):
        'VOA Get Attenuation (dB)'

        if (vLane < 0) or (vLane >= self._maxCH):
            raise Exception('Invalid VOA Lane[%d] Detected!' % vLane)

        if self._ifRev in [0,1]:
            vLane = 0
        elif self._ifRev == 2:
            pass
        else:
            raise Exception('Unsupported Instrument Interface Version Detected!')

        vAttenuation = ListToUint(self.Read(0x40+vLane*2,2))
        return vAttenuation/100.0

    def SetOutputEnable(self, bEnable, vLane=0):
        'VOA Set Output State'

        if bEnable:
            bEnable = 0
        else:
            bEnable = 1

        if vLane == -1:
            self.Write(0x70, bEnable)
        else:
            if (vLane < 0) or (vLane >= self._maxCH):
                raise Exception('Invalid VOA Lane[%d] Detected!' % vLane)

            self.WriteBit(0x70, vLane, bEnable)
