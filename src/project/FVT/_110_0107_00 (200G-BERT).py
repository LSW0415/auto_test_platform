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
 *   2018.03.21         Panda.Xiong         Create
 *
******************************************************************************
"""

import time
from common.converter import *
from dut.qsfp import PROJECT_CMD as _RDI_CMD
from plugin.ber._200g import BER as _BER


class PROJECT_CMD(_RDI_CMD,_BER):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=4, vTotalLineLane=4, sName='2CH-QSFP28')
        _BER.preloop(self,
                     vLineLaneBitmap=0x0F, vHostLaneBitmap=0x0F,
                     vDutMaxReadyTime=3,   vEdMaxReadyTime=3,
                     sName='2CH-QSFP28')
