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
 *    Plugin library: LOS Threshold Scanning.
 * HISTORY:
 *   2019.01.21        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
from common.converter import *
from common.utility   import *

from instrument.voa.voa2 import *
from instrument.opm.opm  import *
from instrument.opm.opm2 import *


class LOS(object):
    def preloop(self, sName='LOS-SCAN'):
        self._name = sName

    def do_LOS(self, args):
        'LOS --- Scan LOS Threshold'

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
                self.Printf('        LOS Threshold Parameter Configuration           \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('DUT Parameters:\n')
                vDutRXPWR_Offset = float(self.ReadLine(' DDM RXPWR Offset (dBm) : '))

                self.Printf('LOS Threshold Scan Parameters:\n')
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

        self.LogStart()

        self.Printf('\n')
        self.Printf('DUT Parameters:\n')
        self.Printf(' DDM RXPWR Offset        : %5.2f (dBm)\n' % vDutRXPWR_Offset)
        self.Printf('LOS Threshold Scan Parameters:\n')
        self.Printf(' VOA Attenuation (Start) : %5.2f (dB)\n'  % vAttStart)
        self.Printf(' VOA Attenuation (Stop)  : %5.2f (dB)\n'  % vAttStop)
        self.Printf(' VOA Attenuation (Step)  : %5.2f (dB)\n'  % vAttStep)
        self.Printf('\n')

        self.Printf('============================================================================\n', bHighlight='cyan')
        self.Printf('                  Connection (LOS Threshold Scanning)                       \n', bHighlight='cyan')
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

        self.Printf('\n')
        self.Printf('Wait DUT Ready ........... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')

        self.Printf('\n')
        self.Printf('LOS Threshold Scanning:\n')
        self.Printf('   VOA              OPM (dBm)         \n', bHighlight='cyan')
        self.Printf(' -------   -------------------------  \n', bHighlight='cyan')
        self.Printf(' ATT(dB)    CH0    CH1    CH2    CH3  \n', bHighlight='cyan')
        self.Printf(' =======  ====== ====== ====== ====== \n', bHighlight='cyan')

        # LOS_A
        aLOS_A = [-1 for vLane in range(self._totalLineLane)]
        for vATT in GetList(vAttStart,vAttStop,vAttStep):
            # set attenuation
            self.Printf('  %5.2f   ' % vATT)
            self._voa.SetAttenuation(vATT)

            # read OPM power
            aRXPWR = []
            if self._totalLineLane == 1:
                # single lane, always read the channel (wavelength=1310nm)
                vOPM = self._opm.GetPower(vLane=-1,vWavelength=1310) + vDutRXPWR_Offset
                aRXPWR.append(vOPM)
            else:
                for vLane in range(self._totalLineLane):
                    vOPM = self._opm.GetPower(vLane) + vDutRXPWR_Offset
                    aRXPWR.append(vOPM)

            # read DUT RXLOS: read twice, to make sure always get the run-time status
            vSTAT = self.GetStatus()
            vSTAT = self.GetStatus()
            aRXLOS = vSTAT['RXLOS']

            # display
            vRXLOSs = 0x00
            for vLane in range(self._totalLineLane):
                bRXLOS = aRXLOS[vLane]
                aColorTable = (False, 'white|lightred')
                self.Printf('%6.2f' % aRXPWR[vLane], bHighlight=aColorTable[bRXLOS])
                self.Printf(' ')

                if bRXLOS and (aLOS_A[vLane] == -1):
                    aLOS_A[vLane] = aRXPWR[vLane]
                vRXLOSs |= (bRXLOS<<vLane)
            self.Printf('   RXLOS[%.2X]' % vRXLOSs)

            self.Printf('\n')
            if vRXLOSs == (1<<self._totalLineLane)-1:
                break

        # LOS_DA
        self.Printf('\n')
        aLOS_DA = [-1 for vLane in range(self._totalLineLane)]
        for vATT in GetList(vATT, vAttStart,vAttStep):
            # set attenuation
            self.Printf('  %5.2f   ' % vATT)
            self._voa.SetAttenuation(vATT)

            # read OPM power
            aRXPWR = []
            if self._totalLineLane == 1:
                # single lane, always read the channel (wavelength=1310nm)
                vOPM = self._opm.GetPower(vLane=-1,vWavelength=1310) + vDutRXPWR_Offset
                aRXPWR.append(vOPM)
            else:
                for vLane in range(self._totalLineLane):
                    vOPM = self._opm.GetPower(vLane) + vDutRXPWR_Offset
                    aRXPWR.append(vOPM)

            # read DUT RXLOS
            aRXLOS = self.GetStatus()['RXLOS']

            # display
            vRXLOSs = 0x00
            for vLane in range(self._totalLineLane):
                bRXLOS = aRXLOS[vLane]
                vRXLOSs |= (bRXLOS<<vLane)
                aColorTable = (False, 'white|lightred')
                self.Printf('%6.2f' % aRXPWR[vLane], bHighlight=aColorTable[bRXLOS])
                self.Printf(' ')

                if (not bRXLOS) and (aLOS_DA[vLane] == -1):
                    aLOS_DA[vLane] = aRXPWR[vLane]
                vRXLOSs |= (bRXLOS<<vLane)
            self.Printf('   RXLOS[%.2X]' % vRXLOSs)

            self.Printf('\n')
            if vRXLOSs == 0x0:
                break

        self.Printf('\n')
        self.Printf('Test Result: (SN: %s)\n' % self.GetVendorSN(), bHighlight='cyan')
        self.Printf(' CH  LOS_A (dBm)  LOS_DA (dBm) \n', bHighlight='cyan')
        self.Printf(' ==  ===========  ============ \n', bHighlight='cyan')
        for vLane in range(self._totalLineLane):
            self.Printf(' %.2d    %6.2f       %6.2f  \n' % (vLane, aLOS_A[vLane], aLOS_DA[vLane]))

        self.Printf('\n')
        self.Printf('================\n', bHighlight='lightgreen')
        self.Printf('      DONE      \n', bHighlight='lightgreen')
        self.Printf('================\n', bHighlight='lightgreen')

        self.LogEnd()
