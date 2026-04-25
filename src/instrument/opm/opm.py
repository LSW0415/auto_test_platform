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
 *    Instrument-OPM library.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import clr
import time
import math
import statistics
from common import converter
from System import Boolean, Single, Byte

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *
from Genray.Lib.Instrument.Device.OPM import *


class OPM():
    'OPM Instrument Driver'

    def __init__(self,
                 device_key='OPM',
                 wavelength=1310,
                 channel=-1,
                 tolerance=0.02,
                 vPowerOffset=0.0):
        'OPM Init Driver'

        self._powerOffset = vPowerOffset

        # Instrument Key
        self.InstrumentKey = 'OPM'

        self.device_key = device_key
        self.wavelength = wavelength
        self.channel    = channel
        self.tolerance  = tolerance

        try:
            self._opm = DeviceManager.Manager.GetDevice[IOPM](device_key)
            self._opm.Initialize()
        except:
            raise Exception('%s Internal Init Failed!' % self.device_key)

        self.SetWavelength(self.wavelength, self.channel)

    def GetDeviceName(self):
        return self._opm.GetCurrentDeviceName()

    def getPower(self, vLane=-1, waitStable=True):
        'OPM Get Power (dBm)'

        if vLane < 0:
            vLane = self.channel

        try:
            _waitStable = Boolean(waitStable)
            if vLane < 0:
                _power = self._opm.GetPower.Overloads[Boolean](_waitStable)
            else:
                _lane  = Byte(vLane+1)
                _power = self._opm.GetPower.Overloads[Byte,Boolean](_lane,_waitStable)
        except:
            raise Exception('%s CH%d getPower Failed!' % (self.device_key,vLane))

        return float(_power)

    def SetUnlock(self):
        'Unlock Current OPM Device'

        try:
            self._opm.SetUnlock()
        except:
            raise Exception('%s SetUnlock Failed!' % self.device_key)

    def SetWavelength(self, vWavelength, vLane=-1):
        'OPM Set Wavelength (nm)'

        if vLane < 0:
            vLane = self.channel

        aWavelengthRemapTable = {
            1296: 1300,
            1305: 1310,
            1309: 1310,
        }
        aWavelengthRemapTable_FHP2A04 = {
            1270: 1300,
            1290: 1300,
            1296: 1300,
            1305: 1310,
            1309: 1310,
            1330: 1310,
            1350: 1310,
            1370: 1310,
        }

        for i in range(2):
            try:
                _wavelength = Single(vWavelength)
                if vLane < 0:
                    self._opm.SetWaveLength.Overloads[Single](_wavelength)
                else:
                    _lane = Byte(vLane+1)
                    self._opm.SetWaveLength.Overloads[Byte,Single](_lane,_wavelength)
                time.sleep(2)
            except:
                pass

            if self.GetWavelength(vLane) == vWavelength:
                return

            if self.GetDeviceName().find('FHP2A04'):
                if vWavelength in aWavelengthRemapTable_FHP2A04:
                    vWavelength = aWavelengthRemapTable_FHP2A04[vWavelength]
                else:
                    break
            else:
                if vWavelength in aWavelengthRemapTable:
                    vWavelength = aWavelengthRemapTable[vWavelength]
                else:
                    break

        raise Exception('%s: CH[%d] SetWavelength(%d) Failed!' % (self.device_key,vLane,vWavelength))

    def GetWavelength(self, vLane=-1):
        'OPM Get Wavelength (nm)'

        if vLane < 0:
            vLane = self.channel

        if vLane < 0:
            try:
                _wavelength = self._opm.GetWaveLength()
            except:
                _wavelength = self.vWavelength
        else:
            try:
                _lane       = Byte(vLane+1)
                _wavelength = self._opm.GetWaveLength.Overloads[Byte](_lane)
            except:
                raise Exception('%s: CH[%d] GetWavelength Failed!' % (self.device_key,vLane))

        return int(_wavelength)

    def GetPower(self, vLane=-1, vWavelength=-1, waitStable=False):
        'OPM Get Power (dBm)'

        # self.SetWavelength(vWavelength, vLane)

        aOpmBuf = [100.0 for i in range(5)]
        for i in range(5000//100):   # for i in range(2000//200):
            time.sleep(0.1)
            vOPM = self.getPower(vLane, waitStable)
            for j in range(len(aOpmBuf)-1):
                aOpmBuf[j] = aOpmBuf[j+1]
            aOpmBuf[len(aOpmBuf)-1] = vOPM
            if abs(max(aOpmBuf)-min(aOpmBuf)) <= self.tolerance:
                # OPM stable
                vPower = statistics.mean(aOpmBuf)
                break
        else:
            # time.sleep(0.5)
            for i in range(5):
                time.sleep(0.1)
                aOpmBuf[i] = self.getPower(vLane, waitStable)
            vPower = statistics.mean(aOpmBuf)

        # make sure will not return Inf/NaN
        if math.isinf(vPower) or math.isnan(vPower):
            return -99.99

        return vPower + self._powerOffset
