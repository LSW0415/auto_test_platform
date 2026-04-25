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
 *    EVB library.
 * HISTORY:
 *   2019.01.11        Panda.Xiong          Create
 *
******************************************************************************
"""

from ._interface import EVB as _EVB


class EVB(_EVB):
    def __init__(self, vInterface, vAddr=0xFF, sMemmap=None, sName='110-F012-00'):
        _EVB.__init__(self, vInterface, vAddr, sMemmap, sName)
