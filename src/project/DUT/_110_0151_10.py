"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2023      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2023.02.22         Jack.Yao         Create
 *
******************************************************************************
"""

from device.dsp.inphi.atlasone import Atlasone as _DSP
from dut.sfp import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,0]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': {0:[0,0],
             1:[0,1],},
}

class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vTotalHostLane=2, vTotalLineLane=1, sName=' ')
        _DSP.preloop(self, PROJECT_HW_MAP)
