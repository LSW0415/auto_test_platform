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
 *   2019.04.30        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import collections
import statistics
from common.converter import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD

from instrument.voa.voa  import *
from instrument.osw.osw2 import *
from instrument.opm.opm  import *
from instrument.opm.opm2 import *
from instrument.osc      import *

VOA_CAL_ATT  = [
    # start stop step
    (60.0, 50.0, 0.2),
    (50.0, 40.0, 0.5),
    (40.0, 10.0, 5.0),
    (10.0,  5.0, 0.5),
    ( 5.0, -0.1, 0.2),
]
VOA_VERIFY_ATT = [
    # start stop step
    (60.0, -0.1, 0.2),
]
VOA_VERIFY_SPEC = [
    # start  stop   alarm_TH   warn_TH
    (-99.9, -55.0,   50.00,     30.00 ),
    (-60.0, -55.0,    1.00,      0.50 ),
    (-55.0, -50.0,    0.30,      0.15 ),
    (-50.0,   0.0,    0.10,      0.05 ),
    (  0.0,  99.9,    0.30,      0.15 ),
]

# maximum 8KB, for each lane
LUT_SIZE_MAX = 8192

# OPM minimum value
OPM_MIN_VAL = -65.0


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='OPM')

        self._aRegADC = [0xC0,0xC2,0xC4,0xC6]
        self._wavelengthTable = {
            'LWDM4-CH0' : 1296,
            'LWDM4-CH1' : 1300,
            'LWDM4-CH2' : 1305,
            'LWDM4-CH3' : 1309,

            'CWDM4-CH0' : 1270,
            'CWDM4-CH1' : 1290,
            'CWDM4-CH2' : 1310,
            'CWDM4-CH3' : 1330,

            'CWDM6-CH0' : 1270,
            'CWDM6-CH1' : 1290,
            'CWDM6-CH2' : 1310,
            'CWDM6-CH3' : 1330,
            'CWDM6-CH4' : 1350,
            'CWDM6-CH5' : 1370,
        }

    def do_init(self, args):
        'init --- Init for VOA'

        # do basic configuration
        self.initBasicConfig()

        self.Printf('\n Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def _getADC(self, vLane, vTolerance=0x3):
        aAdcBuf = [0xFFFF for i in range(8)]
        self.SwitchPage(0xC0)
        for i in range(10000//200):
            time.sleep(0.2)
            vADC = ListToUint(self.Read(self._aRegADC[vLane],2))

            for j in range(len(aAdcBuf)-1):
                aAdcBuf[j] = aAdcBuf[j+1]
            aAdcBuf[len(aAdcBuf)-1] = vADC

            if abs(max(aAdcBuf)-min(aAdcBuf)) <= vTolerance:
                # ADC stable
                return int(statistics.mean(aAdcBuf))&0xFFFF

        time.sleep(0.5)
        for i in range(4):
            time.sleep(0.2)
            aAdcBuf[i] = ListToUint(self.Read(self._aRegADC[vLane],2))
        return int(statistics.mean(aAdcBuf))&0xFFFF

    def _getDeltaColor(self, vDelta, vOpm):
        for (vOpmStart,vOpmEnd,vAlarmTH,vWarnTH) in VOA_VERIFY_SPEC:
            if (vOpm >= vOpmStart) and (vOpm < vOpmEnd):
                if abs(vDelta) > vAlarmTH:
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    return 'YELLOW'
                else:
                    return 'NORMAL'
        return 'NORMAL'

    def calibrate(self, vLane, vWavelengthID, sWavelength):
        vWavelength = self._wavelengthTable[sWavelength]
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) ....... ' % vWavelength)
        self._osc.SetWavelength(sWavelength)
        self.Printf('Done.\n')

        self.Printf('Set VOA Wavelength (%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-REF Wavelength (%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
        self._osw.Activate([0,1])
        self._voa.SetOutputEnable(False)
        time.sleep(1)   # wait for optical stable
        self.Printf('Done.\n')

        # only reset ADC offset, for 1st wavelength
        if vWavelengthID == 0:
            self._i2cm.SetWriteDelay(40)

            self.Printf('Reset ADC Offset Value ............ ')
            self.SwitchPage(0x81)
            self.Write(0x90+vLane*2, [0x00,0x00])
            time.sleep(0.5)
            vADC = self._getADC(vLane)
            self.SwitchPage(0x81)
            self.Write(0x90+vLane*2, [(vADC>>8)&0xFF,(vADC>>0)&0xFF])
            self.Printf('Done. (%.4X)\n' % vADC)

            self.Printf('Reset DDM Offset Value ............ ')
            self.SwitchPage(0x81)
            self.Write(0x80+vLane*2, [0x00,0x00])
            self.Printf('Done.\n')

            self._i2cm.SetWriteDelay(0)

        self.Printf('Locate LUT Start .................. ')
        vLutStart = LUT_SIZE_MAX*vLane
        while vLutStart < LUT_SIZE_MAX*(vLane+1):
            wavelength = ListToUint(self._eeprom.Read(vLutStart+0,2))
            lutSize    = ListToUint(self._eeprom.Read(vLutStart+4,1))*0x80
            if wavelength == 0xFFFF:
                break
            elif vWavelength == wavelength:
                self.Printf('Fail.')
                raise Exception('There is LUT already existed for Wavelength[%d]!' % vWavelength)
            vLutStart += lutSize
        else:
            self.Printf('Fail.')
            raise Exception('LUT Page Full!')
        self.Printf('Done. (LutStart[%.4X]) \n' % vLutStart)

        self.Printf('Enable OSC Output ................. ')
        self._osc.SetOutputEnable(True)
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('Start Calibration: \n')
        aCalibrateTable = collections.OrderedDict()
        for (vAttStart,vAttEnd,vAttStep) in VOA_CAL_ATT:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)

                # read OPM power
                self.Printf('    OPM: ')
                self._osw.Activate([0,0])
                vOPM = self._opm_ref.GetPower()
                self.Printf('%7.3fdBm' % vOPM)

                if vOPM < OPM_MIN_VAL:
                    self.Printf('                 (ignored)')
                else:
                    # read ADC
                    self.Printf('    ADC: ')
                    self._osw.Activate([0,1])
                    vADC = self._getADC(vLane)
                    self.Printf('%.4X' % vADC)

                    # record this point
                    vOPM = int(round(vOPM*100)) & 0xFFFF
                    self.Printf('    (%.4X / %.4X)' % (vADC, vOPM))
                    aCalibrateTable[vADC] = vOPM

                self.Printf('\n')

        # generate LUT contents
        self.Printf('Generate LUT Contents ............. ')
        LUT_HEADER_SIZE = 16
        LUT_INDEX_SIZE  = 4
        vLUTLen = LUT_HEADER_SIZE + len(aCalibrateTable)*LUT_INDEX_SIZE
        vLUTPageCount = (vLUTLen+0x7F)//0x80
        vLUTLen = vLUTPageCount*0x80
        aLUTBuf = [0x00 for i in range(0x80*vLUTPageCount)]
        aLUTBuf[0] = (vWavelength>>8)&0xFF
        aLUTBuf[1] = (vWavelength>>0)&0xFF
        aLUTBuf[2] = (len(aCalibrateTable)>>8)&0xFF
        aLUTBuf[3] = (len(aCalibrateTable)>>0)&0xFF
        aLUTBuf[4] = vLUTPageCount
        vLUTIndex = 0
        for vADC in aCalibrateTable:
            vOPM = aCalibrateTable[vADC]
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+0] = (vADC>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+1] = (vADC>>0)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+2] = (vOPM>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+3] = (vOPM>>0)&0xFF
            vLUTIndex += 1
        if vLUTLen > LUT_SIZE_MAX:
            self.Printf('Fail.')
            raise Exception('LUT Oversize!')
        self.Printf('Done. (LutSize[%.4X])\n' % vLUTLen)
        time.sleep(0.5)

        self.Printf('Write LUT Contents ................ ')
        self._eeprom.Write(vLutStart, aLUTBuf)
        self.Printf('Done.\n')

        self.Printf('Reset VOA to Maximum Attenuation .. ')
        self._voa.SetAttenuation(self._voa.GetMaxAttenuation())
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def verify(self, vLane, sWavelength):
        vWavelength = self._wavelengthTable[sWavelength]
        self.Printf('===================== Lane [%d], Wavelength [%dnm] =====================\n' % (vLane, vWavelength), bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) ....... ' % vWavelength)
        self._osc.SetWavelength(sWavelength)
        self.Printf('Done.\n')

        self.Printf('Set VOA Wavelength (%dnm) ....... ' % vWavelength)
        self._voa.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-REF Wavelength (%dnm) ... ' % vWavelength)
        self._opm_ref.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set OPM-DUT Wavelength (%dnm) ... ' % vWavelength)
        self._opm_dut.SetWavelength(vWavelength, vLane)
        self.Printf('Done.\n')

        self.Printf('Enable OSC Output ................. ')
        self._osc.SetOutputEnable(True)
        self._osw.Activate([0,0])
        self._voa.SetOutputEnable(True)
        vOPM = self._opm_ref.GetPower()
        self.Printf('Done.\n')

        self.Printf('Start Verifying: \n')
        for (vAttStart,vAttEnd,vAttStep) in VOA_VERIFY_ATT:
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,-vAttStep)]:
                # set attenuation
                self.Printf('  ATT: %5.2fdB' % vATT)
                self._voa.SetAttenuation(vATT)

                # read OPM-REF power
                self._osw.Activate([0,0])
                vOPM_REF = self._opm_ref.GetPower()
                self.Printf('    OPM(REF): %6.2fdBm' % vOPM_REF)

                # read OPM-DUT power
                self._osw.Activate([0,1])
                vOPM_DUT = self._opm_dut.GetPower(vLane)
                self.Printf('    OPM(DUT): %6.2fdBm' % vOPM_DUT)

                # calculate delta value
                vDelta = vOPM_REF - vOPM_DUT
                self.Printf('    Delta: ')
                self.Printf('%6.2fdBm' % vDelta, bHighlight=self._getDeltaColor(vDelta,vOPM_REF))

                self.Printf('\n')

        self.Printf('Reset VOA to Maximum Attenuation .. ')
        self._voa.SetAttenuation(self._voa.GetMaxAttenuation())
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ................ ')
        self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def do_calibrate(self, args):
        'calibrate --- Calibrate OPM'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # start log recording
        self.LogStart(fileNameHead='calibrate-')

        # re-connect RDI
        self._rdi.Connect()

        # show information
        self.ShowInfo(bRefresh=True)

        # calibration parameters
        aWavelengthMap = {
                            'OPM-7100C': ['LWDM4-CH0', 'LWDM4-CH1', 'LWDM4-CH2', 'LWDM4-CH3'],
                            'OPM-8100C': ['CWDM4-CH0', 'CWDM4-CH1', 'CWDM4-CH2', 'CWDM4-CH3'],
                            'PWR-BOARD': ['LWDM4-CH0', 'LWDM4-CH1', 'LWDM4-CH2', 'LWDM4-CH3'],
                         }
        if self._vendorPN not in aWavelengthMap:
            self.Printf(' (Unsupported Vendor PN)\n')
            return False
        aWavelength = aWavelengthMap[self._vendorPN]
        vMaxLane    = len(aWavelength)

        self.Printf('========================================================================= \n', bHighlight='cyan')
        self.Printf(' Connection for OPM-DUT Calibration:                                      \n', bHighlight='cyan')
        self.Printf('                                                    OUT1   -----------    \n', bHighlight='cyan')
        self.Printf('  ----------       ---------       ----------    /------> | OPM (REF) |   \n', bHighlight='cyan')
        self.Printf(' | OSC-6100 | --> | HP-8156 | --> | OSW-6101 | --          -----------    \n', bHighlight='cyan')
        self.Printf('  ----------       ---------       ----------    \------> | OPM (DUT) |   \n', bHighlight='cyan')
        self.Printf('                                                    OUT2   -----------    \n', bHighlight='cyan')
        self.Printf('                                                                          \n', bHighlight='cyan')
        self.Printf('========================================================================= \n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: ')
        self.ReadLine('')
        self.Printf('\n' + '='*79 + '\n')

        vOffset_OpmRef = 0.0
        self.Printf('Input OPM-REF Offset (dBm): ')
        sOpmOffset = self.ReadLine('\n (Input): ', bHighlight=True)
        sOpmOffset = float(sOpmOffset)
        self.Printf('%.3f\n' % sOpmOffset)
        vOffset_OpmRef = sOpmOffset

        # self.Printf('Init OSC ....... ')
        # self._osc = OSC2(self._instrument, sType='OSC-6100')
        # self.Printf('Done. (DeviceName: %s)\n' % self._osc.GetDeviceName())

        self.Printf('Init OSW ....... ')
        self._osw = OSW2(self._instrument, sType='OSW-6101')
        self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        self.Printf('Init VOA ....... ')
        self._voa = VOA()
        self.Printf('Done. (DeviceName: %s)\n' % self._voa.GetDeviceName())

        self.Printf('Init OPM-REF ... ')
        self._opm_ref = OPM(vPowerOffset=vOffset_OpmRef)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_ref.GetDeviceName())

        # calibrate
        for vLane in range(vMaxLane):
            self.calibrate(vLane, 0, aWavelength[vLane])

        self.Printf('Update EEPROM Checksum ..... ')
        self.eepromSig(LUT_SIZE_MAX*vMaxLane)
        self.Printf('Done.\n')

        self.Printf('Record Calibration Time ... ')
        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x80)
        self.Write(0xF0, list(sTime))
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done. (%s) \n' % sTime)

        # backup EEPROM
        self.do_eeprom_backup([])

        self.Printf('\n Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n Wait for DUT Connection ............... ')
        while not self._i2cm.Probe(self._dutAddr):
            pass
        self.Printf('Done.\n')

        self.Printf('Init OPM-DUT ... ')
        self._opm_dut = OPM2(self._instrument, sType=self._vendorPN)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_dut.GetDeviceName())

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                        Self-Verifying                                         \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        for vLane in range(vMaxLane):
            self.verify(vLane, aWavelength[vLane])

        self.Printf(' Upload Calibration Data ...............\n')
        self.upload_caldata()

        # end log recording
        self.LogEnd()

        self.Printf('\n (Done)\n')
        return False

    def do_calibrate_E100(self, args):
        'calibrate_E100 --- Calibrate OPM, for OPM-E100C'

        # argument check
        try:
            if len(args) == 0:
                pass
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # start log recording
        self.LogStart(fileNameHead='calibrate-E100-')

        # re-connect RDI
        self._rdi.Connect()

        # show information
        self.ShowInfo(bRefresh=True)

        # calibration parameters
        aWavelengthMap = {
                            'OPM-E100C': ['CWDM6-CH0', 'CWDM6-CH1', 'CWDM6-CH2', 'CWDM6-CH3', 'CWDM6-CH4', 'CWDM6-CH5'],
                         }
        if self._vendorPN not in aWavelengthMap:
            self.Printf(' (Unsupported Vendor PN)\n')
            return False
        aWavelength = aWavelengthMap[self._vendorPN]

        self.Printf('========================================================================= \n', bHighlight='cyan')
        self.Printf(' Connection for OPM-DUT Calibration:                                      \n', bHighlight='cyan')
        self.Printf('                                                    OUT1   -----------    \n', bHighlight='cyan')
        self.Printf('  ----------       ---------       ----------    /------> | OPM (REF) |   \n', bHighlight='cyan')
        self.Printf(' | OSC-E100 | --> | HP-8156 | --> | OSW-6101 | --          -----------    \n', bHighlight='cyan')
        self.Printf('  ----------       ---------       ----------    \------> | OPM (DUT) |   \n', bHighlight='cyan')
        self.Printf('                                                    OUT2   -----------    \n', bHighlight='cyan')
        self.Printf('                                                                          \n', bHighlight='cyan')
        self.Printf('========================================================================= \n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: ')
        self.ReadLine('')
        self.Printf('\n' + '='*79 + '\n')

        vOffset_OpmRef = 0.0
        self.Printf('Input OPM-REF Offset (dBm): ')
        sOpmOffset = self.ReadLine('\n (Input): ', bHighlight=True)
        sOpmOffset = float(sOpmOffset)
        self.Printf('%.3f\n' % sOpmOffset)
        vOffset_OpmRef = sOpmOffset

        self.Printf('Init OSC ....... ')
        self._osc = OSC2(self._instrument, sType='OSC-E100')
        self.Printf('Done. (DeviceName: %s)\n' % self._osc.GetDeviceName())

        self.Printf('Init OSW ....... ')
        self._osw = OSW2(self._instrument, sType='OSW-6101')
        self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        self.Printf('Init VOA ....... ')
        self._voa = VOA()
        self.Printf('Done. (DeviceName: %s)\n' % self._voa.GetDeviceName())

        self.Printf('Init OPM-REF ... ')
        self._opm_ref = OPM(vPowerOffset=vOffset_OpmRef)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_ref.GetDeviceName())

        # calibrate
        for vWavelengthID in range(len(aWavelength)):
            self.calibrate(0, vWavelengthID, aWavelength[vWavelengthID])

        self.Printf('Update EEPROM Checksum ..... ')
        self.eepromSig(LUT_SIZE_MAX)
        self.Printf('Done.\n')

        self.Printf('Record Calibration Time ... ')
        sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x80)
        self.Write(0xF0, list(sTime))
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done. (%s) \n' % sTime)

        # backup EEPROM
        self.do_eeprom_backup([])

        self.Printf('\n Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n Wait for DUT Connection ............... ')
        while not self._i2cm.Probe(self._dutAddr):
            pass
        self.Printf('Done.\n')

        self.Printf('Init OPM-DUT ... ')
        self._opm_dut = OPM2(self._instrument, sType=self._vendorPN)
        self.Printf('Done. (DeviceName: %s)\n' % self._opm_dut.GetDeviceName())

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                        Self-Verifying                                         \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        for vWavelength in aWavelength:
            self.verify(0, vWavelength)

        self.Printf(' Upload Calibration Data ...............\n')
        self.upload_caldata()

        # end log recording
        self.LogEnd()

        self.Printf('\n (Done)\n')
        return False
