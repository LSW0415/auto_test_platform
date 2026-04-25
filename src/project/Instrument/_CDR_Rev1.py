"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2019      TAC-GENRAY INC.      All rights reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2019.08.05        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import time
import collections
from common.converter import *
from common.ftpclient import *
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD

from instrument.opm.opm  import *
from instrument.osw.osw2 import *


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='CDR')

    def _uploadCalData(self):
        'Upload Calibration Data to FTP Server'

        with FtpClient() as ftpClient:
            if ftpClient.Connect():
                sLocalDir  = self._logDir
                sRemoteDir = '/%s/%s_%s/' % (self._fwId, self._vendorPN, self._vendorSN)
                for root,dirs,files in os.walk(sLocalDir):
                    for sFile in files:
                        sLocalFile  = os.path.join(sLocalDir,sFile).replace('/','\\')
                        sRemoteFile = (sRemoteDir+sFile).replace('\\','/')
                        self.Printf('  -> Uploading "%s" ... ' % sFile)
                        if ftpClient.Upload(sRemoteFile, sLocalFile):
                            self.Printf('Done.\n')
                        else:
                            self.Printf('Fail.\n', bHighlight='white|lightred')

    def _setVDAC(self, vLane, vDAC):
        self.SwitchPage(0xC0)
        self.Write(0xA0+(vLane<<1), [(vDAC>>8)&0xFF, (vDAC>>0)&0xFF])
        time.sleep(0.5)

    def _strictly_increasing(self, L):
        return all(x<y for x, y in zip(L, L[1:]))

    def _strictly_decreasing(self, L):
        return all(x>y for x, y in zip(L, L[1:]))

    def _getMonotonicRange(self, aDict, bAscender=True):
        aResult = collections.OrderedDict()

        keys = aDict.keys()
        if bAscender:
            bp1 = min(aDict.keys())
            bp2 = max(aDict.keys())
        else:
            bp1 = max(aDict.keys())
            bp2 = min(aDict.keys())

        for k in keys[keys.index(bp1) : keys.index(bp2)+1]:
            aResult[k] = aDict[k]

        # make sure this is strict monotonic dict
        if ((bAscender and not self._strictly_increasing(aResult.keys())) or
            (not bAscender and not self._strictly_decreasing(aResult.keys()))):
            self.Printf('-------------------------------------------------------------\n', bHighlight='white|lightred')
            self.Printf('  Warning: Non-Strict Monotonic Range Detected !!!           \n', bHighlight='white|lightred')
            self.Printf('-------------------------------------------------------------\n', bHighlight='white|lightred')

        return aResult

    def _getATT(self, vLane, vDAC):
        # set VDAC
        self._setVDAC(vLane, vDAC)

        # read OPM power
        vOPM = round(self._opm.GetPower(),3)

        # attenuation
        vATT = round(self._osrcPower-vOPM,2)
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
            self.Printf('   ')
            vATT_ZoomIn = int(round(vATT*100))
            if (vATT_ZoomIn > vATT_Prev) or bOnlyFindMinATT:
                aScanTable[vATT_ZoomIn] = vDAC
                self.Printf('         ')
            else:
                self.Printf('(ignored)', bHighlight='white|lightred')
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
            if vATT_Delta >= 5:
                vVdacStep -= 0x20 * vDirection
            elif vATT_Delta >= 2:
                pass
            else:
                vVdacStep += 0x8 * vDirection
            if vVdacStep * vDirection <= 0:
                # correct direction
                vVdacStep = 0x8 * vDirection
            vDAC += vVdacStep
            self.Printf('     (step: %.4X)' % vVdacStep)

            self.Printf('\n')

            if bOnlyFindMinATT:
                if vATT <= vMinATT:
                    (vMinATT,vMinDAC) = (vATT,vDAC)
                else:
                    if vATT-vMinATT > 0.2:
                        return (vMinATT,vMinDAC)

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
        vMinATT = self._osrcPower - vOPM

        self.Printf(' -> Find the Minimum Attenuation VDAC Value:\n')
        (vMinATT,vMinDAC) = self._scanATT(vLane, vMinVDAC, vMaxVDAC, vMinATT+0.5, True)

        return (vMinATT, vMinDAC)

    def calibrate(self, vLane, vWavelength, vWavelengthMin, vWavelengthMax, bDryRun=False):
        self.Printf('\n')
        self.Printf('===============================================================================\n')
        self.Printf(' Connection for VOA (DUT) Calibration: (Lane%d)                                \n' % vLane)
        self.Printf('                                                                               \n')
        self.Printf('          ----------------    IN1    ---------   OUT1    -----                 \n')
        self.Printf('         | Optical Source | ------> |         | ------> | OPM |                \n')
        self.Printf('          ----------------          | OSW_2x2 |          -----                 \n')
        self.Printf('                            ------> |         | ------>                        \n')
        self.Printf('                           |  IN2    ---------   OUT2  |                       \n')
        self.Printf('                           |                           |                       \n')
        self.Printf('                           |  OUT   -----------    IN  |                       \n')
        self.Printf('                            <----- | VOA (DUT) | <-----                        \n')
        self.Printf('                                    -----------                                \n')
        self.Printf('                                                                               \n')
        self.Printf('===============================================================================\n')
        self.Printf('Make Sure Connection is Ready, then Press "ENTER" to Continue: ')
        self.ReadLine('')
        self.Printf('\n' + '='*79 + '\n')

        self.Printf('Init OPM (%dnm) ... ' % vWavelength)
        self._opm = OPM('OPM', vWavelength)
        self.Printf('Done.\n')

        self.Printf('Init OSW ... ')
        self._osw = OSW2(self._instrument)
        self.Printf('Done.\n')

        self.Printf('Get OSRC TxPower ... ')
        self._osw.Activate([0,0])
        self._osrcPower = round(self._opm.GetPower(),3)
        self.Printf('%.3f (dBm)\n' % self._osrcPower)
        self._osw.Activate([0,1])

        self.Printf('Set DUT into Calibrate-Mode ... ')
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x81)
        self.WriteBit(0x80, 0, 0)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

        self.Printf('Scan VOA Minimum Attenuation: \n')
        (vMinATT, vMinDAC) = self._scanMinATT(vLane)
        self.Printf('=========================================================\n', bHighlight='cyan')
        self.Printf(' Minimum Attenuation Point:                              \n', bHighlight='cyan')
        self.Printf('  -> ATT: %.2fdB      VDAC: %.4X \n' % (vMinATT,vMinDAC)    , bHighlight='cyan')
        self.Printf('=========================================================\n', bHighlight='cyan')
        self._osrcPower -= vMinATT

        self.Printf('Set VDAC to Minimum Attenuation Value ... ')
        self._setVDAC(vLane, vMinDAC)
        time.sleep(1)
        self.Printf('Done.\n')

        self.Printf('Scan VOA Attenuation: \n')
        if self._darkVOA[vLane]:
            aCalData = self._scanATT(vLane, self._minVDAC[vLane], vMinDAC, self._maxATT[vLane])
        else:
            aCalData = self._scanATT(vLane, vMinDAC, self._maxVDAC[vLane], self._maxATT[vLane])

        # record the VDAC value of maximum attenuation
        (vATT_ZoomIn,vMaxDAC) = aCalData.items()[-1]

        self.Printf('Parse Calibration Data: \n')
        (vATT,vDAC) = aCalData.items()[0]  # get minimum attenuation, for offset usage
        vATT_Offset = -vATT
        aCalibrateTable = collections.OrderedDict()
        vIndex = 0
        for (vATT_ZoomIn,vDAC) in aCalData.items():
            vATT_ZoomIn += vATT_Offset
            vATT = float(vATT_ZoomIn)/100.0
            self.Printf('   %4d:   ATT: %5.2fdB/%.4X    VDAC: %.4X' % (vIndex, vATT, vATT_ZoomIn, vDAC))

            if vATT_ZoomIn not in aCalibrateTable:
                aCalibrateTable[vATT_ZoomIn] = vDAC
                vIndex += 1
            else:
                self.Printf('   (ignored)')

            self.Printf('\n')

        if not bDryRun:
            vLutStart   = 0x70
            vLutEnd     = 0x7B
            vLutSizeMax = (vLutEnd-vLutStart+1)*0x80

            self.Printf('Generate LUT Contents ...... ')
            LUT_HEADER_SIZE = 16
            LUT_INDEX_SIZE  = 4
            vLUTLen = LUT_HEADER_SIZE + len(aCalibrateTable)*LUT_INDEX_SIZE
            vLutPageCount = (vLUTLen+0x7F)//0x80
            vLUTLen = vLutPageCount*0x80
            aLUTBuf = [0x00 for i in range(0x80*vLutPageCount)]
            aLUTBuf[0] = (vWavelength>>8)&0xFF
            aLUTBuf[1] = (vWavelength>>0)&0xFF
            aLUTBuf[2] = (vWavelengthMin>>8)&0xFF
            aLUTBuf[3] = (vWavelengthMin>>0)&0xFF
            aLUTBuf[4] = (vWavelengthMax>>8)&0xFF
            aLUTBuf[5] = (vWavelengthMax>>0)&0xFF
            aLUTBuf[6] = (len(aCalibrateTable)>>8)&0xFF
            aLUTBuf[7] = (len(aCalibrateTable)>>0)&0xFF
            aLUTBuf[8] = vLutPageCount
            aLUTBuf[9] = int(round(vMinATT*100.0))
            vLUTIndex = 0
            for (vATT,vDAC) in aCalibrateTable.items():
                aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+0] = (vATT>>8)&0xFF
                aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+1] = (vATT>>0)&0xFF
                aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+2] = (vDAC>>8)&0xFF
                aLUTBuf[LUT_HEADER_SIZE+vLUTIndex*LUT_INDEX_SIZE+3] = (vDAC>>0)&0xFF
                vLUTIndex += 1
            if vLUTLen > vLutSizeMax:
                self.Printf('Fail.')
                raise Exception('LUT Oversize!')
            self.Printf('Done. (LutSize[%.4X])\n' % vLUTLen)

            self.Printf('Write LUT Contents ......... ')
            self._i2cm.SetWriteDelay(40)
            for vPage in range(vLutPageCount):
                self.SwitchPage(vLutStart+vPage)
                self.Write(0x80, aLUTBuf[vPage*0x80:(vPage+1)*0x80])
            self._i2cm.SetWriteDelay(0)
            self.Printf('Done.\n')

        self.Printf('Set DUT into Normal-Mode ... ')
        self._i2cm.SetWriteDelay(40)
        self.SwitchPage(0x81)
        self.WriteBit(0x80, 0, 1)
        self._i2cm.SetWriteDelay(0)
        self.Printf('Done.\n')

    def do_calibrate(self, args):
        'calibrate <wavelength> {--dry-run} --- Calibrate Specific Wavelength for VOA'

        # argument check
        try:
            if len(args) == 1:
                vWavelength = ToInt(args[0])
                bDryRun = False
            elif len(args) == 2:
                vWavelength = ToInt(args[0])
                if args[1] == '--dry-run':
                    bDryRun = True
                else:
                    raise Exception()
            else:
                raise Exception()
        except:
            self.Printf(' (Invalid Input Arguments)\n')
            return False

        aWavelengthTable = {
            1310: (1270,1330),
            1550: (1510,1560),
        }
        if vWavelength not in aWavelengthTable:
            raise Exception('Unsupported Wavelength!')

        # re-connect RDI
        self._rdi.Connect()

        # start log recording
        if bDryRun:
            self.LogStart('scan-%dnm-' % vWavelength)
        else:
            self.LogStart('calibrate-%dnm-' % vWavelength)

        self.Printf('Get DUT VOA Configuration ... ')
        self._darkVOA = []
        self._maxATT  = []
        self._minVDAC = []
        self._maxVDAC = []
        self.SwitchPage(0x81)
        self._darkVOA.append(self.ReadBit(0x80,1))
        self._maxATT.append (self.Read(0x81))
        self._minVDAC.append(ListToUint(self.Read(0x82,2)))
        self._maxVDAC.append(ListToUint(self.Read(0x84,2)))
        self.Printf('Done.\n')
        vLane = 0
        self.Printf(' %s-VOA,'         % ('Bright','Dark')[self._darkVOA[vLane]])
        self.Printf(' MaxATT=%.2fdB,'  % (self._maxATT[vLane]))
        self.Printf(' MinVDAC=%.4X,'   % (self._minVDAC[vLane]))
        self.Printf(' MaxVDAC=%.4X\n'  % (self._maxVDAC[vLane]))

        (vWavelengthMin, vWavelengthMax) = aWavelengthTable[vWavelength]
        self.calibrate(vLane, vWavelength, vWavelengthMin, vWavelengthMax, bDryRun)

        if not bDryRun:
            self.Printf('Record Calibration Time ... ')
            sTime = time.strftime("%Y%m%d-%H%M%S", time.localtime())
            self._i2cm.SetWriteDelay(40)
            self.SwitchPage(0x80)
            self.Write(0xF0, list(sTime))
            self._i2cm.SetWriteDelay(0)
            self.Printf('Done. (%s) \n' % sTime)

        # end log recording
        self.LogEnd()

        if not bDryRun:
            self.Printf(' Upload Calibration Data ............... ')
            self._uploadCalData()

            self.Printf('\n Reboot DUT  ........................... ')
            self.Reboot()
            self.Printf('Done.\n')

        self.Printf('\n (Done)\n')
        return False
