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
 *    RDI(Remote Debug Interface) related. (for MDIO Interface)
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import time
from common import converter
from ..i2cm.rdi import RDI    as _RDI
from ..i2cm.rdi import MEM    as _MEM
from ..i2cm.rdi import GPIO   as _GPIO
from ..i2cm.rdi import ADC    as _ADC
from ..i2cm.rdi import VDAC   as _VDAC
from ..i2cm.rdi import IDAC   as _IDAC
from ..i2cm.rdi import I2CM   as _I2CM
from ..i2cm.rdi import MDIOM  as _MDIOM
from ..i2cm.rdi import SPIM   as _SPIM
from ..i2cm.rdi import EEPROM as _EEPROM
from ..i2cm.rdi import UDF    as _UDF
from ..i2cm.rdi import SYS    as _SYS


class RDI(_RDI):
    'RDI related API'

    def __init__(self, vInterface, vDutAddr=0x0001, bCMIS=False):
        'RDI Init'

        # check whether DUT is standard CFP
        self._standardCFP = True
        if ((vInterface._name.find('EVB') > 0) or
            (vInterface.Read(vDutAddr,0x00) == 0xFF)):
            self._standardCFP = False

        _RDI.__init__(self, vInterface, vDutAddr, vCellBitWidth=16, bCMIS=bCMIS)

    def Read(self, vOffset, vLen=1):
        'RDI Read'

        if self._standardCFP:
            vOffset |= 0x9F00
        return self._if.Read(self._dutAddr, vOffset, vLen)

    def Write(self, vOffset, aBuf):
        'RDI Write'

        if self._standardCFP:
            vOffset |= 0x9F00
        self._if.Write(self._dutAddr, vOffset, aBuf)

    def EnterPwd(self, vPwd):
        'RDI Enter Password'

        if self._standardCFP:
            aPwd = [(vPwd>>16)&0xFFFF, (vPwd>>0)&0xFFFF]
            self.Write(0x9F7D, aPwd)
            time.sleep(0.01)
        else:
            _RDI.EnterPwd(self, vPwd)


class MEM(_MEM):
    def __init__(self, vRDI):
        _MEM.__init__(self, vRDI)


class GPIO(_GPIO):
    def __init__(self, vRDI):
        _GPIO.__init__(self, vRDI)


class ADC(_ADC):
    def __init__(self, vRDI):
        _ADC.__init__(self, vRDI)


class VDAC(_VDAC):
    def __init__(self, vRDI):
        _VDAC.__init__(self, vRDI)


class IDAC(_IDAC):
    def __init__(self, vRDI):
        _IDAC.__init__(self, vRDI)


class I2CM(_I2CM):
    def __init__(self, vRDI):
        _I2CM.__init__(self, vRDI)

        # Instrument Key
        self.InstrumentKey = 'MDIOM-RDI-I2CM'


class MDIOM(_MDIOM):
    def __init__(self, vRDI):
        _MDIOM.__init__(self, vRDI, 1)

        # Instrument Key
        self.InstrumentKey = 'MDIOM-RDI-MDIOM'


class SPIM(_SPIM):
    def __init__(self, vRDI):
        _SPIM.__init__(self, vRDI)

        # Instrument Key
        self.InstrumentKey = 'MDIOM-RDI-SPIM'


class EEPROM(_EEPROM):
    def __init__(self, vRDI):
        _EEPROM.__init__(self, vRDI)

        # Instrument Key
        self.InstrumentKey = 'MDIOM-RDI-EEPROM'


class UDF(_UDF):
    def __init__(self, vRDI):
        _UDF.__init__(self, vRDI)


class SYS(_SYS):
    def __init__(self, vRDI):
        _SYS.__init__(self, vRDI)
