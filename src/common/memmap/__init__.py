"""
 ******************************************************************************
 * COPYRIGHT:
 *   Panda.Xiong (yaxi1984@gmail.com)
 * DESCRIPTION:
 *    Common library: Memmap
 * HISTORY:
 *   2016/01/28        Panda.Xiong           Create
******************************************************************************
"""

import os
import sys

# get package directory
__package_dir__ = os.path.split(os.path.realpath(__file__))[0]

# #############################################################################
#  Porting Part
# #############################################################################

# define all export modules
__all__ = ['accesser']

from common import logger


def parse(memmap_name, log_level=logger.WARN):
    'Memmap Parse API'

    from . import parser
    return parser.Parser(memmap_name, log_level=log_level)
