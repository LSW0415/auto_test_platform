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
 *   2017.09.18         Jack.Yao          Create
 *
******************************************************************************
"""

import time
import _thread
from common.converter import *
from dut.sfp import PROJECT_CMD as _RDI_CMD

LDTempSet = 0x1745


def threadA(self, no, interval):
    while True:

        self.Printf('\n ------------  TEC Monitor Procedure  -------------\n\n')

        self.SwitchPage(0xC0)

        #get LD temperature
        vTmp = self.Read(0x8A, 2)
        ldTemp = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
        self.Printf(' LD temperature: %04X  (%.3f DegC)\n' % (ldTemp, ldTemp/256.0))

        if (self.Read(0x8E) & 0x01) == 1:
            self.Printf('\n --- TEC Locked   ---\n')
        else:
            self.Printf('\n --- TEC Unlocked ---\n')

        #switch page 0x80
        self.Write(0x7F, 0x80)
        #get current lDTemp set
        vTmp = self.Read(0xB9, 2)
        currentLDTempSet = (((vTmp[0] & 0xFF) << 8) | (vTmp[1] & 0xFF))
        self.Printf('\n currentLDTempSet : %04X\n' %  currentLDTempSet)

        if LDTempSet != currentLDTempSet:
            self.Printf('\n LDTempSet -> old:%04X new:%04X\n' % (currentLDTempSet, LDTempSet))
            vTmpSet = [(LDTempSet>>8)&0xFF, (LDTempSet>>0)&0xFF]
            self.Write(0xB9, vTmpSet)
        else:
            self.Printf(' '*79 + '\n')
            self.Printf(' '*79 + '\n')

        time.sleep(0.75)

def threadB(self, no, interval):
    while True:
        try:
            sIn = self.ReadLine('')
            if sIn != '':
                global LDTempSet
                LDTempSet = int('0x'+sIn, 16)
        except:
            pass


class PROJECT_CMD(_RDI_CMD):
    def preloop(self):
        _RDI_CMD.preloop(self, vWriteDelayMs=10)

    def do_Test_TEC_PID(self, args):
        'Test_TEC_PID --- Test TEC PID'

        # enable PID for TEC
        #  switch page 0x80
        # self.SwitchPage(0x80)
        # self._i2cm.Write(self._dutAddr, 0xB8, 0x01)

        _thread.start_new_thread(threadA, (self,1,1))
        _thread.start_new_thread(threadB, (self,2,2))

        while True:
            pass

        return False
