"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2022      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2022.12.02         Jack.Yao         Create
 *
******************************************************************************
"""

from device.dsp.inphi.spicaplus import SpicaPlus as _DSP
from dut.qdd import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000,1:0x00000001},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,1],
             1:[0,2],
             2:[0,3],
             3:[0,4],
             4:[0,5],
             5:[0,6],
             6:[0,7],
             7:[0,8]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': {0:[0,1],
             1:[0,2],
             2:[0,3],
             3:[0,4],
             4:[0,5],
             5:[0,6],
             6:[0,7],
             7:[0,8],},
}

class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=8, sName=' ')
        _DSP.preloop(self, PROJECT_HW_MAP)
