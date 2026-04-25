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
 *    Instrument-Oven library. (TAC-GENRAY TEC-SFP/QSFP)
 * HISTORY:
 *   2020.04.23        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from common.utility import *
from bitstring import *
from dut.inst import Instrument as _INSTRUMENT


class OVEN(_INSTRUMENT):
    'Instrument-Oven Driver'

    def __init__(self, vInstrument, vDutAddr=0xFFFFFFFF, sName='TEC-CHAMBER'):
        'Oven Init Driver'

        # Instrument Key
        self.InstrumentKey = 'OVEN'

        _INSTRUMENT.__init__(self, vInstrument, vDutAddr, sName)

    def GetTEMP(self, bSetTEMP=False):
        'Read Run-Time Temperature (unit of DegC)'

        if bSetTEMP:
            # get set temperature
            aBuf = self.Read(0x50,2)
        else:
            # get run-time temperature
            self.SwitchPage(0x00)
            aBuf = self.Read(0x80,2)

        return ToTemperature(ListToUint(aBuf))

    def SetTEMP(self, vTemperature):
        'Set Target Temperature (unit of DegC)'

        vTemperature = int(round(vTemperature*256))
        vTemperature = BitArray('0x%.4X'%vTemperature).uint # force to uint16_t
        self.Write(0x50, UintToList(vTemperature,16))
        time.sleep(0.1)

    def Enable(self):
        'Enable TEC-Oven'

        self.Write(0x52, 0x0F)
        time.sleep(0.1)

    def Disable(self):
        'Enable TEC-Oven'

        self.Write(0x52, 0x00)
        time.sleep(0.1)
