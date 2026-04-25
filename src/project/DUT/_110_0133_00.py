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

import time
import math
from common.converter import *
from common.utility   import *
from device.cdr.gn2104s import GN2104S as _CDR
from dut.qsfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._200g import BER as _BER
from plugin.rssi import RSSI as _RSSI
from plugin.los import LOS as _LOS

from instrument.voa.voa2 import *
from instrument.opm.opm2 import *


class PROJECT_CMD(_RDI_CMD,_CDR,_BER,_RSSI,_LOS):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr=0x0A0, sName='2CH-QSFP28')
        _CDR.preloop(self)
        _BER.preloop(self,
                     vLineLaneBitmap=0x0F, vHostLaneBitmap=0x0F,
                     vDutMaxReadyTime=3,  vEdMaxReadyTime=3,
                     vBathtubCurve=[(-21.4,1E-12), (-21.4,1E-5)],
                     sName='2CH-QSFP28')
        _RSSI.preloop(self, sName='2CH-QSFP28')
        _LOS.preloop(self, sName='2CH-QSFP28')

    def adc2Temp(self, vADC):
        vTemp=vADC*1.0/(2**14)*3.3
        vTemperature=10.0/(vTemp*2.0/2.5-1+10.0/6.8)-2.0
        vTemperature=(3980/(3980/(273.15+25)+math.log(vTemperature/10))-273.15)

        return vTemperature

    def adc2Current(self, vADC):
        vTemp=vADC*1.0/(2**14)*3.3
        vCurrent=(vTemp-1.25)/0.525

        return vCurrent

    def adc2Voltage(self, vADC):
        vTemp=vADC*1.0/(2**14)*3.3
        vVoltage=(vTemp-1.25)/0.25

        return vVoltage

    def adc2SoaBIAS(self, vADC):
        return vADC*1.0/(2**15)*2.5/20*1000

    def adc2Rxpwr(self, vADC):
        return 10*math.log(vADC*1.0/(2**14)*3.3/0.7)

    def do_osa_m(self, args):
        'osa_m --- Monitor OSA Status'

        aEnableState = ('DISABLED','ENABLED')
        aLockState   = ('NOT-LOCKED','LOCKED')
        aLosState    = ('---','LOS')
        aRosaState   = ('INIT','Diag-Mode','LOP-Init','LOP','PID-Init','PID')

        bTosaTempLock= self.CFG_GET('ENV_STAT_TosaTEMP_Lock')
        bSoaTempLock = self.CFG_GET('ROSA_STAT_RxsoaTEMP_Lock')
        bPidLock     = self.CFG_GET('ROSA_STAT_PID_Lock')
        vMinRssiLane = self.CFG_GET('ROSA_DEBUG_MinRssiLane')

        self.Printf('\n')
        self.Printf('========================\n', bHighlight='cyan')
        self.Printf('=         TOSA         =\n', bHighlight='cyan')
        self.Printf('========================\n', bHighlight='cyan')

        self.Printf(' TOSA Temperature: ')
        self.Printf('%.3fC\n' % self.adc2Temp(self.CFG_GET('DDM_ADC_TosaTEMP')), bHighlight=('RED','GREEN')[bTosaTempLock])

        vVoltage = self.adc2Voltage(ListToUint(self._rdi_I2CM.Read(0xA0,0x14,2)))
        vCurrent = self.adc2Current(ListToUint(self._rdi_I2CM.Read(0xA0,0x1C,2)))
        vPower   = vVoltage*vCurrent
        self.Printf(' TOSA TEC        : %.3fV*%.3fA=%.3fW \n' % (vVoltage,vCurrent,vPower))

        self.Printf('\n')
        self.Printf('========================\n', bHighlight='cyan')
        self.Printf('=         ROSA         =\n', bHighlight='cyan')
        self.Printf('========================\n', bHighlight='cyan')

        self.Printf('GLOBAL:\n')
        self.Printf(' Work Mode       : %s-Mode\n' % ('DIAG','PID')[self.CFG_GET('ROSA_CTRL_Work_Mode')])
        self.Printf(' VOA State       : %s\n' % aEnableState[self.CFG_GET('ROSA_CTRL_RXVOA_Enable')])
        self.Printf(' SOA State       : %s\n' % aEnableState[self.CFG_GET('ROSA_CTRL_RXSOA_Enable')])
        self.Printf(' State Machine   : %s\n' % aRosaState[self.CFG_GET('ROSA_DEBUG_StateMachine')])
        self.Printf(' SOA Temperature : ')
        self.Printf('%.3fC\n' % self.adc2Temp(self.CFG_GET('DDM_ADC_RxsoaTEMP')), bHighlight=('RED','GREEN')[bSoaTempLock])

        vVoltage = self.adc2Voltage(ListToUint(self._rdi_I2CM.Read(0xA0,0x18,2)))
        vCurrent = self.adc2Current(ListToUint(self._rdi_I2CM.Read(0xA0,0x1A,2)))
        vPower   = vVoltage*vCurrent
        self.Printf(' SOA TEC         : %.3fV*%.3fA=%.3fW \n' % (vVoltage,vCurrent,vPower))

        self.Printf(' VOA VCC         :              VDAC[%.4X], MAX[%.4X], MIN[%.4X]\n' %
                    (self.CFG_GET('ROSA_DAC_RxvoaVCC'),
                     self.CFG_GET('ROSA_DAC_RxvoaVCC_Max'),
                     self.CFG_GET('ROSA_DAC_RxvoaVCC_Min')))
        self.Printf(' SOA BIAS        : %.2fmA     VDAC[%.4X], MAX[%.4X], MIN[%.4X]\n' %
                    (self.adc2SoaBIAS(self.CFG_GET('DDM_ADC_RxsoaBIAS')),
                     self.CFG_GET('ROSA_DAC_RxsoaBIAS'),
                     self.CFG_GET('ROSA_DAC_RxsoaBIAS_Max'),
                     self.CFG_GET('ROSA_DAC_RxsoaBIAS_Min')))
        self.Printf(' PID State       : ')
        self.Printf(aLockState[bPidLock]+'\n', bHighlight=('RED','GREEN')[bPidLock])

        self.Printf('\n')
        self.Printf('           Threshold        PID                               \n', bHighlight='cyan')
        self.Printf(' Lane    LOP/LOSA/LOSD    SetPoint    RSSI     RXPWR      LOS \n', bHighlight='cyan')
        self.Printf(' ----  ----------------  ----------  ------  ----------  -----\n', bHighlight='cyan')
        for vLane in range(4):
            bLos = self.CFG_GET('ROSA_STAT_LOS_CH%d'%vLane)
            self.Printf('  %2d   ' % vLane)
            self.Printf(' %.4X/%.4X/%.4X   ' %
                        (self.CFG_GET('ROSA_LOP_TH_CH%d'%vLane),
                         self.CFG_GET('ROSA_LOSA_TH_CH%d'%vLane),
                         self.CFG_GET('ROSA_LOSD_TH_CH%d'%vLane)))
            self.Printf('   %.4X      ' % self.CFG_GET('ROSA_PID_SetPoint_CH%d'%vLane))
            self.Printf('%.4X' % self.CFG_GET('DDM_ADC_RXPWR_CH%d'%vLane), bHighlight=('NORMAL','GREEN')[vLane==vMinRssiLane])
            self.Printf('   %6.2fdBm' % self.adc2Rxpwr(self.CFG_GET('DDM_ADC_RXPWR_CH%d'%vLane)))
            self.Printf('    ')
            self.Printf('%s' % aLosState[bLos], bHighlight=('NORMAL','RED')[bLos])
            self.Printf('\n')

    def do_voa_s(self, args):
        'voa_s <VDAC_RxsoaBias> --- Scan for VOA, under specific RxsoaBIAS current'

        # argument check
        try:
            if len(args) == 1:
                vSoaBIAS = ToInt(args[0])
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        self._i2cm.SetWriteDelay(200)

        self.Printf('Set ROSA to diag-mode ............ ')
        self.CFG_SET('ROSA_CTRL_Work_Mode', 0)
        self.Printf('Done.\n')

        self.Printf('Set VDAC_RxsoaBIAS ............... ')
        self.CFG_SET('ROSA_DAC_RxsoaBIAS', vSoaBIAS)
        self.Printf('Done.\n')

        self.Printf('Open VOA Voltage Limitation ...... ')
        self.CFG_SET('ROSA_DAC_RxvoaVCC_Max', 0x0FFF)
        self.CFG_SET('ROSA_DAC_RxvoaVCC_Min', 0x0000)
        self.Printf('Done.\n')

        self._i2cm.SetWriteDelay(0)

        self.Printf('\n')
        self.Printf(' VDAC  RSSI0   RSSI1   RSSI2   RSSI3   \n')
        self.Printf(' ----  ------  ------  ------  ------  \n')
        for vVDAC in range(0x0000,0x1000,0x20):
            # set VDAC_VOA
            self.Printf(' %.4X  ' % vVDAC)
            self.CFG_SET('ROSA_DAC_RxvoaVCC', vVDAC)

            # wait for DUT RSSI refreshing
            time.sleep(0.2)

            # read RSSI(RawADC)
            self.Printf(' %.4X   ' % self.CFG_GET('DDM_ADC_RXPWR_CH0'))
            self.Printf(' %.4X   ' % self.CFG_GET('DDM_ADC_RXPWR_CH1'))
            self.Printf(' %.4X   ' % self.CFG_GET('DDM_ADC_RXPWR_CH2'))
            self.Printf(' %.4X   ' % self.CFG_GET('DDM_ADC_RXPWR_CH3'))

            self.Printf('\n')

    def _setOpmPower(self, vLane, vPowerSet, vInitATT=20):
        vATT = vInitATT
        vATT_Delta = -1
        while abs(vATT_Delta)>0.1:
            self._voa.SetAttenuation(vATT)
            vRXPWR = self._opm.GetPower(vLane)
            vATT_Delta = vRXPWR-vPowerSet
            vATT  += vATT_Delta

    def _rssi_SetPidMode(self, bEnable):
        'Enable/Disable PID-Mode'

        self._i2cm.SetWriteDelay(200)
        if bEnable:
            # enable ROSA PID-Mode
            self.CFG_SET('ROSA_DAC_RxvoaVCC',   0x0FFF)
            self.CFG_SET('ROSA_DAC_RxsoaBIAS',  0x0000)
            time.sleep(0.2)  # wait for DUT responding
            self.CFG_SET('ROSA_CTRL_Work_Mode', 1)
            time.sleep(1)    # wait for DUT responding

            # Make sure ROSA is PID-Mode
            if self.CFG_GET('ROSA_DEBUG_StateMachine') not in [0x3,0x5]:
                raise Exception('ROSA is not PID-Mode!')
        else:
            # disable ROSA PID-Mode
            self.CFG_SET('ROSA_CTRL_Work_Mode', 0)
            time.sleep(1)    # wait for DUT responding
            self.CFG_SET('ROSA_DAC_RxvoaVCC',   0x0FFF)
            self.CFG_SET('ROSA_DAC_RxsoaBIAS',  0x0000)
            time.sleep(0.2)  # wait for DUT responding

            # Make sure ROSA is Diag-Mode
            if self.CFG_GET('ROSA_DEBUG_StateMachine') != 0x1:
                raise Exception('ROSA is not Diag-Mode!')
        self._i2cm.SetWriteDelay(0)

    def _rssi_SetLosThreshold(self):
        'Scan LOS Related Threshold'

        self.Printf('Set VOA to maximum attenuation ... ')
        self._voa.SetAttenuation(self._voa.GetMaxAttenuation())
        self.Printf('Done.\n')

        self.Printf('Set VoaVCC to minimum value ...... ')
        self.CFG_SET('ROSA_DAC_RxvoaVCC', self.CFG_GET('ROSA_DAC_RxvoaVCC_Min'))
        self.Printf('Done.\n')

        self.Printf('Set SoaBIAS to maximum value ..... ')
        self.CFG_SET('ROSA_DAC_RxsoaBIAS', self.CFG_GET('ROSA_DAC_RxsoaBIAS_Max'))
        self.Printf('Done.\n')

        self.Printf('Scan LOS Threshold:\n')
        self._LOSA_ATT = []
        self._LOSD_ATT = []
        for vLane in range(self._totalLineLane):
            self.Printf(' -> Lane[%d]:' % vLane)

            self.Printf('  LOSA=')
            self._setOpmPower(vLane, self._LOSA, 20)
            vLOSA_ATT = self._voa.GetAttenuation()
            self._LOSA_ATT.append(vLOSA_ATT)
            vLOSA_TH  = self.CFG_GET('DDM_ADC_RXPWR_CH%d' % vLane)
            self.Printf('%.4X(ATT=%.2fdB)' % (vLOSA_TH,vLOSA_ATT))

            self.Printf('  LOSD=')
            self._setOpmPower(vLane, self._LOSD, 40)
            vLOSD_ATT = self._voa.GetAttenuation()
            self._LOSD_ATT.append(vLOSD_ATT)
            vLOSD_TH  = self.CFG_GET('DDM_ADC_RXPWR_CH%d' % vLane)
            self.Printf('%.4X(ATT=%.2fdB)' % (vLOSD_TH,vLOSD_ATT))

            # save threshold
            self._i2cm.SetWriteDelay(200)
            self.CFG_SET('ROSA_LOSA_TH_CH%d'%vLane, vLOSA_TH)
            self.CFG_SET('ROSA_LOSD_TH_CH%d'%vLane, vLOSD_TH)
            self._i2cm.SetWriteDelay(0)

            self.Printf('\n')

    def _rssi_SetLopThreshold(self):
        'Scan LOP Related Threshold'

        self.Printf('Set VOA to maximum attenuation ..... ')
        self._voa.SetAttenuation(self._voa.GetMaxAttenuation())
        self.Printf('Done.\n')

        self.Printf('Set VoaVCC to pre-defined value .... ')
        self.CFG_SET('ROSA_DAC_RxvoaVCC', self.CFG_GET('ROSA_DAC_RxvoaVCC_LOP'))
        self.Printf('Done.\n')

        self.Printf('Set SoaBIAS to pre-defined value ... ')
        self.CFG_SET('ROSA_DAC_RxsoaBIAS', self.CFG_GET('ROSA_DAC_RxsoaBIAS_LOP'))
        self.Printf('Done.\n')

        self.Printf('Scan LOP Threshold:\n')
        for vLane in range(self._totalLineLane):
            self.Printf(' -> Lane[%d]:' % vLane)

            self.Printf('  LOP=')
            self._setOpmPower(vLane, self._LOP, 20)
            vLOP_TH = self.CFG_GET('DDM_ADC_RXPWR_CH%d' % vLane)
            self.Printf('%.4X' % vLOP_TH)

            # save threshold
            self._i2cm.SetWriteDelay(200)
            self.CFG_SET('ROSA_LOP_TH_CH%d'%vLane, vLOP_TH)
            self._i2cm.SetWriteDelay(0)

            self.Printf('\n')

    def _rssi_ScanSoaBIAS(self, vAttList, vSoaBIAS_Target):
        aATT = []
        vDDM_Point = 0
        vATT_Point = 0
        self.Printf('\t                 SoaBIAS        VoaVCC  \n', bHighlight='cyan')
        self.Printf('\t   ATT          DDM/ADC/VDAC     VDAC   \n', bHighlight='cyan')
        self.Printf('\t -------  -------------------  -------- \n', bHighlight='cyan')
        for vATT in vAttList:
            # ATT
            self.Printf('\t %5.2fdB  ' % vATT)
            self._voa.SetAttenuation(vATT)
            aATT.append(vATT)

            # wait for PID locked
            time.sleep(0.5)
            while self.CFG_GET('ROSA_STAT_PID_Lock') == 0:
                time.sleep(0.1)

            # SoaBIAS
            vSoaBIAS_ADC  = self.CFG_GET('DDM_ADC_RxsoaBIAS')
            vSoaBIAS_DDM  = self.adc2SoaBIAS(vSoaBIAS_ADC)
            vSoaBIAS_VDAC = self.CFG_GET('ROSA_DAC_RxsoaBIAS')
            self.Printf('%6.2fmA/%.4X/%.4X   ' % (vSoaBIAS_DDM,vSoaBIAS_ADC,vSoaBIAS_VDAC))

            # VoaVCC
            vVoaVCC_VDAC  = self.CFG_GET('ROSA_DAC_RxvoaVCC')
            self.Printf('  %.4X  ' % vVoaVCC_VDAC)

            self.Printf('\n')

            if vSoaBIAS_VDAC == vSoaBIAS_Target:
                return vATT

        raise Exception('Scan SoaBIAS Point Failed!')

    def _rssi_ScanATT(self, vAttList):
        vDict = {}
        self.Printf('\t                  SoaBIAS      VoaVCC             CH0                     CH1                     CH2                     CH3         \n', bHighlight='cyan')
        self.Printf('\t   ATT          DDM/ADC/VDAC    VDAC       RXPWR/DDM/RSSI/LOS      RXPWR/DDM/RSSI/LOS      RXPWR/DDM/RSSI/LOS      RXPWR/DDM/RSSI/LOS \n', bHighlight='cyan')
        self.Printf('\t--------- ------------------- -------- ----------------------- ----------------------- ----------------------- -----------------------\n', bHighlight='cyan')
        for vATT in vAttList:
            # ATT
            self.Printf('\t %5.2fdB  ' % vATT)
            self._voa.SetAttenuation(vATT)

            # wait for PID locked
            time.sleep(0.5)
            while self.CFG_GET('ROSA_STAT_PID_Lock') == 0:
                time.sleep(0.1)

            # get minimum RSSI lane
            vMinRssiLane = self.CFG_GET('ROSA_DEBUG_MinRssiLane')

            # SoaBIAS
            vSoaBIAS_ADC  = self.CFG_GET('DDM_ADC_RxsoaBIAS')
            vSoaBIAS_DDM  = self.adc2SoaBIAS(vSoaBIAS_ADC)
            vSoaBIAS_VDAC = self.CFG_GET('ROSA_DAC_RxsoaBIAS')
            self.Printf('%6.2fmA/%.4X/%.4X  ' % (vSoaBIAS_DDM,vSoaBIAS_ADC,vSoaBIAS_VDAC))

            # VoaVCC
            vVoaVCC_VDAC  = self.CFG_GET('ROSA_DAC_RxvoaVCC')
            self.Printf('  %.4X  ' % vVoaVCC_VDAC)

            aRXPWR = []
            aRSSI  = []
            for vLane in range(self._totalLineLane):
                # OPM_RXPWR
                vOPM   = self._opm.GetPower(vLane)
                vRXPWR = int(round(dBm2mW(vOPM)*10000,0))
                self.Printf(' %6.2fdBm/%.4X/' % (vOPM,vRXPWR))
                aRXPWR.append(vRXPWR)

                # RSSI/RXLOS
                self.SwitchPage(0xC0)
                vRSSI = self.CFG_GET('DDM_ADC_RXPWR_CH%d' % vLane)
                bLOS  = self.CFG_GET('ROSA_STAT_LOS_CH%d' % vLane)
                if vLane == vMinRssiLane:
                    self.Printf('%.4X' % vRSSI, bHighlight='GREEN')
                else:
                    self.Printf('%.4X' % vRSSI)
                self.Printf('/%s' % ('---','LOS')[bLOS])
                aRSSI.append(vRSSI)

                if bLOS:
                    self.Printf('\n')
                    return vDict

            # record this attenuation result, for later usage
            vDict[vATT] = (vSoaBIAS_VDAC, vVoaVCC_VDAC, aRXPWR, aRSSI)

            self.Printf('\n')

        return vDict

    def _rssi_WriteLUT(self, vDictLinear_VoaVCC, vDictLinear_SoaBIAS, vDictLimitMax):
        self._i2cm.SetWriteDelay(200)
        for vLane in range(self._totalLineLane):
            self.Printf(' Lane[%d]:\n' % vLane)

            self.Printf('  -> Write RXPWR VoaVCC Linear Page ...... ')
            aLUT = [0x00 for i in range(0x80)]
            vLoop = 0
            vDictLinear_VoaVCC = {k: vDictLinear_VoaVCC[k] for k in sorted(vDictLinear_VoaVCC, reverse=True)}
            for vATT in vDictLinear_VoaVCC:
                (vSoaBIAS_VDAC, vVoaVCC_VDAC, aRXPWR, aRSSI) = vDictLinear_VoaVCC[vATT]
                aLUT[vLoop+0] = (vVoaVCC_VDAC  >>8)&0xFF
                aLUT[vLoop+1] = (vVoaVCC_VDAC  >>0)&0xFF
                aLUT[vLoop+2] = (aRXPWR[vLane] >>8)&0xFF
                aLUT[vLoop+3] = (aRXPWR[vLane] >>0)&0xFF
                aLUT[vLoop+4] = (aRSSI[vLane]  >>8)&0xFF
                aLUT[vLoop+5] = (aRSSI[vLane]  >>0)&0xFF
                vLoop += 6
            self.CFG_SET('LUT_Calibrate_RXPWR_VOA_Linear_CH%d'%vLane, aLUT)
            self.Printf('Done.\n')

            self.Printf('  -> Write RXPWR SoaBIAS Linear Page ..... ')
            aLUT = [0x00 for i in range(0x80)]
            vLoop = 0
            for vATT in vDictLinear_SoaBIAS:
                (vSoaBIAS_VDAC, vVoaVCC_VDAC, aRXPWR, aRSSI) = vDictLinear_SoaBIAS[vATT]
                aLUT[vLoop+0] = (vSoaBIAS_VDAC >>8)&0xFF
                aLUT[vLoop+1] = (vSoaBIAS_VDAC >>0)&0xFF
                aLUT[vLoop+2] = (aRXPWR[vLane] >>8)&0xFF
                aLUT[vLoop+3] = (aRXPWR[vLane] >>0)&0xFF
                aLUT[vLoop+4] = (aRSSI[vLane]  >>8)&0xFF
                aLUT[vLoop+5] = (aRSSI[vLane]  >>0)&0xFF
                vLoop += 6
            self.CFG_SET('LUT_Calibrate_RXPWR_SOA_Linear_CH%d'%vLane, aLUT)
            self.Printf('Done.\n')

            self.Printf('  -> Write RXPWR SoaBIAS MaxLimit Page ... ')
            aLUT = [0x00 for i in range(0x80)]
            vLoop = 0
            vDictLimitMax = {k: vDictLimitMax[k] for k in sorted(vDictLimitMax, reverse=True)}
            for vATT in vDictLimitMax:
                (vSoaBIAS_VDAC, vVoaVCC_VDAC, aRXPWR, aRSSI) = vDictLimitMax[vATT]
                aLUT[vLoop+0] = (aRSSI[vLane]  >>8)&0xFF
                aLUT[vLoop+1] = (aRSSI[vLane]  >>0)&0xFF
                aLUT[vLoop+2] = (aRXPWR[vLane] >>8)&0xFF
                aLUT[vLoop+3] = (aRXPWR[vLane] >>0)&0xFF
                vLoop += 4
            self.CFG_SET('LUT_Calibrate_RXPWR_SOA_MaxLimit_CH%d'%vLane, aLUT)
            self.Printf('Done.\n')
        self._i2cm.SetWriteDelay(0)

    def _rssi_SetRxpwrLUT(self):
        'Set RXPWR Related LUT'

        self.Printf('Set ROSA to PID-Mode .................... ')
        self._rssi_SetPidMode(True)
        self.Printf('Done.\n')

        vSoaBIAS_VDAC_Min = self.CFG_GET('ROSA_DAC_RxsoaBIAS_Min')
        vSoaBIAS_VDAC_Max = self.CFG_GET('ROSA_DAC_RxsoaBIAS_Max')

        self.Printf('Scanning for SoaBIAS Minimum Point: \n')
        vAttList = GetList(20.0, 5.0, 0.1)
        vSoaBIAS_ATT_Min = self._rssi_ScanSoaBIAS(vAttList, vSoaBIAS_VDAC_Min)
        self.Printf(' -> Min-Point: VDAC[%.4X]  ATT[%5.2fdB]\n' % (vSoaBIAS_VDAC_Min,vSoaBIAS_ATT_Min), bHighlight='green')

        self.Printf('Scanning for SoaBIAS Maximum Point: \n')
        vAttList = GetList(10.0, 25.0, 0.1)
        vSoaBIAS_ATT_Max = self._rssi_ScanSoaBIAS(vAttList, vSoaBIAS_VDAC_Max)
        self.Printf(' -> Max-Point: VDAC[%.4X]  ATT[%5.2fdB]\n' % (vSoaBIAS_VDAC_Max,vSoaBIAS_ATT_Max), bHighlight='green')

        self.Printf('Set ROSA to PID-Mode .................... ')
        self._rssi_SetPidMode(True)
        self.Printf('Done.\n')

        self.Printf('Scanning for VoaVCC Linear Range: \n')
        vAttList = GetList(0.0, vSoaBIAS_ATT_Min, vNumPoint=21)
        vDictLinear_VoaVCC = self._rssi_ScanATT(vAttList)

        self.Printf('Scanning for SoaBIAS Linear Range: \n')
        vAttList = GetList(vSoaBIAS_ATT_Min, vSoaBIAS_ATT_Max, vNumPoint=21)
        vDictLinear_SoaBIAS = self._rssi_ScanATT(vAttList)

        self.Printf('Set ROSA to Diag-Mode ................... ')
        self._rssi_SetPidMode(False)
        self.Printf('Done.\n')

        self.Printf('Set VoaVCC to Minimum Value ............. ')
        self.CFG_SET('ROSA_DAC_RxvoaVCC',  self.CFG_GET('ROSA_DAC_RxvoaVCC_Min'))
        self.Printf('Done.\n')

        self.Printf('Set SoaBIAS to Maximum Value ............ ')
        self.CFG_SET('ROSA_DAC_RxsoaBIAS', self.CFG_GET('ROSA_DAC_RxsoaBIAS_Max'))
        self.Printf('Done.\n')

        self.Printf('Scanning for SoaBIAS MaxLimit Range: \n')
        vAttList = GetList(vSoaBIAS_ATT_Max-0.5, max(self._LOSA_ATT)+0.2, vNumPoint=32)
        vDictLimitMax = self._rssi_ScanATT(vAttList)

        self.Printf('Write RxPower Calibration LUT: \n')
        self._rssi_WriteLUT(vDictLinear_VoaVCC, vDictLinear_SoaBIAS, vDictLimitMax)

        self.Printf('Set ROSA to PID-Mode .................... ')
        self._rssi_SetPidMode(True)
        self.Printf('Done.\n')

    def do_RSSI_Cal(self, args):
        'RSSI_Cal --- RSSI Calibration'

        # argument check
        try:
            if len(args) != 0:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        vWavelength = 1310

        # user input
        while True:
            try:
                self.Printf('========================================================\n', bHighlight='cyan')
                self.Printf('         RSSI Calibrate Parameter Configuration         \n', bHighlight='cyan')
                self.Printf('========================================================\n', bHighlight='cyan')
                vOpmOffset = float(self.ReadLine(' OPM Offset       (dBm) : '))
                self._LOSA = float(self.ReadLine(' LOSA Threshold   (dBm) : '))
                self._LOSD = float(self.ReadLine(' LOSD Threshold   (dBm) : '))
                self._LOP  = float(self.ReadLine(' LOP  Threshold   (dBm) : '))
                break
            except:
               pass

        # start log recording
        self.LogStart('rssi_cal_')

        self.Printf('\n')
        self.Printf('RSSI Calibrate Parameters:\n')
        self.Printf(' OPM Offset              : %5.2f (dBm)\n' % vOpmOffset)
        self.Printf(' LOSA Threshold          : %5.2f (dBm)\n' % self._LOSA)
        self.Printf(' LOSD Threshold          : %5.2f (dBm)\n' % self._LOSD)
        self.Printf(' LOP  Threshold          : %5.2f (dBm)\n' % self._LOP)
        self.Printf('\n')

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


        self.Printf('=================================================================\n', bHighlight='cyan')
        self.Printf('=                              Pre-Init                         =\n', bHighlight='cyan')
        self.Printf('=================================================================\n', bHighlight='cyan')

        self.Printf('Init VOA ................................ ')
        self._voa = VOA2(self._instrument, sType='VOA')
        self.Printf('Done.\n')
        self.Printf(' -> Set VOA Wavelength[%dnm] ... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Init OPM ................................ ')
        self._opm = OPM2(self._instrument, sType='OPM-7100', vPowerOffset=vOpmOffset)
        self.Printf('Done.\n')

        # connect RDI
        self._rdi.Connect()

        self.Printf('Wait DUT Ready .......................... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')

        self.Printf('Set ROSA to Diag-Mode ................... ')
        self._rssi_SetPidMode(False)
        self.Printf('Done.\n')

        self.Printf('Reset ROSA Related Parameters ........... ')
        self._i2cm.SetWriteDelay(200)
        self.CFG_SET('ROSA_LOP_TH_CH0',                0x0000)
        self.CFG_SET('ROSA_LOP_TH_CH1',                0x0000)
        self.CFG_SET('ROSA_LOP_TH_CH2',                0x0000)
        self.CFG_SET('ROSA_LOP_TH_CH3',                0x0000)
        self.CFG_SET('ROSA_LOSA_TH_CH0',               0x0000)
        self.CFG_SET('ROSA_LOSA_TH_CH1',               0x0000)
        self.CFG_SET('ROSA_LOSA_TH_CH2',               0x0000)
        self.CFG_SET('ROSA_LOSA_TH_CH3',               0x0000)
        self.CFG_SET('ROSA_LOSD_TH_CH0',               0x0000)
        self.CFG_SET('ROSA_LOSD_TH_CH1',               0x0000)
        self.CFG_SET('ROSA_LOSD_TH_CH2',               0x0000)
        self.CFG_SET('ROSA_LOSD_TH_CH3',               0x0000)
        self.CFG_SET('LUT_Calibrate_RXPWR_VOA_Offset', [10000]*0x80)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

        self.Printf('Reboot DUT .............................. ')
        self.Reboot()
        time.sleep(2)
        self.Printf('Done.\n')

        self.Printf('Wait DUT Ready .......................... ')
        for vTime in range(0,60000,100):
            if self.GetStateMachine() == 'Ready':
                break
            time.sleep(0.1)
        else:
            raise Exception('Timeout: DUT is Not Ready-State!')
        self.Printf('Done.\n')

        # connect RDI
        self._rdi.Connect()

        self.Printf('Make sure no-RXLOS for all Lanes ........ ')
        vRXLOSs = self.CFG_GET('ROSA_STAT') & 0xF
        if vRXLOSs != 0:
            raise Exception('Fail. RXLOSs[%X]\n' % vRXLOSs)
        self.Printf('Done.\n')


        # self.Printf('=================================================================\n', bHighlight='cyan')
        # self.Printf('=                 Scan VOA Minimum Attenuation                  =\n', bHighlight='cyan')
        # self.Printf('=================================================================\n', bHighlight='cyan')
        # TBD


        # self.Printf('=================================================================\n', bHighlight='cyan')
        # self.Printf('=            Scan SoaBIAS Value, for best BER Result            =\n', bHighlight='cyan')
        # self.Printf('=================================================================\n', bHighlight='cyan')
        # TBD


        self.Printf('=================================================================\n', bHighlight='cyan')
        self.Printf('=                    Reset RXLOS Threshold                      =\n', bHighlight='cyan')
        self.Printf('=================================================================\n', bHighlight='cyan')
        self._rssi_SetLosThreshold()
        self._rssi_SetLopThreshold()


        self.Printf('=================================================================\n', bHighlight='cyan')
        self.Printf('=                      RXPWR Calibration                        =\n', bHighlight='cyan')
        self.Printf('=================================================================\n', bHighlight='cyan')
        self._rssi_SetRxpwrLUT()


        self.Printf('===================\n', bHighlight='cyan')
        self.Printf('=      DONE       =\n', bHighlight='cyan')
        self.Printf('===================\n', bHighlight='cyan')


        # end log recording
        self.LogEnd()
