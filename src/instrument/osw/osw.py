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
 *    Instrument-OSW library.
 * HISTORY:
 *   2017.11.17        Panda.Xiong          Create
 *
******************************************************************************
"""

import clr
import sys
from common import converter
from System import Boolean, UInt16

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *
from Genray.Lib.Instrument.Device.OpticalSwitch import *


class OSW(object):
    'OSW Instrument Driver'

    def __init__(self, sName='OSW'):
        'OSW Init Driver'

        # Instrument Key
        self.InstrumentKey = 'OSW'

        self._osw = DeviceManager.Manager.GetDevice[IOpticalSwitch](sName)
        self._osw.Initialize()

    def GetDeviceName(self):
        return self._osw.GetCurrentDeviceName()

    def SetUnlock():
        'Unlock Current OSW Device'

        self._osw.SetUnlock()

    def GetMaxChannel(self):
        'OSW Get Maximum Channel'

        self._osw.GetMaxChannel()

    def CloseAllChannel(self):
        'OSW Close All Channel'

        self._osw.CloseAllChannel()

    def SelectChannel(self, channel):
        'OSW Select Channel (start from 0)'

        _channel = UInt16(channel+1)
        self._osw.SelectChannel.Overloads[UInt16,Boolean](_channel,True)

    def GetCurrentChannel(self):
        'OSW Get Current Selected Channel (start from 0)'

        _channel = self._osw.GetCurrentChannel()
        return int(_channel)-1
