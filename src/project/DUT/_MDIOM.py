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
 *   CLI(Command Line Interface) for Instrument: MDIOM
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

from instrument.mdiom.cmd import CLI as _CLI

WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 128 # bytes


class PROJECT_CMD(_CLI):
    def preloop(self,
                vWriteDelayMs=WRITE_DELAY_MS,
                vWriteMaxLen=WRITE_MAX_LEN):
        _CLI.preloop(self, vWriteDelayMs, vWriteMaxLen)
        self._rdi = None
        self.do_mdiom_s('')
