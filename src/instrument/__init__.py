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
 *    Instrument library.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import clr
import os
from ctypes import *
from . import bridge

# import instrument library
clr.AddReference('Genray.Lib.Instrument')
from Genray.Lib.Instrument import *


# define all export modules
__all__ = ['_interface', 'bridge', 'i2cm', 'mdiom', 'opm', 'osc', 'osw', 'voa', 'smu', 'TEC','bert', 'oven']


class Instrument(object):
    def __init__(self):
        self.Init()

    def Init(self):
        'Initialize for Instrument driver'

        self._bridge = bridge.Init()

        # ATE instrument internal initialization
        DeviceManager.Manager.Initialize()

    def DeviceConfig(self):
        'Show Device Config Center'

        # show ATE instrument config center
        DeviceManager.Manager.ShowConfigCenter()

        # re-init Instrument
        self.Init()
