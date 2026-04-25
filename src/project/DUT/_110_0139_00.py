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
 *   2020.12.31         Jack.Yao         Create
 *
******************************************************************************
"""

from device.dsp.inphi.alcor import Alcor as _DSP
from dut.qsfp import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,0]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': {0:[0,0],
             1:[0,1],
             2:[0,2],
             3:[0,3]},
}

class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=4, vTotalLineLane=1, sName=' ')
        _DSP.preloop(self, PROJECT_HW_MAP)
