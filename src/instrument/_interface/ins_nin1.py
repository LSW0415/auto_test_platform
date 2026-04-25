"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2020       TAC-GENRAY INC.       All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Instrument-Nin1 Library. (Self-Made)
 * HISTORY:
 *   2020.04.23        Panda.Xiong          Create
 *
******************************************************************************
"""

from common.converter import *
from common.utility   import *
from dut._interface   import PWD
from dut.inst import Instrument as _INSTRUMENT


class Instrument(_INSTRUMENT):
    'Instrument-Nin1 Driver'

    def __init__(self, vInstrument, sType, sName):
        'Instrument-Nin1 Init Driver'

        self._ifRev = 0
        self._type  = sType
        _INSTRUMENT.__init__(self, vInstrument, 0xFFFFFFFF, sType)  # 0xFFFFFFFF是为了匹配TEC  后续需要针对其他设备做适配

        # interface version
        # 需要根据固件版本进行更新，不然会报错“Unsupported Instrument Firmware Detected!”
        self._aInterfaceTable = {
            #   FwId         Rev  Addr
            '110-F001-00' :  (0,  0xA2),
            '110-F001-10' :  (1,  0xFF),
            '110-F001-20' :  (2,  0xFF),
            '110-F001-21' :  (2,  0xFF),
            '110-F014-30' :  (0,  0xFFFFFFFF),
            '110-F060-00' :  (0,  0xFFFFFFFF),
            '110-F061-00' :  (0,  0xFFFFFFFF),
            '110-F045-20' :  (0,  0xFFFFFFFF),
            'AAAA-AAAA-A' :  (0,  0xFFFFFFFF),
            '110-F014-20' :  (0,  0xFFFFFFFF),
            '110-F014-31' :  (0,  0xFFFFFFFF),
            '110-F014-40' :  (0,  0xFFFFFFFF),
            '110-F023-00' :  (2,  0xFFFFFFFF),
            '110-F047-10' :  (0,  0xFFFFFFFF),
            '110-F058-00' :  (0,  0xFFFFFFFF),
        }

        # check firmware
        self.EnterPwd(PWD.FACTORY)
        sFwId = self.GetFwId()
        # print('Instrument Firmware: %s' % sFwId)
        if sFwId not in self._aInterfaceTable:
            raise Exception('Unsupported Instrument Firmware Detected!')
        (self._ifRev,self._dutAddr) = self._aInterfaceTable[sFwId]
        if self.Read(0x79) != self._ifRev:
            raise Exception('Unmatched Instrument Interface Version Detected! Expected[%d] Actual[%d]' %
                            (self._ifRev, self.Read(0x79)))
        self._log.Debug('Instrument: InterfaceRev[%d], DutAddr[0x%.2X]' %
                         (self._ifRev,self._dutAddr))

        # check whether instrument is ready
        if not self.Probe():
            raise Exception('Instrument Communication Failed!')
        if self._ifRev == 0:
            # rev0
            if self.readBit(0xFFFFFFFF,0x74,7) == 0:
                raise Exception('Instrument is Not Ready!')
        else:
            if self.ReadBit(0x74,7) == 0:
                raise Exception('Instrument is Not Ready!')

        # get exact instrument type
        if self._ifRev == 0:
            # rev0
            sPN = self.getVendorPN()
            if sPN in ['Instrument-Nin1', 'OSW', 'VOA', 'OPM']:
                # legacy instrument, get instrument type head

                if sPN == 'Instrument-Nin1':
                    sPN = self.GetVendorSN()

                if sPN.find('-'):
                    self._type = sPN.split('-')[0]
                elif sPN.find('_'):
                    self._type = sPN.split('_')[0]
                else:
                    if sPN in ['OSW', 'VOA', 'OPM']:
                        self._type = sPN
                    else:
                        raise Exception('Unsupported Instrument Type-Head Detected!')

                # get exact instrument type
                if self._type == 'OSW':
                    # check OSW category, to get OSW type
                    self.EnterPwd(PWD.FACTORY)
                    self.SwitchPage(0x80)
                    vOswCategory = self.ReadBit(0x80,0,3)
                    if vOswCategory == 0x0:
                        # 1x2 OSW
                        self._type = 'OSW-6101A'
                    elif vOswCategory == 0x1:
                        # 2x2 OSW
                        self._type = 'OSW-6102A'
                    elif vOswCategory == 0x2:
                        # 1x4 OSW
                        self._type = 'OSW-6103A'
                    else:
                        self.SwitchPage(0x00)
                        self.EnterPwd(0x00000000)
                        raise Exception('Unsupported Instrument Type Detected!')
                    self.SwitchPage(0x00)
                    self.EnterPwd(0x00000000)
                elif self._type == 'VOA':
                    self._type = 'VOA-6100A'
                elif self._type == 'OPM':
                    # check wavelength, to get OPM type
                    vWavelengthCH1 = ListToUint(self.Read(0x5A,2))
                    if vWavelengthCH1 == 1300:
                        self._type = 'OPM-7100A'
                    elif vWavelengthCH1 in [1290,1291]:
                        self._type = 'OPM-8100A'
                    else:
                        raise Exception('Unsupported Instrument Type Detected!')
                else:
                    raise Exception('Unsupported Instrument Type Detected!')
            else:
                self._type = sPN
        else:
            self._type = self.getVendorPN()
        self._log.Debug('Instrument Detected: "%s"' % self._type)
