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
 *   Common Library: logger (used with DebugView tool)
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import ctypes
from common import converter


DEBUG    = 1
INFO     = 2
WARN     = 3
ERROR    = 4
CRITICAL = 5


class Logger(object):
    """Logger related"""

    def __init__(self, name, level=WARN):
        """logger internal init.

        Args:
            name (str) : logger name;
            level (int) : Logger log level;
        """

        self._name = name
        self.setLevel(level)

    def setLevel(self, level):
        if level not in (DEBUG, INFO, WARN, ERROR, CRITICAL):
            raise ValueError('%s wrong log level' % str(level))

        self._level = level

    def _log(self, level, msg, args):
        if level >= self._level:
            for arg in args:
                msg += converter.ToStr(arg)
            handler = ctypes.windll.kernel32.OutputDebugStringA
            handler.argtypes = [ctypes.c_char_p]
            handler(msg.encode())

    def debug(self, msg, *args):
        self._log(DEBUG, msg, args)

    def info(self, msg, *args):
        self._log(INFO, msg, args)

    def warn(self, msg, *args):
        self._log(WARN, msg, args)

    def error(self, msg, *args):
        self._log(ERROR, msg, args)

    def critical(self, msg, *args):
        self._log(CRITICAL, msg, args)

    def Debug(self, msg, *args):
        self.debug('#debug|%s# %s\n' % (self._name, msg), *args)

    def Info(self, msg, *args):
        self.info('#info|%s# %s\n' % (self._name, msg), *args)

    def Warn(self, msg, *args):
        self.warn('#warn|%s# %s\n' % (self._name, msg), *args)

    def Error(self, msg, *args):
        self.error('#error|%s# %s\n' % (self._name, msg), *args)

    def Critical(self, msg, *args):
        self.critical('#critical|%s# %s\n' % (self._name, msg), *args)
