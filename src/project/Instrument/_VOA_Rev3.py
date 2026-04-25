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
 *   2018.08.13        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
import collections
import statistics
from common.converter import *
from project.Instrument._110_F001_20 import PROJECT_CMD as _RDI_CMD

from instrument.opm.opm  import *
from instrument.osw.osw2 import *
from instrument.osc      import *

OPM_VERIFY_SPEC = [
    # start  stop   alarm_TH   warn_TH
    ( 99.9,  30.0,    0.50,      0.25 ),
    ( 30.0,   0.0,    0.10,      0.05 ),
]


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='VOA')

    def do_init(self, args):
        'init --- Init for VOA'

        # do basic configuration
        self.initBasicConfig()

        self.Printf('\n Reboot DUT  ........................... ')
        self.Reboot()
        self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False

    def _setVDAC(self, vLane, vDAC):
        self.SwitchPage(0xC0)
        self.Write(0xC0+(vLane<<1), [(vDAC>>8)&0xFF, (vDAC>>0)&0xFF])
        time.sleep(0.5)

    def _strictly_increasing(self, L):
        return all(x<y for x, y in zip(L, L[1:]))

    def _strictly_decreasing(self, L):
        return all(x>y for x, y in zip(L, L[1:]))

    def _getMonotonicRange(self, aDict, bAscender=True):
        aResult = collections.OrderedDict()

        keys = list(aDict.keys())
        if bAscender:
            bp1 = min(keys)
            bp2 = max(keys)
        else:
            bp1 = max(keys)
            bp2 = min(keys)

        for k in keys[keys.index(bp1) : keys.index(bp2)+1]:
            aResult[k] = aDict[k]
        keys = list(aResult.keys())

        # make sure this is strict monotonic dict
        if ((bAscender and not self._strictly_increasing(keys)) or
            (not bAscender and not self._strictly_decreasing(keys))):
            self.Printf('-------------------------------------------------------------\n', bHighlight='RED')
            self.Printf('  Warning: Non-Strict Monotonic Range Detected !!!           \n', bHighlight='RED')
            self.Printf('-------------------------------------------------------------\n', bHighlight='RED')

        return aResult

    def _getDeltaColor(self, vDelta, vATT):
        for (vAttStart,vAttEnd,vAlarmTH,vWarnTH) in OPM_VERIFY_SPEC:
            if (vATT >= vAttStart) and (vATT < vAttEnd):
                if abs(vDelta) > vAlarmTH:
                    return 'RED'
                elif abs(vDelta) > vWarnTH:
                    return 'YELLOW'
                else:
                    return 'NORMAL'
        return 'NORMAL'

    def _getATT(self, vLane, vDAC):
        # set VDAC
        self._setVDAC(vLane, vDAC)

        # read OPM power
        vOPM = round(self._opm.GetPower(),3)

        # attenuation
        vATT = round(self._oscPower-vOPM,2)
        if vATT < 0.0:
            vATT = 0.0

        return (vOPM, vATT)

    def _scanATT(self, vLane, vVdacStart, vVdacEnd, vMaxATT=40.0, bOnlyFindMinATT=False):
        vVdacStep  = 0x20
        vDirection = 1

        if self._darkVOA[vLane]:
            # dark mode, use the reversed sequence
            (vVdacStart, vVdacEnd) = (vVdacEnd, vVdacStart)
            vVdacStep  = -vVdacStep
            vDirection = -vDirection

        (vMinATT,vMinDAC) = (vMaxATT,vVdacStart)
        aScanTable = collections.OrderedDict()
        vATT_Prev = -1
        vDAC = vVdacStart
        while True:
            self.Printf('     DAC: %.4X' % vDAC)
            (vOPM, vATT) = self._getATT(vLane, vDAC)
            self.Printf('     OPM: %7.3fdBm' % vOPM)
            self.Printf('     ATT: %5.2fdB' % vATT)

            # record this point
            vATT_ZoomIn = int(round(vATT*100))
            self.Printf('/%.4X   ' % vATT_ZoomIn)
            if (vATT_ZoomIn > vATT_Prev) or bOnlyFindMinATT:
                aScanTable[vATT_ZoomIn] = [vDAC]
                self.Printf('         ')
            else:
                if vATT_ZoomIn == vATT_Prev:
                    aScanTable[vATT_ZoomIn].append(vDAC)
                    vDAC_Averaged = int(statistics.mean(aScanTable[vATT_ZoomIn]))
                    self.Printf('DAC[%.4X]'%vDAC_Averaged, bHighlight='cyan')
                else:
                    self.Printf('(ignored)', bHighlight='yellow')

                vDAC += vVdacStep
                self.Printf('     (step: %.4X)\n' % vVdacStep)

                # end VDAC has reached, stopped
                if self._darkVOA[vLane]:
                    if vDAC <= vVdacEnd:
                        break
                else:
                    if vDAC >= vVdacEnd:
                        break

                continue

            # dynamic change DAC step
            vATT_Delta = abs(vATT_ZoomIn - vATT_Prev)
            vATT_Prev  = vATT_ZoomIn
            if vATT_Delta >= 10:
                vVdacStep -= 0x20 * vDirection
            elif vATT_Delta >= 5:
                pass
            else:
                vVdacStep += 0x10 * vDirection
            if vVdacStep * vDirection <= 0:
                # correct direction
                vVdacStep = 0x10 * vDirection
            self.Printf('     (step: %.4X)' % vVdacStep)

            self.Printf('\n')

            if bOnlyFindMinATT:
                if vATT <= vMinATT:
                    (vMinATT,vMinDAC) = (vATT,vDAC)
                else:
                    if vATT-vMinATT > 0.2:
                        return (vMinATT,vMinDAC)

            vDAC += vVdacStep

            # end attenuation has reached, stopped
            if vATT > vMaxATT:
                break

            # end VDAC has reached, stopped
            if self._darkVOA[vLane]:
                if vDAC <= vVdacEnd:
                    break
            else:
                if vDAC >= vVdacEnd:
                    break

        # only return the VOA monotonic attenuation range
        return self._getMonotonicRange(aScanTable)

    def _scanMinATT(self, vLane):
        'scan to find the minimum attenuation point'

        vMinVDAC = self._minVDAC[vLane]
        vMaxVDAC = self._maxVDAC[vLane]

        self.Printf(' -> Set VDAC to Pseudo Minimum Attenuation ... ')
        vDAC = (vMinVDAC,vMaxVDAC)[self._darkVOA[vLane]]
        self._setVDAC(vLane, vDAC)
        time.sleep(1)
        self.Printf('Done.\n')

        # get the possiable maximum value of minimum attenuation
        vOPM = self._opm.GetPower()
        vMinATT = self._oscPower - vOPM

        self.Printf(' -> Find the Minimum Attenuation VDAC Value:\n')
        (vMinATT,vMinDAC) = self._scanATT(vLane, vMinVDAC, vMaxVDAC, vMinATT+0.5, True)

        return (vMinATT, vMinDAC)

    def calibrate(self, vLane, vWavelength):
        aWavelengthRangeTable = {
             850: ( 850, 850),
            1310: (1270,1330),
            1550: (1510,1560),
        }

        (vWavelengthMin, vWavelengthMax) = aWavelengthRangeTable[vWavelength]

        self.Printf('\n======================== Wavelength [%d] ==========================================\n' % vWavelength, bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) .............. ' % vWavelength)
        self._osc.SetWavelength('%dnm' % vWavelength)
        self.Printf('Done.\n')

        self.Printf('Enable OSC Output ........................ ')
        self._osc.SetOutputEnable(True)
        self.Printf('Done.\n')

        self.Printf('Set OPM Wavelength (%dnm) .............. ' % vWavelength)
        self._opm.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Get OSC Output Power ..................... ')
        self._osw.Activate([0,0])
        vOscTXPWR = self._opm.GetPower() - self._oswIL[vWavelength]
        self.Printf('Done.\n')
        self._oscPower = round(vOscTXPWR,3)
        self.Printf(' -> OSC Output Power: %.3f (dBm)\n' % self._oscPower)
        self._osw.Activate([0,1])

        self.Printf('Enable VOA Output ........................ ')
        self.WriteBit(0x70, vLane, 0)
        time.sleep(0.2)
        self.Printf('Done.\n')

        time.sleep(0.5)
        self.Printf('Locate LUT Start ......................... ')
        vLUTSizeMax = 16384  # maximum 16KB, for each lane
        vLutStart = vLUTSizeMax*vLane
        while vLutStart < vLUTSizeMax*(vLane+1):
            wavelength    = ListToUint(self._eeprom.Read(vLutStart+0,2))
            wavelengthMin = ListToUint(self._eeprom.Read(vLutStart+2,2))
            wavelengthMax = ListToUint(self._eeprom.Read(vLutStart+4,2))
            lutSize       = ListToUint(self._eeprom.Read(vLutStart+8,1))*0x80
            if wavelength == 0xFFFF:
                break
            elif (vWavelength >= wavelengthMin) and (vWavelength <= wavelengthMax):
                self.Printf('Fail.')
                raise Exception('There is LUT already existed for wavelength[%d]!' % vWavelength)
            vLutStart += lutSize
        else:
            self.Printf('Fail.')
            raise Exception('LUT Page is Full!')
        self.Printf('Done. (LutStart[%.4X]) \n' % vLutStart)

        self.Printf('Scan VOA Minimum Attenuation: \n')
        (vMinATT, vMinDAC) = self._scanMinATT(vLane)
        self.Printf('=========================================================\n', bHighlight='cyan')
        self.Printf(' Minimum Attenuation Point:                              \n', bHighlight='cyan')
        self.Printf('  -> ATT: %.2fdB      VDAC: %.4X \n' % (vMinATT,vMinDAC)    , bHighlight='cyan')
        self.Printf('=========================================================\n', bHighlight='cyan')
        self._oscPower -= vMinATT
        self._oscPowerTable[vWavelength] = self._oscPower

        self.Printf('Set VDAC to Minimum Attenuation Value .... ')
        self._setVDAC(vLane, vMinDAC)
        time.sleep(1)
        self.Printf('Done.\n')

        self.Printf('Scan VOA Attenuation: \n')
        if self._darkVOA[vLane]:
            aCalData = self._scanATT(vLane, self._minVDAC[vLane], vMinDAC, self._maxATT[vLane]+0.1)
        else:
            aCalData = self._scanATT(vLane, vMinDAC, self._maxVDAC[vLane], self._maxATT[vLane]+0.1)

        # record the VDAC value of maximum attenuation
        (vATT_ZoomIn,aMaxDAC) = list(aCalData.items())[-1]

        self.Printf('Parse Calibration Data: \n')
        (vMinATT,aMinDAC) = list(aCalData.items())[0]   # get minimum attenuation
        (vMaxATT,aMaxDAC) = list(aCalData.items())[-1]  # get maximum attenuation
        if (vMaxATT-vMinATT)/100.0 < self._maxATT[vLane]:
            raise Exception('Actual Maximum Attenuation (%5.2fdB) doesn\'t meet the Spec (%5.2fdB)!'
                            % (vMaxATT-vMinATT, self._maxATT[vLane]))
        vATT_Offset = -vMinATT
        aCalibrateTable = collections.OrderedDict()
        vIndex = 0
        for (vATT_ZoomIn,aDAC) in list(aCalData.items()):
            vATT_ZoomIn += vATT_Offset
            vATT = float(vATT_ZoomIn)/100.0
            vDAC = int(statistics.mean(aDAC))
            self.Printf('   %4d:   ATT: %5.2fdB/%.4X    VDAC: %.4X' % (vIndex, vATT, vATT_ZoomIn, vDAC))

            if vATT_ZoomIn not in aCalibrateTable:
                aCalibrateTable[vATT_ZoomIn] = vDAC
                vIndex += 1
            else:
                self.Printf('   (ignored)')

            self.Printf('\n')

        self.Printf('Generate LUT Contents .................... ')
        LUT_HEADER_SIZE = 16
        LUT_INDEX_SIZE  = 4
        vLUTLen = LUT_HEADER_SIZE + len(aCalibrateTable)*LUT_INDEX_SIZE
        vLUTPageCount = (vLUTLen+0x7F)//0x80
        vLUTLen = vLUTPageCount*0x80
        aLUTBuf = [0x00 for i in range(0x80*vLUTPageCount)]
        aLUTBuf[0] = (vWavelength>>8)&0xFF
        aLUTBuf[1] = (vWavelength>>0)&0xFF
        aLUTBuf[2] = (vWavelengthMin>>8)&0xFF
        aLUTBuf[3] = (vWavelengthMin>>0)&0xFF
        aLUTBuf[4] = (vWavelengthMax>>8)&0xFF
        aLUTBuf[5] = (vWavelengthMax>>0)&0xFF
        aLUTBuf[6] = (len(aCalibrateTable)>>8)&0xFF
        aLUTBuf[7] = (len(aCalibrateTable)>>0)&0xFF
        aLUTBuf[8] = vLUTPageCount
        aLUTBuf[9] = int(round(vMinATT*100.0))
        vLUTIndex = 0
        for (vATT,vDAC) in list(aCalibrateTable.items()):
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+0] = (vATT>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+1] = (vATT>>0)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+2] = (vDAC>>8)&0xFF
            aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+3] = (vDAC>>0)&0xFF
            vLUTIndex += 1
        if vLUTLen > vLUTSizeMax:
            self.Printf('Fail.')
            raise Exception('LUT Oversize!')
        self.Printf('Done. (LutSize[%.4X])\n' % vLUTLen)

        self.Printf('Write LUT Contents ....................... ')
        self._eeprom.Write(vLutStart, aLUTBuf)
        self.Printf('Done.\n')

        self.Printf('Update EEPROM Checksum ................... ')
        self.eepromSig(vLutStart+len(aLUTBuf))
        self.Printf('Done.\n')

        self.Printf('Disable VOA Output ....................... ')
        self.WriteBit(0x70, vLane, 1)
        time.sleep(0.2)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ....................... ')
        self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def verify(self, vLane, vWavelength):
        VERIFY_ATT_TABLE = [
            # (0.00,                self._maxATT[vLane]+0.1,   0.1),
            # (self._maxATT[vLane], -0.1,                     -0.1),
            #(0.00,                self._maxATT[vLane]+0.5,   0.5),
            (self._maxATT[vLane], -0.5,                     -0.5),
            (0.00,                self._maxATT[vLane]+1.0,   1.0),
            # (self._maxATT[vLane], -1.0,                     -1.0),
            # (0.00,                self._maxATT[vLane]+5.0,   5.0),
            # (self._maxATT[vLane], -5.0,                     -5.0),
            # (0.00,                self._maxATT[vLane]+10.0, 10.0),
            # (self._maxATT[vLane], -10.0,                   -10.0),
        ]

        self.Printf('\n======================== Wavelength [%d] ==========================================\n' % vWavelength, bHighlight='black|darkgray')

        self.Printf('Set OSC Wavelength (%dnm) .............. ' % vWavelength)
        self._osc.SetWavelength('%dnm' % vWavelength)
        self.Printf('Done.\n')

        self.Printf('Enable OSC Output ........................ ')
        self._osc.SetOutputEnable(True)
        self.Printf('Done.\n')

        self.Printf('Set OPM Wavelength (%dnm) .............. ' % vWavelength)
        self._opm.SetWavelength(vWavelength)
        self.Printf('Done.\n')

        self.Printf('Set VOA-DUT Wavelength (%dnm) .......... ' % vWavelength)
        self.Write(0x50+vLane*2, [(vWavelength>>8)&0xFF,(vWavelength>>0)&0xFF])
        time.sleep(0.2)
        self.Printf('Done.\n')

        self.Printf('Enable VOA Output ........................ ')
        self.WriteBit(0x70, vLane, 0)
        time.sleep(0.2)
        self.Printf('Done.\n')

        self.Printf('Start Verifying: \n')
        for (vAttStart,vAttEnd,vAttStep) in VERIFY_ATT_TABLE:
            self.Printf(' -----  Attenuation Range: [%5.2f, %5.2f, %5.2f]  ----- \n' % (vAttStart,vAttEnd,vAttStep))
            vAttStart = (int)(vAttStart*10)
            vAttEnd   = (int)(vAttEnd*10)
            vAttStep  = (int)(vAttStep*10)
            for vATT in [x/10.0 for x in range(vAttStart,vAttEnd,vAttStep)]:
                # set attenuation
                self.Printf('   ATT: %5.2f (dB)' % vATT)
                vATT_ZoomIn = (int)(vATT*100)
                self.Write(0x40+vLane*2, [(vATT_ZoomIn>>8)&0xFF, (vATT_ZoomIn>>0)&0xFF])
                time.sleep(0.2)

                # read OPM power
                self.Printf('    OPM: ')
                vOPM = round(self._opm.GetPower(),3)
                self.Printf('%6.2f (dBm)' % vOPM)

                # attenuation
                self.Printf('    Delta: ')
                vDelta = round(self._oscPower-vOPM,2) - vATT
                self.Printf('%5.2f (dB)' % vDelta, bHighlight=self._getDeltaColor(vDelta,vATT))

                self.Printf('\n')

        self.Printf('Disable VOA Output ... ')
        self.WriteBit(0x70, vLane, 1)
        time.sleep(0.2)
        self.Printf('Done.\n')

        self.Printf('Disable OSC Output ... ')
        self._osc.SetOutputEnable(False)
        self.Printf('Done.\n')

    def do_calibrate(self, args):
        'calibrate {<lane>} --- Calibrate for VOA'

        # argument check
        try:
            if len(args) == 0:
                vInputLane = 0
            elif len(args) == 1:
                vInputLane = ToInt(args[0])
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        # start log recording
        self.LogStart('calibrate-lane%d-' % vInputLane)

        # re-connect RDI
        self._rdi.Connect()

        # show information
        self.ShowInfo(bRefresh=True)

        self.Printf('VOA-DUT Configuration:\n')
        self._darkVOA = []
        self._maxATT  = []
        self._minVDAC = []
        self._maxVDAC = []
        self.SwitchPage(0x81)
        self._maxLogLane = self.Read(0x80)    # maximum logical lane
        self._maxPhyLane = self._maxLogLane   # maximum physical lane
        self._extendMode = self.ReadBit(0x81,1)
        self._outputOSW  = self.ReadBit(0x81,2)
        if self._extendMode == 1:
            self._maxPhyLane *= 2
        for vLane in range(self._maxPhyLane):
            self._darkVOA.append(self.ReadBit(0x82,vLane))
            self._maxATT.append (ListToUint(self.Read(0xC0+vLane*2,2))/100.0)
            self._minVDAC.append(ListToUint(self.Read(0xD0+vLane*2,2)))
            self._maxVDAC.append(ListToUint(self.Read(0xE0+vLane*2,2)))
        self.Printf(' -> ATT Extend Mode      : %s\n'      % ('DISABLED','ENABLED')[self._extendMode])
        self.Printf(' -> Output OSW           : %s\n'      % ('Absent','Present')[self._outputOSW])
        self.Printf(' -> Max Logical  Lane    : %d\n'      % (self._maxLogLane))
        self.Printf(' -> Max Physical Lane    : %d\n'      % (self._maxPhyLane))
        for vLane in range(self._maxPhyLane):
            self.Printf('     -> CH%d :'   % vLane)
            self.Printf(' %s-VOA,'         % ('Bright','Dark')[self._darkVOA[vLane]])
            self.Printf(' MaxATT=%.2fdB,'  % (self._maxATT[vLane]))
            self.Printf(' MinVDAC=%.4X,'   % (self._minVDAC[vLane]))
            self.Printf(' MaxVDAC=%.4X,'   % (self._maxVDAC[vLane]))
            self.SwitchPage(0x82)
            sVoaInfo = ToAscii(self.Read(0x80+vLane*32, 32))
            sVoaInfo = sVoaInfo[4:]
            sVoaInfo = sVoaInfo[:-1]
            self.Printf(' Info=%s\n' % sVoaInfo)
        if vInputLane >= self._maxLogLane:
            self.Printf('Invalid Calibration Lane!\n')
            self.Printf('\n (Fail)\n')
            self.LogEnd()
            return False

        self.Printf(' -> Calibrated Wavelength: ')
        aWavelength = [1310,1550]
        self.Printf(ToStr(aWavelength,'%d'))
        self.Printf(' (nm)\n')

        self.Printf('\n')
        self.Printf('==================================================================\n', bHighlight='cyan')
        self.Printf('=         VOA-DUT Calibration Connection (Single-Mode)           =\n', bHighlight='cyan')
        self.Printf('==================================================================\n', bHighlight='cyan')
        self.Printf('                                                                  \n', bHighlight='cyan')
        self.Printf('   ----------   OUT      IN1    ----------   OUT1    -------      \n', bHighlight='cyan')
        self.Printf('  |          | --------------> |          | ------> |  OPM  |     \n', bHighlight='cyan')
        self.Printf('  | OSC-6100 |                 | OSW_6102 |          -------      \n', bHighlight='cyan')
        self.Printf('  |          |            IN2  |          |  OUT2                 \n', bHighlight='cyan')
        self.Printf('   ----------           -----> |          | -------               \n', bHighlight='cyan')
        self.Printf('                       |        ----------         |              \n', bHighlight='cyan')
        self.Printf('                       |                           |              \n', bHighlight='cyan')
        self.Printf('                       |   OUT  -----------   IN   |              \n', bHighlight='cyan')
        self.Printf('                        ------ | VOA (DUT) | <-----               \n', bHighlight='cyan')
        self.Printf('                                -----------                       \n', bHighlight='cyan')
        self.Printf('                                                                  \n', bHighlight='cyan')
        self.Printf('==================================================================\n', bHighlight='cyan')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: ')
        self.ReadLine('')
        self.Printf('\n' + '='*79 + '\n')

        self.Printf('Init OSC ................................. ')
        self._osc = OSC2(self._instrument, sType='OSC-G100C')
        self.Printf('Done. (DeviceName: %s)\n' % self._osc.GetDeviceName())

        self.Printf('Init OPM ................................. ')
        self._opm = OPM()
        self.Printf('Done. (DeviceName: %s)\n' % self._opm.GetDeviceName())

        self.Printf('Init OSW ................................. ')
        self._osw = OSW2(self._instrument, sType='OSW-6102')
        self.Printf('Done. (DeviceName: %s)\n' % self._osw.GetDeviceName())

        # for single-mode, assume OSW Insertion-Loss to 1.0dB
        vOswIL = 1.0
        self._oswIL = {}
        for i in range(len(aWavelength)):
            vWavelength = aWavelength[i]
            self._oswIL[vWavelength] = vOswIL

        self.Printf('Set DUT into Calibrate-Mode .............. ')
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x81)
        self.WriteBit(0x81, 0, 0)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

        # calibrate
        self._oscPowerTable = {}
        for i in range(len(aWavelength)):
            self.calibrate(vInputLane, aWavelength[i])

        self.Printf('Set DUT into Normal-Mode ................. ')
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x81)
        self.WriteBit(0x81, 0, 1)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

        self.Printf('Record Calibration Time .................. ')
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

        self.Printf('\n')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        self.Printf('                        Self-Verifying                                         \n', bHighlight='cyan')
        self.Printf('===============================================================================\n', bHighlight='cyan')
        for i in range(len(aWavelength)):
            vWavelength = aWavelength[i]
            self._oscPower = self._oscPowerTable[vWavelength]
            self.verify(vInputLane, vWavelength)

        self.Printf(' Upload Calibration Data .................\n')
        self.upload_caldata()

        # end log recording
        self.LogEnd()

        self.Printf('\n (Done)\n')
        return False
