'''
Author: Created by Geralt on {time}
Last Modified: Last Modified by Geralt on {time}
File Name: {fileName}
File Format: {fileFormat}
Project Name: {projectName}
Project Version: {projectVersion}
Project Description: {projectDescription}
'''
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
 *    Instrument-VOA library.
 * HISTORY:
 *   2017.09.01        Panda.Xiong          Create
 *
******************************************************************************
"""

import clr
import time
import sys
from common import converter
from System import Boolean, Double

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *
from Genray.Lib.Instrument.Device.VOA import *


class VOA_AGILENT():
    'VOA Instrument Driver'

    def __init__(self, sName='VOA_AG'):
        'VOA Init Driver'

        # Instrument Key
        self.InstrumentKey = 'VOA_AGILENT'

        self._voa = DeviceManager.Manager.GetDevice[IVOA](sName)
        self._voa.Initialize()

        self.MaxATT = 60.0
        self.SetAttenuation(self.MaxATT)
        self.SetOutputEnable(True)

    def GetDeviceName(self):
        return self._voa.GetCurrentDeviceName()

    def SetUnlock(self):
        'Unlock Current VOA Device'

        self._voa.SetUnlock()

    def GetMaxAttenuation(self):
        'VOA Get Maximum Supported Attenuation (dB)'

        return self.MaxATT

    def SetWavelength(self, wavelength):
        'VOA Set Wavelength (nm)'

        _wavelength = Double(wavelength)
        self._voa.SetWaveLength(_wavelength)

    def GetWavelength(self):
        'VOA Get Wavelength (nm)'

        _wavelength = self._voa.GetWaveLength()
        return int(_wavelength)

    def SetAttenuation(self, attenuation):
        'VOA Set Attenuation (dB)'
        if attenuation > self.GetMaxAttenuation():
            attenuation = self.GetMaxAttenuation()
        _attenuation = Double(attenuation)
        self._voa.SetAttenuation(_attenuation)

    def GetAttenuation(self):
        'VOA Get Attenuation (dB)'

        _attenuation = self._voa.GetAttenuation()
        return float(_attenuation)

    def SetOutputEnable(self, enable):
        'VOA Set Output State'

        _enable = Boolean(enable)
        self._voa.SetOutputEnable(_enable)

    def GetOutputEnable(self):
        'VOA Get Output State'

        _enable = self._voa.GetOutputEnable()
        return bool(_enable)
