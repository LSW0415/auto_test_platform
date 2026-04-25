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
 *    Instrument-DCA library related.
 * HISTORY:
 *   2021.12.31        Xin.Liu          Create
******************************************************************************
"""

import clr
import time
from common import converter
import struct

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *
from Genray.Lib.Instrument.Device.DCA import *

# normal eye mask file name (options)
G10_NORMAL_EYE_MASK   = '10GbE_10_3125_May02'
G1_25_NORMAL_EYE_MASK = '01xGbEthernet'


class DCA():
    'DCA Instrument Driver'

    def __init__(self, vInstrument, sName='DCA'):
        'DCA Init Driver'

        # Instrument Key
        self.InstrumentKey = 'DCA'

        try:
            self._dca = DeviceManager.Manager.GetDevice[IDCA](sName)
            self._dca.Initialize()
        except:
            raise Exception('Instrument-DCA Init Failed!')

    def GetDeviceSerialNumber(self):
        'Get DCA device serial number'

        return self._dca.ReadSN()

    def GetCrossing(self):
        'Get DCA eye crossing'

        return self._dca.ReadCrossing()
    
    def GetMaskMargin(self, sMaskName, vWaveformCount=200):        
        'Get DCA Mask Margin'

        return self._dca.ReadMaskMargin(sMaskName, vWaveformCount)

    def GetJitterPP(self):
        'Get DCA JitterPP'

        return self._dca.ReadJitterPP() * pow(10, 12)
    
    def GetJitterRMS(self):
        'Get DCA JitterRMS'

        return self._dca.ReadJitterRMS() * pow(10, 12)

    def GetER(self):
        'Get DCA ER'

        return self._dca.ReadER()
    
    def SaveEyeImage(self, sFilePath, sImageName='ImageName'):
        'Get DCA Eye Image'

        self.sImageDir = open(sFilePath + '\\' + sImageName + '.jpg', 'wb+')

        aImageBuf = self._dca.ReadEyeImage(sImageName)

        for i in range(len(aImageBuf)):
            self.sImageDir.write(struct.pack('=B', aImageBuf[i]))

        self.sImageDir.flush()
        self.sImageDir.close()

        return True
    
    def SetAutoScale(self, vDataRate=10312.5):
        'Set DCA Auto scale'

        vDataRate = vDataRate * pow(10, 6)
        return self._dca.SetAutoScale(vDataRate)

    def SetFilter(self, vDataRate=10312.5):
        'Set DCA Filter'

        vDataRate = vDataRate * pow(10, 6)
        return self._dca.SelectFilter(vDataRate)
    
    def SetWavelength(self, vWavelength):
        'Set DCA wavelength'

        return self._dca.SetWaveLength(vWavelength)
    
    def SetVerticalScale(self, vScale, vOffset):
        'Set Vertical Scale'

        self._dca.SetVerticalScale(vScale, vOffset)
    
    def SetHorizontalScale(self, vScale, vPosition):
        'Set DCA Horizontal Scale'

        self._dca.SetHorizontalScale(vScale, vPosition)
    
    def SetMeasureDisplay(self, vTypeNumber=0):
        'DCA Measure display'

        # measure dispaly type:
        # 0x00 : ER
        # 0x01 : EyeAmplitude
        # 0x02 : ESN
        # 0x03 : Power
        # 0x04 : Crossing
        # 0x05 : JitterPP
        # 0x06 : JitterRMS
        # 0x07 : FallTime
        # 0x08 : RiseTime
        # 0x09 : OverShoot
        # 0x0A : OMA
        # 0x0B : EyeHeigh
        self._dca.ShowMeasToDisPlay(vTypeNumber)
    
    def SetClearDisplay(self):
        'DCA clear display'
        
        return self._dca.ClearDisplay()