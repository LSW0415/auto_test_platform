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
 *    DUT-QDD library.
 * HISTORY:
 *   2019.12.04        Panda.Xiong          Create
 *
******************************************************************************
"""

from ._cmis import PROJECT_CMD as _DUT


class PROJECT_CMD(_DUT):
    def preloop(self,
                vDutAddr=0xA0, vWriteDelayMs=0, vWriteMaxLen=8,
                sName='DUT-QDD', sMemmap=None,
                vTotalHostLane=8, vTotalLineLane=8):
        _DUT.preloop(self, vDutAddr, vWriteDelayMs, vWriteMaxLen,
                     sName, sMemmap, vTotalHostLane, vTotalLineLane)
