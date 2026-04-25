"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2017-2019     TAC-GENRAY INC.      All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Common library: VT-NETVT.
 * HISTORY:
 *   2019.10.25        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys

import clr
clr.AddReference('System')
from System import Console as console
from System import ConsoleColor as consoleColor


class Terminal(object):
    def __init__(self):

        self.aColorDict = {
            'black'       : consoleColor.Black,
            'white'       : consoleColor.White,

            'gray'        : consoleColor.Gray,
            'darkgray'    : consoleColor.DarkGray,
            'lightgray'   : consoleColor.Gray,

            'red'         : consoleColor.Red,
            'darkred'     : consoleColor.DarkRed,
            'lightred'    : consoleColor.Red,

            'blue'        : consoleColor.Blue,
            'darkblue'    : consoleColor.DarkBlue,
            'lightblue'   : consoleColor.Blue,

            'green'       : consoleColor.Green,
            'darkgreen'   : consoleColor.DarkGreen,
            'lightgreen'  : consoleColor.Green,

            'cyan'        : consoleColor.Cyan,
            'darkcyan'    : consoleColor.DarkCyan,
            'lightcyan'   : consoleColor.Cyan,

            'magenta'     : consoleColor.Magenta,
            'darkmagenta' : consoleColor.DarkMagenta,
            'lightmagenta': consoleColor.Magenta,

            'yellow'      : consoleColor.Yellow,
            'darkyellow'  : consoleColor.DarkYellow,
            'lightyellow' : consoleColor.Yellow,

            # deprecated color
            'brown'       : consoleColor.Magenta,
        }

    def clearScreen(self):
        console.Clear()

    def clearEOL(self):
        (vCursorLeft,vCursorTop) = self.getCursorPosition()
        vFillCount = console.BufferWidth - console.CursorLeft;
        self.write(' '*vFillCount)
        self.setCursorPosition(vCursorLeft,vCursorTop)

    def getCursorPosition(self):
        return (console.CursorLeft, console.CursorTop)

    def setCursorPosition(self, vCursorLeft, vCursorTop):
        console.SetCursorPosition(vCursorLeft, vCursorTop)

    def write(self, sMsg):
        console.Write(sMsg)

    def isKeyAvailable(self):
        return console.KeyAvailable

    def getKey(self):
        return console.ReadKey(True).KeyChar

    def setColorForground(self, vColor):
        console.ForegroundColor = self.aColorDict[vColor.lower()]

    def setColorBackground(self, vColor):
        console.BackgroundColor = self.aColorDict[vColor.lower()]

    def saveCursorPosition(self):
        (self._cursorLeft, self._cursorTop) = self.getCursorPosition()

    def restoreCursorPosition(self):
        self.setCursorPosition(self._cursorLeft, self._cursorTop)
