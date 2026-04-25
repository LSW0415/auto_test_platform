"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2019      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    CLI(Command Line Interface) for remote diagnostic usage.
 * HISTORY:
 *   2019.06.10        Panda.Xiong          Create
 *
******************************************************************************
"""

from device.cdr.m38053 import M38053 as _CDR
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD


class PROJECT_CMD(_RDI_CMD,_CDR):
    def preloop(self):
        _RDI_CMD.preloop(self, sName='CDR-')
        _CDR.preloop(self, self._rdi_I2CM)
