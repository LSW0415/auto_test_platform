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
 *    Instrument-OSC library.
 * HISTORY:
 *   2020.11.25        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.vt        import *
from common.converter import *
from common.utility   import *
from instrument._interface.ins_nin1 import Instrument as _Instrument
from instrument import i2cm


class OSC_6100(_Instrument):
    'OSC-6100 Driver'

    def __init__(self, vInstrument, sType='OSC-6100', sName='OSC'):
        'OSC-6100 Init Driver'

        _Instrument.__init__(self, vInstrument, sType, sName)

        self.aWavelengthTable = {
            '1310nm'    : 0x01,     # 1310nm
            '1550nm'    : 0x02,     # 1550nm

            'LWDM4'     : 0x30,     # LWDM4 (All Channel)
            'LWDM4-CH0' : 0x3E,     # LWDM4 (CH0 / 1295.56nm)
            'LWDM4-CH1' : 0x3D,     # LWDM4 (CH1 / 1300.05nm)
            'LWDM4-CH2' : 0x3B,     # LWDM4 (CH2 / 1304.58nm)
            'LWDM4-CH3' : 0x37,     # LWDM4 (CH3 / 1309.14nm)

            'CWDM4'     : 0x30,     # CWDM4 (All Channel)
            'CWDM4-CH0' : 0x3E,     # CWDM4 (CH0 / 1270nm)
            'CWDM4-CH1' : 0x3D,     # CWDM4 (CH1 / 1290nm)
            'CWDM4-CH2' : 0x3B,     # CWDM4 (CH2 / 1310nm)
            'CWDM4-CH3' : 0x37,     # CWDM4 (CH3 / 1330nm)
        }

        # disable OSC output
        self.SetOutputEnable(False)

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        self.WriteBit(0x70, 7, bEnable)
        time.sleep(0.5)

    def SetWavelength(self, sWavelength):
        'OSC Set Wavelength'

        if sWavelength not in self.aWavelengthTable:
            raise Exception('Unsupported Wavelength "%s"!' % sWavelength)

        vWavelengthId = self.aWavelengthTable[sWavelength]
        self.WriteBit(0x70, 0, vWavelengthId, vBitLen=7)
        time.sleep(3.5)

class OSC_G100C(_Instrument):
    'OSC-6100 Driver'

    def __init__(self, vInstrument, sType='OSC-G100C', sName='OSC'):
        'OSC-G100C Init Driver'

        _Instrument.__init__(self, vInstrument, sType, sName)

        self.aWavelengthTable = {
            '1310nm'    : 0x01,     # 1310nm
            '1550nm'    : 0x02,     # 1550nm

            'LWDM4'     : 0x30,     # LWDM4 (All Channel)
            'LWDM4-CH0' : 0x3E,     # LWDM4 (CH0 / 1295.56nm)
            'LWDM4-CH1' : 0x3D,     # LWDM4 (CH1 / 1300.05nm)
            'LWDM4-CH2' : 0x3B,     # LWDM4 (CH2 / 1304.58nm)
            'LWDM4-CH3' : 0x37,     # LWDM4 (CH3 / 1309.14nm)

            'CWDM4'     : 0x30,     # CWDM4 (All Channel)
            'CWDM4-CH0' : 0x3E,     # CWDM4 (CH0 / 1270nm)
            'CWDM4-CH1' : 0x3D,     # CWDM4 (CH1 / 1290nm)
            'CWDM4-CH2' : 0x3B,     # CWDM4 (CH2 / 1310nm)
            'CWDM4-CH3' : 0x37,     # CWDM4 (CH3 / 1330nm)
        }

        # disable OSC output
        self.SetOutputEnable(False)

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        self.WriteBit(0x70, 7, bEnable)
        time.sleep(0.5)

    def SetWavelength(self, sWavelength):
        'OSC Set Wavelength'

        if sWavelength not in self.aWavelengthTable:
            raise Exception('Unsupported Wavelength "%s"!' % sWavelength)

        vWavelengthId = self.aWavelengthTable[sWavelength]
        self.WriteBit(0x70, 0, vWavelengthId, vBitLen=7)
        time.sleep(3.5)


