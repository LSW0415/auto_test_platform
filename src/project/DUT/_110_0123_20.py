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

from device.dsp.inphi.polarisb import PolarisB as _DSP
from dut.cfp import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000,
             1:0x00000001,
             2:0x00000002,
             3:0x00000003,},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,0],
             1:[1,0],
             2:[2,0],
             3:[3,0],},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': {0:[0,0],
             1:[0,1],
             2:[1,0],
             3:[1,1],
             4:[2,0],
             5:[2,1],
             6:[3,0],
             7:[3,1],},
}

class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=8, vTotalLineLane=4, sName='400G-BERT')
        _DSP.preloop(self, PROJECT_HW_MAP)
