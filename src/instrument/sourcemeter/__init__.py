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
 *    Instrument-SourceMeter library.
 * HISTORY:
 *   2017.09.01        Panda.Xiong          Create
 *
******************************************************************************
"""

import clr
import time
from common import converter
from System import Boolean, Double

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *
from Genray.Lib.Instrument.Device.SourceMeter import *


class SourceMeter():
    'SourceMeter Instrument Driver'

    def __init__(self, vInstrument, sName='SourceMeter'):
        'SourceMeter Init Driver'

        # Instrument Key
        self.InstrumentKey = 'SOURCEMETER'

        try:
            self._sourceMeter = DeviceManager.Manager.GetDevice[ISourceMeter](sName)
            self._sourceMeter.Initialize()
        except:
            raise Exception('Instrument-SourceMeter Init Failed!')

        # default, output disabled
        self.SetOutputEnable(False)

    def GetDeviceName(self):
        return self._sourceMeter.GetCurrentDeviceName()

    def SetUnlock(self):
        'Unlock Current SourceMeter Device'

        self._sourceMeter.SetUnlock()

    def SetIsource(self, uA):
        'SourceMeter Set I-Source (uA)'

        _A = Double(uA/1000000.0)
        self._sourceMeter.SetCurrent(_A)

    def SetVsource(self, mV):
        'SourceMeter Set V-Source (mV)'

        _V = Double(uV/1000.0)
        self._sourceMeter.SetVoltage(_V)

    def SetOutputEnable(self, enable):
        'SourceMeter Set Output State'

        _enable = Boolean(enable)
        self._sourceMeter.SetOutput(_enable)

    def GetImeasure(self):
        'SourceMeter Get I-Measure (uA)'

        _I = self._sourceMeter.ReadCurrentValue()
        return _I*1000000.0

    def GetVmeasure(self):
        'SourceMeter Get V-Measure (mV)'

        _V = self._sourceMeter.ReadVoltageValue()
        return _V*1000.0

    def SetIprotection(self, uA):
        'SourceMeter Set I-Protection (uA)'

        _A = Double(uA/1000000.0)
        self._sourceMeter.SetProtectionCurrent(_A)

    def SetVprotection(self, mV):
        'SourceMeter Set V-Protection (mV)'

        _V = Double(mV/1000.0)
        self._sourceMeter.SetProtectionVoltage(_V)

    def GetIprotection(self):
        'SourceMeter Get I-Protection (uA)'

        _I = self._sourceMeter.GetProtectionCurrent()
        return _I*1000000.0

    def GetVprotection(self):
        'SourceMeter Get V-Protection (mV)'

        _V = self._sourceMeter.GetProtectionVoltage()
        return _V*1000.0
