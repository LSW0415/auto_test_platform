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
 *   2022.05.26        Karl.Ren          Create
 *
******************************************************************************
"""

from instrument.i2cm.cmd import CLI as _CLI
from device.dsp.credo.dove100 import DOVE as _API

WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 128   # bytes

PROJECT_CFG_MAP = {
    'NAME'    : 'Dove_1p0',
    'REG_MAP' : 'Dove100_1p0_reg.txt',
    'SCRIPT'  : 'Dove100_1.0_PHY_Mode_reduced_02262021.txt',
    'DOVE_FW' : 'Dove100.lz4e.fw.777614.04122022.bin',
    'TP_MAP'  : 'tp_vcocap_capture.txt',
    'PHY'     : 0x06
}

class PROJECT_CMD(_CLI, _API):
    def preloop(self,
                vWriteDelayMs=WRITE_DELAY_MS,
                vWriteMaxLen=WRITE_MAX_LEN):
        _CLI.preloop(self, vWriteDelayMs, vWriteMaxLen)
        self._rdi = None
        self.do_i2cm_s('')
        _API.preloop(self, self._i2cm, PROJECT_CFG_MAP)