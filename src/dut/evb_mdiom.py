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
 *    DUT-EVB-MDIOM library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from .cfp import PROJECT_CMD as _DUT


class PROJECT_CMD(_DUT):
    def preloop(self,
                vDutAddr=0xFFFFFFFF, vWriteDelayMs=0, vWriteMaxLen=128,
                sName='DUT-EVB-MDIOM', sMemmap=None):
        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen,
                     sName, sMemmap, 0, 0)

    def EnterPwd(self, vPwd):
        self.Write(0x7B, UintToList(vPwd,32,8))
        time.sleep(0.05)

    def SwitchPage(self, vPage):
        self.Write(0x7F, [vPage])
        time.sleep(0.05)

    def Reboot(self, vPwd=0xE37A97A2):
        try:
            self.EnterPwd(vPwd)
        except:
            pass

    def GetStateMachine(self):
        return _DUT.GetStateMachine(self,0x7D)

    def GetVendorName(self):
        return _DUT.GetVendorName(self,0x10)

    def GetVendorPN(self):
        return _DUT.GetVendorPN(self,0x20)

    def GetVendorSN(self):
        return _DUT.GetVendorSN(self,0x30)

    def GetDateCode(self):
        # unsupported by EVB
        return "(N/A)"

    def SetVendorName(self, sVN):
        self.SwitchPage(0x83)
        _DUT.SetVendorName(self,sVN,0x90)

    def SetVendorPN(self, sPN):
        self.SwitchPage(0x83)
        _DUT.SetVendorPN(self,sPN,0xA0)

    def SetVendorSN(self, sSN):
        self.SwitchPage(0x83)
        _DUT.SetVendorSN(self,sSN,0xB0)

    def SetDateCode(self, sDate):
        # unsupported by EVB
        pass

    def GetDDM(self):
        return None

    def GetStatus(self):
        return None

    def do_m(self, args):
        'm --- Monitor EVB Run-Time Information'

        vStateMachine = self.GetStateMachine()
        vDDM          = self.GetDDM()
        vSTAT         = self.GetStatus()

        self.Printf('\n')
        self.Printf('State Machine: %s-State\n' % vStateMachine)

        # TBD

        return self.CMD_RESULT_DONE
