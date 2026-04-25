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
 *    Common library: VT (Virtual Terminal).
 * HISTORY:
 *   2019.10.25        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import sys
import re
import time
from common.converter import *
from ._interface import *

import tkinter as tk


class VT(object):

    def __init__(self, sType='netvt'):
        '''Virtual Terminal Definition:
        <sType> : Specified Working Terminal Type, Supported Type List: (use '|' to concatenate multiple type name)
                   'netvt'      : Standard Windows .Net Console; (default)
        '''

        # supported color list
        self.aColorList = (
            'black',   'white',
            'gray',    'darkgray',    'lightgray',
            'red',     'darkred',     'lightred',
            'blue',    'darkblue',    'lightblue',
            'green',   'darkgreen',   'lightgreen',
            'cyan',    'darkcyan',    'lightcyan',
            'magenta', 'darkmagenta', 'lightmagenta',
            'yellow',  'darkyellow',  'lightyellow',

            # deprecated color
            'brown',
        )
        self.aCombinedColorList = {
            'NORMAL' : 'lightgray|black',
            'WHITE'  : 'black|lightgray',
            'RED'    : 'white|lightred',
            'GREEN'  : 'white|lightgreen',
            'YELLOW' : 'black|lightyellow',
            'MAGENTA': 'white|magenta',
        }

        self._terminal = []
        typeList = sType.split('|')
        for name in typeList:
            if name == 'netvt':
                terminal = netvt.Terminal()
            else:
                raise Exception('Unsupported VT Type "%s"!' % name)
            self._terminal.append(terminal)

        self.text_widget = None
    
    def set_text_widget(self, text_widget):
        self.text_widget = text_widget

    def write(self, sMsg):
        for terminal in self._terminal:
            terminal.write(sMsg)

        if self.text_widget is not None:
            self.text_widget.insert(tk.END, sMsg)
            self.text_widget.see(tk.END)

    def readLine(self):
        cmdBuf = []
        while True:
            vKey = self.ReadKey()
            if vKey == -1:
                continue

            if (vKey >= '\x20') and (vKey < '\x7F'):
                self.write('%c' % vKey)
                cmdBuf.append(vKey)
            else:
                # enter
                if (vKey == '\r') or (vKey == '\n'):
                    self.write(os.linesep)
                    break

                # backspace
                elif vKey == '\b':
                    if len(cmdBuf) > 0:
                        cmdBuf.pop()
                        self.write('\b \b')

                # CTRL+Z/U, clear command buffer
                elif (vKey == '\x15') or (vKey == '\x1A'):
                    while len(cmdBuf) > 0:
                        cmdBuf.pop()
                        self.write('\b \b')

                # unprintable character, do nothing
                else:
                    pass

        # join command buffer to command string, and remove redundant space
        return ''.join(cmdBuf).strip()

    def ReadKey(self, waitTimeMs=None):
        '''
            Read User Input Key from VT.
             <waitTimeMs>: =0,    wait forever;
                           =None, no wait;               (return -1 for no key input)
                           >0,    wait millisecond time; (return -1 for no key input)
        '''

        if waitTimeMs == 0:
            while True:
                for terminal in self._terminal:
                    if terminal.isKeyAvailable():
                        return terminal.getKey()
        elif waitTimeMs == None:
            for terminal in self._terminal:
                if terminal.isKeyAvailable():
                    return terminal.getKey()
        elif waitTimeMs > 0:
            for elaspedTime in range(0, waitTimeMs, 10):
                for terminal in self._terminal:
                    if terminal.isKeyAvailable():
                        return terminal.getKey()
                time.sleep(0.01)

        return -1

    def Clear(self, vType=0):
        '''Clear Screen
        <vType>: =0, Clear entire screen;
                 =1, Clear current cursor to the end of this line;
        '''

        for terminal in self._terminal:
            if vType == 0:
                terminal.clearScreen()
            elif vType == 1:
                terminal.clearEOL()
            else:
                raise Exception('Unsupported Clear Type %d!' % vType)

    def SaveCursorPosition(self):
        for terminal in self._terminal:
            terminal.saveCursorPosition()

    def RestoreCursorPosition(self):
        for terminal in self._terminal:
            terminal.restoreCursorPosition()

    def SetColorForground(self, vColor):
        if vColor in self.aColorList:
            for terminal in self._terminal:
                terminal.setColorForground(vColor)

    def SetColorBackground(self, vColor):
        if vColor in self.aColorList:
            for terminal in self._terminal:
                terminal.setColorBackground(vColor)

    def Write(self, sMsg, bHighlight=False):
        # bHighlight: True/False, or [ForColor|BackColor]
        vForColor  = 'lightgray'
        vBackColor = 'black'
        if isinstance(bHighlight, (bool,int)):
            (vForColor,vBackColor) = (vBackColor,vForColor)
        elif isinstance(bHighlight, str):
            if bHighlight in self.aCombinedColorList:
                bHighlight = self.aCombinedColorList[bHighlight]
            ssColor = re.split(r'[|/.,;#+-:]', bHighlight)
            if len(ssColor) == 1:
                # only ForColor is provided
                vForColor = ssColor[0]
                if not vForColor in self.aColorList:
                    # invalid HighLight color, use default color
                    (vForColor,vBackColor) = (vBackColor,vForColor)
            elif len(ssColor) == 2:
                # ForColor/BackColor is provided
                vForColor  = ssColor[0]
                vBackColor = ssColor[1]
                if not ((vForColor in self.aColorList) and  (vBackColor in self.aColorList)):
                    # invalid HighLight color, use default color
                    (vForColor,vBackColor) = (vBackColor,vForColor)
            else:
                # invalid HighLight color, use default color
                (vForColor,vBackColor) = (vBackColor,vForColor)

        if bHighlight != False:
            self.SetColorForground(vForColor)
            self.SetColorBackground(vBackColor)
        self.write(sMsg)
        if bHighlight != False:
            self.SetColorForground('lightgray')
            self.SetColorBackground('black')

    def WriteLine(self, sMsg, bHighlight=False):
        self.Write(sMsg+os.linesep, bHighlight)

    def ReadLine(self, sMsg=None, bHighlight=False):
        if sMsg != None:
            self.Write(sMsg, bHighlight)
        return input('')    #当 input() 函数被调用时，程序会暂停并等待用户在命令行或控制台中输入一些文本，然后按下回车键。
