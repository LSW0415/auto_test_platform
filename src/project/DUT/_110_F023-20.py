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

from device.dsp.inphi.porrima import Porrima as _DSP
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD

PROJECT_HW_MAP = {
    # die list
    'die' : {0:0x00000100,
             1:0x00000000},

    # lane map: line side
    #  logLane:[die,phyLane]
    'line': {0:[0,0],
             1:[0,1],
             2:[0,2],
             3:[0,3],
             4:[1,0],
             5:[1,1],
             6:[1,2],
             7:[1,3]},

    # lane map: host side
    #  logLane:[die,phyLane]
    'host': { 0:[0,0],
              1:[0,1],
              2:[0,2],
              3:[0,3],
              4:[0,4],
              5:[0,5],
              6:[0,6],
              7:[0,7],
              8:[1,0],
              9:[1,1],
             10:[1,2],
             11:[1,3],
             12:[1,4],
             13:[1,5],
             14:[1,6],
             15:[1,7]},
}


class PROJECT_CMD(_RDI_CMD,_DSP):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='2CH-QDD-BERT')
        _DSP.preloop(self, PROJECT_HW_MAP)
