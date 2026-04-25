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
 *    Plugin library: RSSI Accuracy Scanning.
 * HISTORY:
 *   2019.01.21        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import collections
from common.converter import *
from common.utility   import *

from instrument.voa.voa2 import *
from instrument.opm.opm  import *
from instrument.opm.opm2 import *


class RSSI(object):
    def preloop(self, sName='RSSI'):
        self._name = sName

    def do_RSSI_Scan(self, args):
        'RSSI_Scan --- Scan RSSI Accuracy'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('          RSSI Scan Parameter Configuration             \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('DUT Parameters:\n')
                vDutRXPWR_Offset = float(self.ReadLine(' DDM RXPWR Offset (dBm) : '))

                self.Printf('RSSI Scan Parameters:\n')
                vAttStart = float(self.ReadLine(' VOA Attenuation Start (dB) : '))
                vAttStop  = float(self.ReadLine(' VOA Attenuation Stop  (dB) : '))
                vAttStep  = float(self.ReadLine(' VOA Attenuation Step  (dB) : '))
                if (vAttStart < 0) or (vAttStop < 0):
                    raise Exception()
                if (vAttStop >= vAttStart) and (vAttStep <= 0):
                    raise Exception()
                if (vAttStart >= vAttStop) and (vAttStep >= 0):
                    raise Exception()

                break
            except:
               pass

        self.LogStart(fileNameHead='rssi-scan-')

        self.Printf('\n')
        self.Printf('DUT Parameters:\n')
        self.Printf(' DDM RXPWR Offset        : %5.2f (dBm)\n' % vDutRXPWR_Offset)
        self.Printf('RSSI Scan Parameters:\n')
        self.Printf(' VOA Attenuation (Start) : %5.2f (dB)\n'  % vAttStart)
        self.Printf(' VOA Attenuation (Stop)  : %5.2f (dB)\n'  % vAttStop)
        self.Printf(' VOA Attenuation (Step)  : %5.2f (dB)\n'  % vAttStep)
        self.Printf('\n')

        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('                         Connection (RSSI Scanning)                         \n', bHighlight='cyan')
        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('                                                                            \n', bHighlight='cyan')
        self.Printf('                                                          50%   --------    \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |   \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | DUT-TX | -> | VOA | -> | Spliter | --        --------    \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX |   \n', bHighlight='cyan')
        self.Printf('                                                          50%    -------    \n', bHighlight='cyan')
        self.Printf('                                                                            \n', bHighlight='cyan')
        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, and BERT-PPG is enabled w/ correct rate, \n')
        self.Printf('Then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init OPM ................. ')
        if self._totalLineLane == 1:
            self._opm = OPM('OPM')
        else:
            self._opm = OPM2(self._instrument, sType='OPM')
        self.Printf('Done.\n')

        self.Printf('Init VOA ................. ')
        self._voa = VOA2(self._instrument, sType='VOA')
        self.Printf('Done.\n')

        self.Printf('Wait DUT Ready ........... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('RSSI Scanning:\n')
        self.Printf('   VOA                               RSSI (OPM/DUT/Delta, dBm)                                        \n', bHighlight='cyan')
        self.Printf(' -------   -----------------------------------------------------------------------------------------  \n', bHighlight='cyan')
        self.Printf(' ATT(dB)            CH0                   CH1                   CH2                    CH3            \n', bHighlight='cyan')
        self.Printf(' =======  ====================== ====================== ====================== ====================== \n', bHighlight='cyan')
        for vATT in GetList(vAttStart,vAttStop,vAttStep):
            # set attenuation
            self.Printf('  %5.2f   ' % vATT)
            self._voa.SetAttenuation(vATT)
            time.sleep(1)

            # read OPM power
            aOPM = []
            if self._totalLineLane == 1:
                # single lane, always read the channel (wavelength=1310nm)
                vOPM = self._opm.GetPower(vLane=-1,vWavelength=1310) + vDutRXPWR_Offset
                aOPM.append(vOPM)
            else:
                for vLane in range(self._totalLineLane):
                    time.sleep(0.1)
                    vOPM = self._opm.GetPower(vLane) + vDutRXPWR_Offset
                    aOPM.append(vOPM)

            # read DUT RxPower
            aDUT = self.GetDDM()['RXPWR']

            # display
            for vLane in range(self._totalLineLane):
                self.Printf(' %6.2f/%6.2f/' % (aOPM[vLane], aDUT[vLane]))
                if abs(aOPM[vLane]-aDUT[vLane]) < 1.0:
                    self.Printf('%6.2f' % (aOPM[vLane]-aDUT[vLane]))
                elif abs(aOPM[vLane]-aDUT[vLane]) < 3.0:
                    self.Printf('%6.2f' % (aOPM[vLane]-aDUT[vLane]), bHighlight='lightred|yellow')
                else:
                    self.Printf('%6.2f' % (aOPM[vLane]-aDUT[vLane]), bHighlight='white|lightred')
                self.Printf('  ')

            self.Printf('\n')

        self.Printf('\n')
        self.Printf('================\n', bHighlight='lightgreen')
        self.Printf('      DONE      \n', bHighlight='lightgreen')
        self.Printf('================\n', bHighlight='lightgreen')

        self.LogEnd()

    def do_RSSI_Cal(self, args):
        'RSSI_Cal --- RSSI Calibration'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('        RSSI Calibration Parameter Configuration        \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('DUT Parameters:\n')
                vDutRXPWR_Offset = float(self.ReadLine(' DDM RXPWR Offset (dBm) : '))

                self.Printf('RSSI Calibration Parameters:\n')
                vAttStart = float(self.ReadLine(' VOA Attenuation Start (dB) : '))
                vAttStop  = float(self.ReadLine(' VOA Attenuation Stop  (dB) : '))
                vAttStep  = float(self.ReadLine(' VOA Attenuation Step  (dB) : '))
                if vAttStart < 0:
                    raise Exception()
                if (vAttStop >= vAttStart) and (vAttStep <= 0):
                    raise Exception()
                if (vAttStart >= vAttStop) and (vAttStep >= 0):
                    raise Exception()

                break
            except:
               pass

        self.LogStart(fileNameHead='rssi-cal-')

        self.Printf('\n')
        self.Printf('DUT Parameters:\n')
        self.Printf(' DDM RXPWR Offset        : %5.2f (dBm)\n' % vDutRXPWR_Offset)
        self.Printf('RSSI Calibration Parameters:\n')
        self.Printf(' VOA Attenuation (Start) : %5.2f (dB)\n'  % vAttStart)
        self.Printf(' VOA Attenuation (Stop)  : %5.2f (dB)\n'  % vAttStop)
        self.Printf(' VOA Attenuation (Step)  : %5.2f (dB)\n'  % vAttStep)
        self.Printf('\n')

        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('                       Connection (RSSI Calibration)                        \n', bHighlight='cyan')
        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('                                                                            \n', bHighlight='cyan')
        self.Printf('                                                          50%   --------    \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |   \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | DUT-TX | -> | VOA | -> | Spliter | --        --------    \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX |   \n', bHighlight='cyan')
        self.Printf('                                                          50%    -------    \n', bHighlight='cyan')
        self.Printf('                                                                            \n', bHighlight='cyan')
        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, and BERT-PPG is enabled w/ correct rate, \n')
        self.Printf('Then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init OPM ................. ')
        self._opm = OPM2(self._instrument, sType='OPM')
        self.Printf('Done.\n')

        self.Printf('Init VOA ................. ')
        self._voa = VOA2(self._instrument, sType='VOA')
        self.Printf('Done.\n')

        self.Printf('Wait DUT Ready ........... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('RSSI Calibration:\n')
        self.Printf('   VOA         CH0            CH1            CH2            CH3      \n', bHighlight='cyan')
        self.Printf(' -------   -----------    -----------    -----------    -----------  \n', bHighlight='cyan')
        self.Printf(' ATT(dB)    OPM / ADC      OPM / ADC      OPM / ADC      OPM / ADC   \n', bHighlight='cyan')
        self.Printf(' =======  =============  =============  =============  ============= \n', bHighlight='cyan')
        aRSSI = []
        for vATT in GetList(vAttStart,vAttStop,vAttStep):
            # set attenuation
            self.Printf('  %5.2f   ' % vATT)
            self._voa.SetAttenuation(vATT)
            time.sleep(1)

            # read OPM power
            aOPM = []
            if self._totalLineLane == 1:
                # single lane, always read the channel (wavelength=1310nm)
                vOPM = self._opm.GetPower(vLane=-1,vWavelength=1310) + vDutRXPWR_Offset
                aOPM.append(vOPM)
            else:
                for vLane in range(self._totalLineLane):
                    time.sleep(0.1)
                    vOPM = self._opm.GetPower(vLane) + vDutRXPWR_Offset
                    aOPM.append(vOPM)

            # read DUT raw RSSI ADC
            aADC = self.GetADC()['RXPWR']

            # display
            for vLane in range(self._totalLineLane):
                self.Printf(' %6.2f/%.4X   ' % (aOPM[vLane], aADC[vLane]))

            # record data
            aRSSI.append((aOPM,aADC))

            self.Printf('\n')

        # if attenuation is changed from low to high, reverse the dict,
        #  to make sure the ADC is always increasing.
        if vAttStart < vAttStop:
            aRSSI = aRSSI[::-1]

        self.Printf('\n')
        self.Printf('Generate LUT Contents:\n')
        self.Printf('                  CH0                       CH1                       CH2                       CH3            \n', bHighlight='cyan')
        self.Printf('         ---------------------     ---------------------     ---------------------     ---------------------   \n', bHighlight='cyan')
        self.Printf(' Point   ADC /  Slope / Offset     ADC /  Slope / Offset     ADC /  Slope / Offset     ADC /  Slope / Offset   \n', bHighlight='cyan')
        self.Printf(' =====  ========================  ========================  ========================  ======================== \n', bHighlight='cyan')
        aRXPWR_LUT = [[] for i in range(self._totalLineLane)]
        for i in range(len(aRSSI)-1):
            self.Printf('  %3d   ' % i)

            (aOPM_Prev, aADC_Prev) = aRSSI[i+0]
            (aOPM_Next, aADC_Next) = aRSSI[i+1]

            for vLane in range(self._totalLineLane):
                vOPM_Prev = int(round(dBm2mW(aOPM_Prev[vLane])*10000.0))
                vOPM_Next = int(round(dBm2mW(aOPM_Next[vLane])*10000.0))
                vADC_Prev = aADC_Prev[vLane]
                vADC_Next = aADC_Next[vLane]
                try:
                    vSlope = (vOPM_Next-vOPM_Prev) * 1.0 / (vADC_Next-vADC_Prev)
                except:
                    vSlope = 0.0
                vOffset = vOPM_Next - vSlope * vADC_Next

                if i == len(aRSSI)-2:
                    vADC = 0x7FFF
                else:
                    vADC = vADC_Next
                vSlope  = int(round(vSlope*256.0)) & 0xFFFFFFFF
                vOffset = int(round(vOffset*1.0))  & 0xFFFFFFFF

                self.Printf(' %.4X/%.8X/%.8X   ' % (vADC, vSlope, vOffset))

                try:
                    if self._mdiom:
                        pass

                    # MDIO DUT
                    aBuf = [vADC & 0xFFFF,
                            (vSlope >>16) & 0xFFFF,
                            (vSlope >> 0) & 0xFFFF,
                            (vOffset>>16) & 0xFFFF,
                            (vOffset>> 0) & 0xFFFF]
                except:
                    # I2C DUT
                    aBuf = [(vADC   >> 8) & 0xFF,
                            (vADC   >> 0) & 0xFF,
                            (vSlope >>24) & 0xFF,
                            (vSlope >>16) & 0xFF,
                            (vSlope >> 8) & 0xFF,
                            (vSlope >> 0) & 0xFF,
                            (vOffset>>24) & 0xFF,
                            (vOffset>>16) & 0xFF,
                            (vOffset>> 8) & 0xFF,
                            (vOffset>> 0) & 0xFF]

                aRXPWR_LUT[vLane] += aBuf

            self.Printf('\n')

        self.Printf('\n')
        self.Printf('Writing LUT Contents .... ')
        self.WriteRssiCalData(aRXPWR_LUT)
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('================\n', bHighlight='lightgreen')
        self.Printf('      DONE      \n', bHighlight='lightgreen')
        self.Printf('================\n', bHighlight='lightgreen')

        self.LogEnd()
