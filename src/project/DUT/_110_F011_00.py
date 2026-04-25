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
from dut.evb_mdiom import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000000},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,0],
             1:[0,1],
             2:[0,2],
             3:[0,3],
             4:[0,4],
             5:[0,5],
             6:[0,6],
             7:[0,7]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': { 0:[0, 0],
              1:[0, 1],
              2:[0, 2],
              3:[0, 3],
              4:[0, 4],
              5:[0, 5],
              6:[0, 6],
              7:[0, 7],
              8:[0, 8],
              9:[0, 9],
             10:[0,10],
             11:[0,11],
             12:[0,12],
             13:[0,13],
             14:[0,14],
             15:[0,15]},
}


class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, vDutAddr=0x1F1F, sName='400G-BERT')
        _DSP.preloop(self, PROJECT_HW_MAP)
