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
 *    DUT-EVB-I2CM library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common.converter import *
from .sfp import PROJECT_CMD as _DUT

get_temp_info = None

class PROJECT_CMD(_DUT):
    def preloop(self,
                vDutAddr=0xFFFFFFFF, vWriteDelayMs=0, vWriteMaxLen=8,
                sName='DUT-EVB-I2CM', sMemmap=None, isReleaseVersion='Yes', i2cmMemmapPath=None,i2cmMemmapName=None):
        
        global get_temp_info,get_temp_pjc
        
        # isReleaseVersion = get_isRV
        # memmapPath = get_memPath
        # memmapName = get_memName

        (self.get_pjc,self.my_tuple)= _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen,
                     sName, sMemmap, 0, 0, bSFP=False, isReleaseVersion=isReleaseVersion,memmapPath=i2cmMemmapPath,memmapName=i2cmMemmapName)
        
        
        get_temp_info = self.my_tuple
        get_temp_pjc = self.get_pjc

    
    def get_connect(self):
        (get_devSn,get_busCount,get_connect_list) = self.get_pjc.GetActiveMaster(bOnlyDevSN=False)
        get_show_connect_list = []
        for i in get_connect_list:
            get_show_connect_list.append(i)
        return get_show_connect_list
    
    def get_params(self,isRV,memPath,mamName):
        global get_isRV,get_memPath,get_memName
        get_isRV = isRV
        get_memPath = memPath
        get_memName = mamName
        
    def get_connect_info(self):
        self.get_device_info_tuple = get_temp_info
        self.get_temp_pjc = get_temp_pjc
        return (self.get_temp_pjc,self.get_device_info_tuple)

    def get_uid(self):
        return _DUT.GetUID(self)

    def Reboot(self, vPwd=0xE37A97A2):
        try:
            _DUT.Reboot(self,vPwd)
        except:
            pass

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
        _DUT.SetVendorSN(self,sSN,0xB0) #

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
    
    