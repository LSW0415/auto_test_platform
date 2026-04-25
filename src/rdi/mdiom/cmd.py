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
 *    RDI(Remote Debug Interface) Command Shell related. (for MDIO Interface)
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

from . import rdi
from ..i2cm.cmd import RDI_CMD as _RDI


class RDI_CMD(_RDI):
    def preloop(self, vInterface, vDutAddr, bCMIS):
        self._rdi = rdi.RDI(vInterface, vDutAddr, bCMIS)
        self.preinit()

    def preinit(self):
        self._rdi_MEM    = rdi.MEM(self._rdi)
        self._rdi_GPIO   = rdi.GPIO(self._rdi)
        self._rdi_ADC    = rdi.ADC(self._rdi)
        self._rdi_VDAC   = rdi.VDAC(self._rdi)
        self._rdi_IDAC   = rdi.IDAC(self._rdi)
        self._rdi_I2CM   = rdi.I2CM(self._rdi)
        self._rdi_MDIOM  = rdi.MDIOM(self._rdi)
        self._rdi_SPIM   = rdi.SPIM(self._rdi)
        self._rdi_EEPROM = rdi.EEPROM(self._rdi)
        self._rdi_UDF    = rdi.UDF(self._rdi)
        self._rdi_SYS    = rdi.SYS(self._rdi)
        self.stderr_pop()
        self.register_cmd()
