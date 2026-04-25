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
 *    Common library: CLI.
 *    Created based on python standard library: Cmd.
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *
******************************************************************************
"""

import os
import string
import time
import traceback
from xmlrpc.server import SimpleXMLRPCServer
from common import converter
from common.vt import VT

import tkinter as tk
from tkinter import scrolledtext


class CLI(object):
    prompt     = '>'
    identchars = string.ascii_letters + string.digits + '_'

    # command execute result
    CMD_RESULT_DONE             = 100
    CMD_RESULT_FAIL             = 101
    CMD_RESULT_EMPTY            = 102
    CMD_RESULT_INVALID_CMD      = 103
    CMD_RESULT_INVALID_ARGUMENT = 104
    CMD_RESULT_UNSUPPORT_CMD    = 105
    CMD_RESULT_EXECUTE_TIMEOUT  = 106

    # supported special key
    KEY_NONE  = -1
    KEY_ESC   = '\x1B'
    KEY_ENTER = '\x0D'

    def __init__(self):
        self._vt    = VT()
        self._rdi   = None

        self._vtCache       = ''
        self._vtCacheEnable = False

        self._cmd_dict = {}
        for name in dir(self):
            if name.startswith('do_'):
                self._cmd_dict[name[3:]] = (getattr(self,name), getattr(self,name).__doc__)

                

    def printf(self, sMsg, bHighlight=False):
        if self._vtCacheEnable:
            self._vtCache += sMsg
        
        self._vt.Write(sMsg, bHighlight)
        pass

    def Printf(self, sMsg, bHighlight=False):
        self.printf(sMsg, bHighlight)

    def xmlrpc_ExecCmd(self, line):
        # pre-process command line
        line = self.precmd(line)

        self.Printf('XMLRPC>', bHighlight='black|lightyellow')
        self.Printf(' %s\n' % line)

        # execute command, and caching VT output
        self._vtCache       = ''
        self._vtCacheEnable = True
        self.onecmd(line)
        self._vtCacheEnable = False

        self.postcmd(line)

        # sending VT output to XMLRPC client
        return self._vtCache

    def start_xmlrpc_server(self, sIP, vPort):
        # enable XMLRPC server
        server = SimpleXMLRPCServer((sIP, vPort))
        server.register_introspection_functions()

        # register access methods
        server.register_function(self.xmlrpc_ExecCmd, 'ExecCmd')

        # start XMLRPC server
        try:
            self.Printf('\n')
            self.Printf('   ')
            self.Printf('================================================================================\n', bHighlight='black|lightcyan')
            self.Printf('   ')
            sTmp = '%s:%d' % (sIP,vPort)
            self.Printf('=           RDI-XMLRPC Server is Listening at: %-20s            =\n' % sTmp, bHighlight='black|lightcyan')
            self.Printf('   ')
            self.Printf('================================================================================\n', bHighlight='black|lightcyan')
            self.Printf('\n')
            server.serve_forever()
        except KeyboardInterrupt:
            self.Printf(' Shutting down the Server ... ')
            server.server_close()
            server.shutdown()
            self.Printf('Done.\n')

    def cmdloop(self, sBridgeName=None, sServerMode=None,isloop=True):
        self._bridgeName = sBridgeName
        self._serverMode = sServerMode

        self.preloop()
        if self._serverMode and self._serverMode.startswith('xmlrpc'):
            # XMLRPC Server mode
            ss = self._serverMode.split('#')
            if len(ss) <= 1:
                sIP   = '127.0.0.1'
                vPort = 12345
            elif len(ss) == 2:
                sIP   = '127.0.0.1'
                vPort = converter.ToInt(ss[1])
            elif len(ss) == 3:
                sIP   = ss[1]
                vPort = converter.ToInt(ss[2])
            else:
                raise Exception('Unknown Server Mode!')
            self.start_xmlrpc_server(sIP, vPort)
        else:
            # standard MSVCRT mode
            if isloop == True:
                while True:  # 屏蔽该代码可以将不用阻塞命令行窗口
                    line = self._vt.ReadLine(self.prompt)
                    line = self.precmd(line)
                    self.onecmd(line)
                    self.postcmd(line)
            elif isloop == False:
                print("欢迎使用自动化测试平台")  

        self.postloop()

    def precmd(self, line):
        # remove comments
        line = line.strip()
        vCommentStart = line.find('#')
        if vCommentStart == 0:
            line = None
        elif vCommentStart > 0:
            line = line[:vCommentStart].strip()

        return line

    def postcmd(self, line):
        pass

    def preloop(self):
        pass

    def postloop(self):
        pass

    def parseline(self, line):
        if not line:
            return None, None, line
        elif line[0] == '?':
            line = 'help ' + line[1:]
        elif line[0] == '!':
            if hasattr(self, 'do_shell'):
                line = 'shell ' + line[1:]
            else:
                return None, None, line
        i, n = 0, len(line)
        while i < n and line[i] in self.identchars: i = i+1
        cmd, args = line[:i], line[i:].strip()

        # strip redundent spaces for arguments
        args_tmp = args.strip().split(' ')
        args = []
        for i in range(len(args_tmp)):
            if args_tmp[i] != '':
                args.append(args_tmp[i])

        return cmd, args, line

    def onecmd(self, line):
        result = self.CMD_RESULT_EMPTY

        cmd, args, line = self.parseline(line)
        if (line != None) and (cmd != None):
            try:
                if cmd in self._cmd_dict:
                    func = self._cmd_dict[cmd][0]
                else:
                    raise AttributeError()
            except AttributeError:
                func = None
                result = self.CMD_RESULT_INVALID_CMD

            if func != None:
                try:
                    result = self.execCmd(func, args)
                except AssertionError as e:
                    if str(e).find('Invalid Command') >= 0:
                        result = self.CMD_RESULT_UNSUPPORT_CMD
                    elif str(e).find('Execute Timeout') >= 0:
                        result = self.CMD_RESULT_EXECUTE_TIMEOUT
                    elif str(e).find('Execute Failed') >= 0:
                        result = self.CMD_RESULT_FAIL
                    else:
                        result = self.CMD_RESULT_FAIL
                        self.printf('\n ')
                        self.printf(str(e), bHighlight='YELLOW')
                    self.printf('\n')
                except Exception as e:
                    result = self.CMD_RESULT_FAIL
                    self.Printf('\n'+'='*99, bHighlight='yellow')
                    self.printf('\n'+str(e)+'\n', bHighlight='YELLOW')
                    self.printf('\n%s' % traceback.format_exc(), bHighlight='yellow')
                    self.Printf('='*99, bHighlight='yellow')
                    self.printf('\n')

        if   result == self.CMD_RESULT_DONE:
            self.printf('\n ')
            self.printf('(Done)', bHighlight='GREEN')
            self.printf('\n')
        elif result == self.CMD_RESULT_FAIL:
            self.printf('\n ')
            self.printf('(Fail)', bHighlight='RED')
            self.printf('\n')
        elif result == self.CMD_RESULT_INVALID_CMD:
            self.printf(' ')
            self.printf('(Invalid Command)', bHighlight='RED')
            self.printf('\n')
        elif result == self.CMD_RESULT_INVALID_ARGUMENT:
            self.printf(' ')
            self.printf('(Invalid Input Arguments)', bHighlight='RED')
            self.printf('\n')
        elif result == self.CMD_RESULT_UNSUPPORT_CMD:
            self.printf(' ')
            self.printf('(Unsupported Command by DUT)', bHighlight='RED')
            self.printf('\n')
        elif result == self.CMD_RESULT_EXECUTE_TIMEOUT:
            self.printf('\n ')
            self.printf('(Command Execute Timeout)', bHighlight='RED')
            self.printf('\n')
        else:
            pass

    def preExecCmd(self, func, args):
        pass

    def postExecCmd(self, func, args):
        pass

    def execCmd(self, func, args):
        if ((self._serverMode is not None) and
            (len(args) > 0) and
            (args[-1].startswith('/C'))):
            args.pop(0)

        if (len(args) > 0) and (args[-1].startswith('/C')):
            # continuous command
            sInterval = args[-1][2:]
            if len(sInterval) == 0:
                interval = 1000
            else:
                try:
                    interval = converter.ToInt(sInterval)
                    if interval < 100:
                        interval = 100
                except:
                    interval = 1000
            args = args[:-1]

            self._vt.SaveCursorPosition()
            while True:
                self.preExecCmd(func, args)
                self._vt.RestoreCursorPosition()
                result = func(args)
                self.postExecCmd(func, args)
                self.printf('\n             ')
                self.printf('----------    Press \'ESC\' to Exit    ----------', True)
                self.printf('\n')
                for i in range(0,interval,100):
                    time.sleep(0.1)
                    key = self._vt.ReadKey()
                    if key == self.KEY_NONE:
                        continue
                    elif key == self.KEY_ESC:
                        return result
                    else:
                        break
        else:
            return func(args)

    def do_help(self, arg):
        'help --- Show This Help'

        self.printf('Available Commands :\n', bHighlight='cyan')
        names = list(self._cmd_dict.keys())
        names.sort()
        for cmd in names:
            s_help   = self._cmd_dict[cmd][1]
            ss_help1 = s_help.split('\n')
            ss_help2 = ss_help1[0].split('---')
            s_usage  = ss_help2[0].strip()
            s_desc   = ss_help2[1].strip()
            self.printf(' %-50s   (%s)\n' % (s_usage, s_desc))
            for msg in ss_help1[1:]:
                if msg.strip():
                    self.printf('  %s\n' % msg[8:])

        if self._serverMode is None:
            self.printf('\nContinuous Execute Command:\n', bHighlight='cyan')
            self.printf(' <command> <params> /C{<ms>}\n')

    def do_cls(self, args):
        'cls --- Clear Screen'

        os.system('cls')

        return self.CMD_RESULT_EMPTY

    def do_delay(self, args):
        'delay <ms> --- Delay Milliseconds'

        # argument check
        try:
            if len(args) == 1:
                vMs = int(args[0])
            else:
                raise Exception()
        except:
            return self.CMD_RESULT_INVALID_ARGUMENT

        self.Printf(' Delay (%dms) ... ' % vMs)
        time.sleep(vMs/1000.0)
        self.Printf('Done.')

        return self.CMD_RESULT_DONE
