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
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys
import time
import math
import collections
from common.converter import *
from common.utility   import *
from common.downloader.efm8xxx import *
from dut.cfp import PROJECT_CMD as _RDI_CMD

from instrument.voa.voa2 import *
from instrument.opm.opm2 import *


class PROJECT_CMD(_RDI_CMD):
    def preloop(self, vTotalHostLane=4, vTotalLineLane=4):
        _RDI_CMD.preloop(self,
                         vTotalHostLane=vTotalHostLane,
                         vTotalLineLane=vTotalLineLane)

    def do_pla_w(self, args):
        '''pla_w <bit> <val> --- PLA Write Bit
        <bit>:
          =1,  TXSOA TEC Enable;    (active high)
          =2,  RXLOS Output Enable; (active high)
          =10, TOSA TEC Enable;     (active high)
          =12, RXSOA TEC Enable;    (active high)
        '''

        # argument check
        try:
            if len(args) == 2:
                vBit  = ToInt(args[0])
                vData = ToInt(args[1])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' PLA Write PLA_IN.%X=%d \n' % (vBit, vData))
        vUdfId    = 0
        aWriteBuf = [vBit, vData]
        vReadLen  = 0
        (bSuccess,aReadBuf) = self._rdi_UDF.UDF(vUdfId, aWriteBuf, vReadLen)

        if bSuccess:
            return self.CMD_RESULT_DONE
        else:
            return self.CMD_RESULT_FAIL

    def _rssi_ScanSoaBIAS(self, vAttStart, vAttEnd, vAttStep, vSoaBIAS_Target):
        aDDM = []
        aATT = []
        vDDM_Point = 0
        vATT_Point = 0
        self.Printf('\t  ATT        SOABIAS/DDM/VDAC \n')
        self.Printf('\t-------   --------------------\n')
        for vATT in [x/100.0 for x in range((int)(vAttStart*100), (int)(vAttEnd*100), (int)(vAttStep*100))]:
            # ATT
            self.Printf('\t %5.2f ' % vATT)
            self._voa.SetAttenuation(vATT)
            aATT.append(vATT)

            # wait for SoaBIAS PID lock
            #time.sleep(0.5)
            #while self._rdi_I2CM.ReadBit(0xA2,0x01,7) == 0:
            #    time.sleep(0.2)

            # SOABIAS (mA/DDM)
            vSoaBIAS_DDM = self.Read(0xA031)
            vSoaBIAS_mA  = vSoaBIAS_DDM * 0.002
            self.Printf('    %6.2fmA/%.4X' % (vSoaBIAS_mA,vSoaBIAS_DDM))
            aDDM.append(vSoaBIAS_DDM)

            # SOABIAS (VDAC)
            buf = self._rdi_I2CM.Read(0xA2,0x10,2)
            vSoaBIAS_VDAC = (buf[0]<<8) | buf[1]
            self.Printf('/%.4X' % vSoaBIAS_VDAC)

            self.Printf('\n')

            if vSoaBIAS_VDAC == vSoaBIAS_Target:
                # find the SoaBIAS point, return the corresponding attenuation & SoaBIAS DDM value;
                # note:
                #  to stabilize the calibrated DDM_RXPWR,
                #  the return SoaBIAS DDM should be optimized to the averaged value of the last two points.
                return (aATT[-1], (aDDM[-2]+aDDM[-1])//2)

        raise Exception('Scan SoaBIAS Point Failed!')

    def _rssi_ScanATT(self, vMaxLane, vAttStart, vAttEnd, vAttStep):
        vDict = collections.OrderedDict()
        self.Printf(' -> range(%.2f,%.2f,%.2f)\n' % (vAttStart,vAttEnd,vAttStep))
        self.Printf('\t                                        CH0                      CH1                     CH2                     CH3          \n')
        self.Printf('\t   ATT      SOABIAS/DDM/VDAC     RXPWR/DDM/RawADC/LOS    RXPWR/DDM/RawADC/LOS    RXPWR/DDM/RawADC/LOS    RXPWR/DDM/RawADC/LOS \n')
        self.Printf('\t--------- -------------------- ----------------------- ----------------------- ----------------------- -----------------------\n')
        for vATT in [x/100.0 for x in range((int)(vAttStart*100), (int)(vAttEnd*100), (int)(vAttStep*100))]:
            # ATT
            self.Printf('\t %5.2fdB ' % vATT)
            self._voa.SetAttenuation(vATT)

            # SOABIAS (mA/DDM)
            vSoaBIAS_DDM = self.Read(0xA031)
            vSoaBIAS_mA  = vSoaBIAS_DDM * 0.002
            self.Printf('  %6.2fmA/%.4X' % (vSoaBIAS_mA,vSoaBIAS_DDM))

            # SOABIAS (VDAC)
            buf = self._rdi_I2CM.Read(0xA2,0x10,2)
            vSoaBIAS_VDAC = (buf[0]<<8) | buf[1]
            self.Printf('/%.4X ' % vSoaBIAS_VDAC)

            aRXPWR  = []
            aRawADC = []
            aLOS    = []
            for vChannel in range(vMaxLane):
                # OPM_RXPWR
                vOPM = self._opm.GetPower(vChannel)
                vRXPWR = int(round(dBm2mW(vOPM)*10000,0))
                self.Printf(' %6.2fdBm/%.4X' % (vOPM,vRXPWR))
                aRXPWR.append(vRXPWR)

                # RXPWR_RawADC/RXLOS
                self.SwitchPage(0xC0)
                vRawADC = self.Read(0x9C+vChannel)
                bLOS    = (self.Read(0xA210+vChannel)>>4)&0x1
                self.Printf('/%.4X/%s' % (vRawADC,('---','LOS')[bLOS]))
                aRawADC.append(vRawADC)
                aLOS.append(bLOS)

                if bLOS:
                    self.Printf('\n')
                    return vDict

            # record this attenuation result, for later usage
            vDict[vATT] = (vSoaBIAS_DDM, vSoaBIAS_VDAC, aRXPWR, aRawADC, aLOS)

            self.Printf('\n')

        return vDict

    def _rssi_WriteLUT(self, vSoaBIAS_DDM_Min, vSoaBIAS_DDM_Max, vDictLimitMin, vDictLinear, vDictLimitMax):
        for vChannel in range(4):
            self.Printf(' Channel[%d]:\n' % vChannel)

            self.Printf('  -> Write RXPWR SoaBIAS Linear Page ... ')
            aLUT = [0x0000 for i in range(0x80)]
            vLoop = 0
            for vATT in vDictLinear.keys():
                (vSoaBIAS_DDM,vSoaBIAS_VDAC,aRXPWR,aRawADC,aLOS) = vDictLinear[vATT]
                aLUT[vLoop+0] = vSoaBIAS_VDAC
                aLUT[vLoop+1] = aRXPWR[vChannel]
                aLUT[vLoop+2] = aRawADC[vChannel]
                vLoop += 3
            self.SwitchPage(0x99+vChannel)
            self.Write(0x80, aLUT, bViaCDB=True)
            self.Printf('Done.\n')

            # self.Printf('  -> Write RXPWR DDM_SoaBIAS Gate: Min[%.4X], Max[%.4X] ... '
            #              % (vSoaBIAS_DDM_Min,vSoaBIAS_DDM_Max))
            # self.SwitchPage(0x99+vChannel)
            # self.Write(0xFE,[vSoaBIAS_DDM_Min,vSoaBIAS_DDM_Max], bViaCDB=True)
            # self.Printf('Done.\n')

            self.Printf('  -> Write RXPWR SoaBIAS Limit (Min.) Page ... ')
            aLUT = [0x0000 for i in range(0x40)]
            vLoop = 0
            vDictLimitMin = collections.OrderedDict(sorted(vDictLimitMin.items(), reverse=True))
            for vATT in vDictLimitMin.keys():
                (vSoaBIAS_DDM,vSoaBIAS_VDAC,aRXPWR,aRawADC,aLOS) = vDictLimitMin[vATT]
                aLUT[vLoop+0] = aRawADC[vChannel]
                aLUT[vLoop+1] = aRXPWR[vChannel]
                vLoop += 2
            self.SwitchPage(0x95+vChannel)
            self.Write(0x80, aLUT, bViaCDB=True)
            self.Printf('Done.\n')

            self.Printf('  -> Write RXPWR SoaBIAS Limit (Max.) Page ... ')
            aLUT = [0x0000 for i in range(0x40)]
            vLoop = 0
            vDictLimitMax = collections.OrderedDict(sorted(vDictLimitMax.items(), reverse=True))
            for vATT in vDictLimitMax.keys():
                (vSoaBIAS_DDM,vSoaBIAS_VDAC,aRXPWR,aRawADC,aLOS) = vDictLimitMax[vATT]
                aLUT[vLoop+0] = aRawADC[vChannel]
                aLUT[vLoop+1] = aRXPWR[vChannel]
                vLoop += 2
            self.SwitchPage(0x95+vChannel)
            self.Write(0xC0, aLUT, bViaCDB=True)
            self.Printf('Done.\n')

    def do_rssi_verify(self, args):
        'rssi_verify --- Verify RSSI'

        vMaxLane = 4

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('          RSSI Verify Parameter Configuration           \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                vAttStart  = float(self.ReadLine(' VOA Attenuation Start (dB) : '))
                vAttStop   = float(self.ReadLine(' VOA Attenuation Stop  (dB) : '))
                vAttStep   = float(self.ReadLine(' VOA Attenuation Step  (dB) : '))
                vOpmOffset = float(self.ReadLine(' OPM Offset           (dBm) : '))
                if (vAttStart < 0) or (vAttStop < 0):
                    raise Exception()
                if (vAttStop >= vAttStart) and (vAttStep <= 0):
                    raise Exception()
                if (vAttStart >= vAttStop) and (vAttStep >= 0):
                    raise Exception()

                break
            except:
               pass

        self.Printf('\n')
        self.Printf('RSSI Verify Parameters:\n')
        self.Printf(' VOA Attenuation (Start) : %5.2f (dB)\n'  % vAttStart)
        self.Printf(' VOA Attenuation (Stop)  : %5.2f (dB)\n'  % vAttStop)
        self.Printf(' VOA Attenuation (Step)  : %5.2f (dB)\n'  % vAttStep)
        self.Printf(' OPM Offset              : %5.2f (dBm)\n' % vOpmOffset)
        self.Printf('\n')

        # re-connect RDI
        self._rdi.Connect()

        # start log recording
        self.LogStart('rssi_verify_')

        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                         Connection (RSSI Verifying)                                     \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('                                                          10%   --------                 \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |                \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | REF-TX | -> | VOA | -> | Spliter | --        --------      ---------  \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX | -> | BERT-ED | \n', bHighlight='cyan')
        self.Printf('                                                          90%    -------      ---------  \n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init VOA ... ')
        self._voa = VOA2(self._instrument)
        self.Printf('Done.\n')
        vWavelength = 1310
        self.Printf(' -> Set VOA Wavelength[%dnm] ... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Init OPM ... ')
        self._opm = OPM2(self._instrument, sType='OPM-7100', vPowerOffset=vOpmOffset)
        self.Printf('Done.\n')

        bFirst    = True
        vAttStep  = (int)(vAttStep*10)
        vAttStart = (int)(vAttStart*10)
        vAttStop  = (int)(vAttStop*10) + vAttStep - 1
        self.Printf('        SOABIAS                  CH0                                  CH1                                  CH2                                  CH3                 \n', bHighlight='cyan')
        self.Printf('      ---------- ------------------------------------ ------------------------------------ ------------------------------------ ------------------------------------\n', bHighlight='cyan')
        self.Printf('  ATT  DDM /VDAC  RXPWR/  DDM /Delta / ADC/RXROSA/LOS  RXPWR/  DDM /Delta / ADC/RXROSA/LOS  RXPWR/  DDM /Delta / ADC/RXROSA/LOS  RXPWR/  DDM /Delta / ADC/RXROSA/LOS\n', bHighlight='cyan')
        self.Printf(' (dB)  (mA)       (dBm)  (dBm) (dBm)       (dBm)       (dBm)  (dBm) (dBm)       (dBm)       (dBm)  (dBm) (dBm)       (dBm)       (dBm)  (dBm) (dBm)       (dBm)     \n', bHighlight='cyan')
        self.Printf(' ==== ========== ==================================== ==================================== ==================================== ====================================\n', bHighlight='cyan')
        for vATT in [x/10.0 for x in range(vAttStart,vAttStop,vAttStep)]:
            # ATT
            self.Printf(' %4.1f' % vATT)
            self._voa.SetAttenuation(vATT)

            # read DDM/status
            vDDM     = self.GetDDM()
            vSTAT_RT = self.GetStatus(False)
            vSTAT_L  = self.GetStatus(True)
            if bFirst:
                vSTAT_L = self.GetStatus(True)
                bFirst  = False

            # SOABIAS (mA)
            vSoaBIAS_mA = vDDM['SoaBIAS']
            self.Printf(' %5.1f' % vSoaBIAS_mA)

            # SOABIAS (VDAC)
            buf = self._rdi_I2CM.Read(0xA2,0x10,2)
            vSoaBIAS_VDAC = (buf[0]<<8) | buf[1]
            self.Printf('/%.4X' % vSoaBIAS_VDAC)

            for vChannel in range(vMaxLane):
                # OPM_RXPWR
                vOPM = self._opm.GetPower(vChannel,vTolerance=0.05)
                self.Printf(' %6.2f' % vOPM)

                # DDM_RXPWR
                vRXPWR = vDDM['RXPWR'][vChannel]
                self.Printf('/%6.2f' % vRXPWR)

                # Delta
                vDelta = (vOPM - vRXPWR)
                self.Printf('/')
                if abs(vDelta) < 1.0:
                    self.Printf('%6.2f' % vDelta)
                elif abs(vDelta) < 2.0:
                    self.Printf('%6.2f' % vDelta, bHighlight='black|lightyellow')
                elif abs(vDelta) < 3.0:
                    self.Printf('%6.2f' % vDelta, bHighlight='white|magenta')
                else:
                    self.Printf('%6.2f' % vDelta, bHighlight='white|lightred')

                # RXPWR_RawADC
                self.SwitchPage(0xC0)
                vRawADC = self.Read(0x9C+vChannel)
                self.Printf('/%.4X' % vRawADC)

                # -10dBm = 0.1mW = (vRawADC*3.3/pow(2,14)/0.7)*1.0
                #  ==>  vRawADC = 0.1*0.7*pow(2,14)/3.3 = 348 = 0x15C

                # RXPWR (ROSA Input, ROSA-PD responsibility is 0.7, ADC vref=+3.3V (14bit))
                self.Printf('/')
                if vRawADC == 0:
                    self.Printf(' -Inf- ', bHighlight='white|lightred')
                else:
                    vRXPWR_ROSA = 10*math.log10((vRawADC*3.3/pow(2,14)/0.7)*1.0)
                    if vRXPWR_ROSA > -10.0:
                        self.Printf('%6.2f' % vRXPWR_ROSA)
                    elif vRXPWR_ROSA > -11.0:
                        self.Printf('%6.2f' % vRXPWR_ROSA, bHighlight='black|lightyellow')
                    elif vRXPWR_ROSA > -12.0:
                        self.Printf('%6.2f' % vRXPWR_ROSA, bHighlight='white|magenta')
                    else:
                        self.Printf('%6.2f' % vRXPWR_ROSA, bHighlight='white|lightred')

                # RXLOS
                self.Printf('/')
                if vSTAT_RT['RXLOS'][vChannel] or vSTAT_L['RXLOS'][vChannel]:
                    self.Printf('LOS', bHighlight='white|lightred')
                else:
                    self.Printf('---')

            # RXLOS (CoCPU2)
            vRXLOS = self._rdi_I2CM.Read(0xA2,0x01)
            self.Printf('  CoCPU2_LOS[%.2X]' % vRXLOS)

            self.Printf('\n')

        # end log recording
        self.LogEnd()

    def do_rssi_cal(self, args):
        'rssi_cal --- Calibrate RSSI'

        vMaxLane = 4

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('         RSSI Calibrate Parameter Configuration         \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                vOpmOffset = float(self.ReadLine(' OPM Offset           (dBm) : '))
                break
            except:
               pass

        self.Printf('\n')
        self.Printf('RSSI Calibrate Parameters:\n')
        self.Printf(' OPM Offset              : %5.2f (dBm)\n' % vOpmOffset)
        self.Printf('\n')

        # re-connect RDI
        self._rdi.Connect()

        # start log recording
        self.LogStart('rssi_cal_')

        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                         Connection (RSSI Calibration)                                   \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('                                                          10%   --------                 \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |                \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | REF-TX | -> | VOA | -> | Spliter | --        --------      ---------  \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX | -> | BERT-ED | \n', bHighlight='cyan')
        self.Printf('                                                          90%    -------      ---------  \n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init VOA ... ')
        self._voa = VOA2(self._instrument)
        self.Printf('Done.\n')
        vWavelength = 1310
        self.Printf(' -> Set VOA Wavelength[%dnm] ... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Init OPM ... ')
        self._opm = OPM2(self._instrument, sType='OPM-7100', vPowerOffset=vOpmOffset)
        self.Printf('Done.\n')

        self.Printf('Get SoaBIAS VDAC maximum/minimum value ... ')
        self.SwitchPage(0x80)
        vSoaBIAS_VDAC_Max = self.Read(0xA3)
        vSoaBIAS_VDAC_Min = self.Read(0xA4)
        self.Printf(' Max[%.4X], Min[%.4X]\n' % (vSoaBIAS_VDAC_Max, vSoaBIAS_VDAC_Min))

        # set PID-Kp to 0xA
        self._rdi_I2CM.Write(0xA2,0x24,[0x0A])


        self.Printf('#################################################################\n', bHighlight='cyan')
        self.Printf('#                    Reset RXLOS Threshold                      #\n', bHighlight='cyan')
        self.Printf('#################################################################\n', bHighlight='cyan')

        self.Printf('Set SoaBIAS to non-PID-Mode ...... ')
        self._rdi_I2CM.WriteBit(0xA2,0x00,0,0)
        self._rdi_I2CM.Write(0xA2,0x10,UintToList(vSoaBIAS_VDAC_Min,16,8))
        self.Printf('Done.\n')

        self.Printf('Set VOA to maximum Attenuation ... ')
        self._voa.SetAttenuation(self._voa.GetMaxAttenuation())
        self.Printf('Done.\n')

        self.Printf('Set SoaBIAS to maximum value ..... ')
        self._rdi_I2CM.Write(0xA2,0x10,UintToList(vSoaBIAS_VDAC_Max,16,8))
        self.Printf('Done.\n')

        self.Printf('Scan LOS Threshold:\n')
        LOSA_TH  = -35.0  # dBm
        LOSD_TH  = -32.0  # dBm
        aLOSA_TH = []
        aLOSD_TH = []
        for vLane in range(vMaxLane):
            self.Printf(' -> Lane[%d]:' % vLane)

            self.Printf('  LOSA=')
            vATT = 20
            vATT_Delta = -1
            while abs(vATT_Delta)>0.1:
                self._voa.SetAttenuation(vATT)
                vRXPWR = self._opm.GetPower(vLane)
                vATT_Delta = vRXPWR-LOSA_TH
                vATT  += vATT_Delta
            vLOSA_TH = ListToUint(self._rdi_I2CM.Read(0xA2,0x64+vLane*2,2))
            aLOSA_TH.append(vLOSA_TH)
            self.Printf('%.4X' % vLOSA_TH)

            self.Printf('  LOSD=')
            vATT = 40
            vATT_Delta = -1
            while abs(vATT_Delta)>0.1:
                self._voa.SetAttenuation(vATT)
                vRXPWR = self._opm.GetPower(vLane)
                vATT_Delta = vRXPWR-LOSD_TH
                vATT  += vATT_Delta
            vLOSD_TH = ListToUint(self._rdi_I2CM.Read(0xA2,0x64+vLane*2,2))
            aLOSD_TH.append(vLOSD_TH)
            self.Printf('%.4X' % vLOSD_TH)

            # Save Threshold
            self.SwitchPage(0x80)
            self.Write(0x94+vLane, [aLOSA_TH[vLane]], bViaCDB=True)
            self.Write(0x98+vLane, [aLOSD_TH[vLane]], bViaCDB=True)
            self._rdi_I2CM.Write(0xA2,0x30+vLane*2,UintToList(aLOSA_TH[vLane],16,8))
            self._rdi_I2CM.Write(0xA2,0x38+vLane*2,UintToList(aLOSD_TH[vLane],16,8))

            self.Printf('\n')

        self.Printf('Set SoaBIAS to PID-Mode ... ')
        self._rdi_I2CM.WriteBit(0xA2,0x00,0,1)
        self.Printf('Done.\n')


        self.Printf('#################################################################\n', bHighlight='cyan')
        self.Printf('#                      RXPWR Calibration                        #\n', bHighlight='cyan')
        self.Printf('#################################################################\n', bHighlight='cyan')

        self.Printf('Set SoaBIAS to PID-Mode ... ')
        self._rdi_I2CM.WriteBit(0xA2,0x00,0,1)
        self.Printf('Done.\n')

        self.Printf('Looking for the SoaBIAS minimum point ...\n')
        vAttStart = 15.00
        vAttEnd   = -0.10
        vAttStep  = -0.10
        (vSoaBIAS_ATT_Min, vSoaBIAS_DDM_Min) = self._rssi_ScanSoaBIAS(vAttStart, vAttEnd, vAttStep, vSoaBIAS_VDAC_Min)
        self.Printf(' -> Min-Point: ATT[%5.2f], DDM[%.4X]\n' % (vSoaBIAS_ATT_Min, vSoaBIAS_DDM_Min))

        self.Printf('Looking for the SoaBIAS maximum point ...\n')
        vAttStart = 20.00
        vAttEnd   = 35.10
        vAttStep  =  0.10
        (vSoaBIAS_ATT_Max, vSoaBIAS_DDM_Max) = self._rssi_ScanSoaBIAS(vAttStart, vAttEnd, vAttStep, vSoaBIAS_VDAC_Max)
        self.Printf(' -> Max-Point: ATT[%5.2f], DDM[%.4X]\n' % (vSoaBIAS_ATT_Max, vSoaBIAS_DDM_Max))

        self.Printf('Set SoaBIAS to Diag-Mode, w/ minimum SoaBIAS value ... ')
        vSoaBIAS_Mode = self._rdi_I2CM.Read(0xA2,0x00)
        self._rdi_I2CM.Write(0xA2,0x00,[vSoaBIAS_Mode&0xFE])
        self._rdi_I2CM.Write(0xA2,0x10,UintToList(vSoaBIAS_VDAC_Min,16,8))
        self.Printf('Done.\n')

        self.Printf('Scan SoaBIAS Limit (Min.) Range ...\n')
        vAttStart = 0.00
        vAttEnd   = vSoaBIAS_ATT_Min+1.00
        vAttStep  = 0.50
        vDictLimitMin = self._rssi_ScanATT(vMaxLane, vAttStart, vAttEnd, vAttStep)

        self.Printf('Set SoaBIAS to PID-Mode ...')
        self._rdi_I2CM.WriteBit(0xA2,0x00,0,1)
        self.Printf('Done.\n')

        self.Printf('Scan SoaBIAS Linear Range ...\n')
        vAttStart = vSoaBIAS_ATT_Min
        vAttEnd   = vSoaBIAS_ATT_Max+0.50
        vAttStep  = 0.50
        vDictLinear = self._rssi_ScanATT(vMaxLane, vAttStart, vAttEnd, vAttStep)

        self.Printf('Set SoaBIAS to Diag-Mode, w/ maximum SoaBIAS value ... ')
        vSoaBIAS_Mode = self._rdi_I2CM.Read(0xA2,0x00)
        self._rdi_I2CM.Write(0xA2,0x00,[vSoaBIAS_Mode&0xFE])
        self._rdi_I2CM.Write(0xA2,0x10,UintToList(vSoaBIAS_VDAC_Max,16,8))
        self.Printf('Done.\n')

        self.Printf('Scan SoaBIAS Limit (Max.) Range ...\n')
        vAttStart = vSoaBIAS_ATT_Max-1.00
        vAttEnd   = 35.50
        vAttStep  =  0.50
        vDictLimitMax = self._rssi_ScanATT(vMaxLane, vAttStart, vAttEnd, vAttStep)

        self.Printf('Write RxPower Calibration LUT ...\n')
        self._rssi_WriteLUT(vSoaBIAS_DDM_Min, vSoaBIAS_DDM_Max, vDictLimitMin, vDictLinear, vDictLimitMax)

        self.Printf('Set SoaBIAS to PID-Mode ...')
        self._rdi_I2CM.Write(0xA2,0x10,UintToList(vSoaBIAS_VDAC_Min,16,8))
        self._rdi_I2CM.WriteBit(0xA2,0x00,0,1)
        self.Printf('Done.\n')

        # end log recording
        self.LogEnd()

    def do_rssi_scan(self, args):
        'rssi_scan --- Scan for RSSI'

        vMaxLane    = 4
        aWavelength = [1296,1300,1305,1309]

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('           RSSI Scan Parameter Configuration            \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                vAttStart  = float(self.ReadLine(' VOA Attenuation Start (dB) : '))
                vAttStop   = float(self.ReadLine(' VOA Attenuation Stop  (dB) : '))
                vAttStep   = float(self.ReadLine(' VOA Attenuation Step  (dB) : '))
                vOpmOffset = float(self.ReadLine(' OPM Offset           (dBm) : '))
                if (vAttStart < 0) or (vAttStop < 0):
                    raise Exception()
                if (vAttStop >= vAttStart) and (vAttStep <= 0):
                    raise Exception()
                if (vAttStart >= vAttStop) and (vAttStep >= 0):
                    raise Exception()

                break
            except:
               pass

        self.Printf('\n')
        self.Printf('RSSI Scan Parameters:\n')
        self.Printf(' VOA Attenuation (Start) : %5.2f (dB)\n'  % vAttStart)
        self.Printf(' VOA Attenuation (Stop)  : %5.2f (dB)\n'  % vAttStop)
        self.Printf(' VOA Attenuation (Step)  : %5.2f (dB)\n'  % vAttStep)
        self.Printf(' OPM Offset              : %5.2f (dBm)\n' % vOpmOffset)
        self.Printf('\n')

        # re-connect RDI
        self._rdi.Connect()

        # start log recording
        self.LogStart('rssi_scan_')

        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                         Connection (RSSI Scanning)                                      \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('                                                          10%   --------                 \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     /---> |   OPM  |                \n', bHighlight='cyan')
        self.Printf(' | BERT-PPG | -> | REF-TX | -> | VOA | -> | Spliter | --        --------      ---------  \n', bHighlight='cyan')
        self.Printf('  ----------      --------      -----      ---------     \---> | DUT-RX | -> | BERT-ED | \n', bHighlight='cyan')
        self.Printf('                                                          90%    -------      ---------  \n', bHighlight='cyan')
        self.Printf('                                                                                         \n', bHighlight='cyan')
        self.Printf('=========================================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: \n')
        self.ReadLine('')

        self.Printf('Init VOA ... ')
        self._voa = VOA2(self._instrument)
        self.Printf('Done.\n')
        vWavelength = 1310
        self.Printf(' -> Set VOA Wavelength[%dnm] ... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Init OPM ... ')
        self._opm = OPM2(self._instrument, vPowerOffset=vOpmOffset)
        self.Printf('Done.\n')
        for vLane in range(vMaxLane):
            vWavelength = aWavelength[vLane]
            self.Printf(' -> Set OPM Lane[%d] Wavelength[%dnm] ... ' % (vLane,vWavelength))
            self._opm.SetWavelength(vWavelength, vLane)
            self.Printf('Done.\n')

        self.Printf('Set SoaBIAS to Diag-Mode ...')
        self._rdi_I2CM.Write(0xA2,0x00,[0x00])
        self.Printf('Done.\n')

        aSoaBIAS_VDAC = collections.OrderedDict([
                        ('30mA' , 0x0193),
                        ('40mA' , 0x021A),
                        ('50mA' , 0x02A0),
                        ('60mA' , 0x0327),
                        ('70mA' , 0x03AE),
                        ('80mA' , 0x0434),
                        ('90mA' , 0x04BB),
                        ('100mA', 0x0541),
                        ('110mA', 0x05C8),
                        ('120mA', 0x064F),
                        ('130mA', 0x06D5),
        ])
        self.Printf('\t                                          CH0           CH1            CH2            CH3      \n')
        self.Printf('\t SoaBIAS   SoaBIAS/VDAC      ATT     RXPWR/RawADC   RXPWR/RawADC   RXPWR/RawADC   RXPWR/RawADC \n')
        self.Printf('\t--------- --------------- --------- -------------- -------------- -------------- --------------\n')
        for (sSoaBIAS,vSoaBIAS_VDAC) in aSoaBIAS_VDAC.items():

            # set SoaBIAS_VDAC
            self._rdi_I2CM.Write(0xA2, 0x10, [(vSoaBIAS_VDAC>>8)&0xFF, (vSoaBIAS_VDAC>>0)&0xFF])

            vAttStep  = (int)(vAttStep*10)
            vAttStart = (int)(vAttStart*10)
            vAttStop  = (int)(vAttStop*10) + vAttStep - 1
            for vATT in [x/10.0 for x in range(vAttStart,vAttStop,vAttStep)]:
                # SoaBIAS (SetPoint)
                self.Printf('\t  %5s   ' % sSoaBIAS)

                # SOABIAS (mA)
                vSoaBIAS_DDM = self.Read(0xA031)
                vSoaBIAS_mA  = vSoaBIAS_DDM * 0.002
                self.Printf(' %6.2fmA' % vSoaBIAS_mA)

                # SOABIAS (VDAC)
                buf = self._rdi_I2CM.Read(0xA2,0x10,2)
                vSoaBIAS_VDAC = (buf[0]<<8) | buf[1]
                self.Printf('/%.4X  ' % vSoaBIAS_VDAC)

                # ATT
                self.Printf(' %5.2fdB ' % vATT)
                self._voa.SetAttenuation(vATT)

                bNext = False
                for vChannel in range(vMaxLane):
                    # OPM_RXPWR
                    vOPM = self._opm.GetPower(vChannel)
                    self.Printf(' %6.2fdBm' % vOPM)

                    # RXPWR_RawADC
                    self.SwitchPage(0xC0)
                    vRawADC = self.Read(0x9C+vChannel)
                    self.Printf('/%.4X' % vRawADC)

                    # +5dBm, ROSA-PD responsibility is 0.7, ADC vref=3.3V (14bit)

                    if vRawADC >= 0x2AEE:
                        bNext = True

                self.Printf('\n')

                if bNext:
                    break

        # end log recording
        self.LogEnd()

    def do_cocpu2_upgrade(self, args):
        'cocpu2_upgrade <fw_path> --- Temporary upgrade FW for CoCPU2 (*.efm8)'

        # argument check
        try:
            if len(args) == 1:
                sFwPath = args[0]
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self.Printf(' Force DUT into Low-Power Mode ... ')
        self.WriteBit(0xA010,0xE,1)
        time.sleep(0.2)
        self.Printf('Done.\n')

        self.Printf(' Load Firmware Image ............. ')
        with open(sFwPath,'rb') as fFw:
            aFwBuf = fFw.read(os.path.getsize(sFwPath))
        self.Printf('Done.\n')

        self.Printf(' Download Firmware Image ......... ')
        smb = SMB(self._rdi_I2CM, 0xA2, bVerbose=True)
        if not smb.Download(aFwBuf):
            self.Printf('Fail.\n')
            return
        self.Printf('Done.\n')

        self.Printf(' Force DUT exit Low-Power Mode ... ')
        self.WriteBit(0xA010,0xE,0)
        time.sleep(0.2)
        self.Printf('Done.\n')