class OSC_E100(_Instrument):
    'OSC-E100 Driver'

    def __init__(self, vInstrument, sType='OSC-E100', sName='OSC'):
        'OSC-E100 Init Driver'

        self._type = sType

        self.aWavelengthTable = {
            'CWDM6-CH0' : 1342,
            'CWDM6-CH1' : 1490,
            'CWDM6-CH2' : 1577,
            'CWDM6-CH3' : 1330,
            'CWDM6-CH4' : 1350,
            'CWDM6-CH5' : 1370,
        }

        # disable OSC output
        self.SetOutputEnable(False)

    def GetDeviceName(self):
        return self._type

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        pass

    def SetWavelength(self, sWavelength):
        'OSC Set Wavelength'

        if sWavelength not in self.aWavelengthTable:
            raise Exception('Unsupported Wavelength "%s"!' % sWavelength)

        vWavelength = self.aWavelengthTable[sWavelength]
        _vt = VT()
        _vt.ReadLine('\n\nMake sure OSC is switched to %dnm, and press "ENTER" to continue ...\n' % vWavelength, bHighlight='YELLOW')

class _50G_PON_BERT(_Instrument):
    'OSC-E100 Driver'

    def __init__(self, vInstrument, sType='OSC-E100', sName='OSC'):
        'OSC-E100 Init Driver'

        self._type = sType

        self.aWavelengthTable = {
            '1342nm' : 1342,
            '1490nm' : 1490,
            '1577nm' : 1577,
        }

        # disable OSC output
        self.SetOutputEnable(False)

    def GetDeviceName(self):
        return self._type

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        pass

    def SetWavelength(self, sWavelength):
        'OSC Set Wavelength'

        if sWavelength not in self.aWavelengthTable:
            raise Exception('Unsupported Wavelength "%s"!' % sWavelength)

        vWavelength = self.aWavelengthTable[sWavelength]
        _vt = VT()
        _vt.ReadLine('\n\nMake sure OSC is switched to %dnm, and press "ENTER" to continue ...\n' % vWavelength, bHighlight='YELLOW')


class OSC_G100(_Instrument):
    'OSC-G100 Driver'

    def __init__(self, vInstrument, sType='OSC-G100', sName='OSC', vDutAddr=0x1A0):
        'OSC-G100 Init Driver'

        self._if   = i2cm.I2CM(vInstrument, sName=sName)
        self._type = sType
        self._vdutAddr=vDutAddr
        self.aWavelengthTable = {            
            1304 : 0,
            1306 : 1,
            1309 : 2,
            1311 : 3,
            1310 : 4,
        }

        # disable OSC output
        self.write(self._vdutAddr, 0x7F, 0X10)
        time.sleep(0.1)
        self.write(self._vdutAddr, 0x82, 0XFF)
        time.sleep(0.1)
        self.SetOutputEnable(False)
        
    def GetDeviceName(self):
        return self._type

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        pass

    def SetWavelength(self, vWavelength):
        'OSC Set Wavelength'

        if vWavelength not in self.aWavelengthTable:
            raise Exception('Unsupported Wavelength %s(nm)!' % str(vWavelength))

        vOswLane = self.aWavelengthTable[vWavelength]
        self.write(self._vdutAddr,0x82,0xFF^(2**vOswLane))
        time.sleep(0.1)

class OSC2(object):
    'Instrument-OSC Driver'

    def __init__(self, vInstrument, sType='BRT', sName='BRT'):
        'OSC Init Driver'

        # Instrument Key
        self.InstrumentKey = 'BRT'

        if sType.startswith('OSC-6100'):
            self._osc = OSC_6100(vInstrument, sName=sName)
        elif sType.startswith('OSC-E100'):
            self._osc = OSC_E100(vInstrument, sName=sName)
        elif sType.startswith('OSC-G100'):
            self._osc = OSC_G100(vInstrument, sName=sName)
        elif sType.startswith('50G-PON-BERT'):
            self._osc = _50G_PON_BERT(vInstrument, sName=sName)
        elif sType.startswith('OSC-G100C'):
            self._osc = OSC_G100C(vInstrument, sName=sName)
        else:
            raise Exception('Unsupported %s Type: %s' %
                            (self.InstrumentKey, self._type))

        # disable OSC output
        self.SetOutputEnable(False)

    def SetOutputEnable(self, bEnable):
        'OSC Set Output State'

        self._osc.SetOutputEnable(bEnable)

    def SetWavelength(self, sWavelength):
        'OSC Set Wavelength'

        self._osc.SetWavelength(sWavelength)

    def GetDeviceName(self):
        return self._osc.GetDeviceName()
