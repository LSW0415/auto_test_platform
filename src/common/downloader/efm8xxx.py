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
 *   Downloader Related.
 * HISTORY:
 *   2017.11.27        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
import sys
import time
from common import converter

# parameters for EFM8xxx-SMB downloading
SMB_DownloadPwd_VMA = 0xFC
SMB_DownloadPwd     = 0xC6F1D2BF
SMB_DownloadAddr    = 0xF0


class SMB(object):
    'EFM8xxx-SMB Related'

    def __init__(self, interface, dutAddr, bVerbose=False):
        'EFM8xxx-SMB Init'

        self._if      = interface
        self._dutAddr = dutAddr
        self._verbose = bVerbose

    def Printf(self, sMsg):
        if self._verbose:
            sys.stdout.write(sMsg)

    def Download(self, aFwBuf, aPwdDownload=SMB_DownloadPwd):
        'Download Firmware to Target EFM8xxx Device (via SMB)'

        self.Printf('\n')

        self.Printf(' -> Connect to SMB-BOOT ...... ')
        if self._if.Probe(SMB_DownloadAddr):
            # already in SMB-BOOT mode
            pass
        elif self._if.Probe(self._dutAddr):
            # application mode, force entering SMB-BOOT
            aBuf = [(aPwdDownload>>24)&0xFF,
                    (aPwdDownload>>16)&0xFF,
                    (aPwdDownload>> 8)&0xFF,
                    (aPwdDownload>> 0)&0xFF]
            self._if.Write(self._dutAddr, SMB_DownloadPwd_VMA, aBuf)
            while not self._if.Probe(SMB_DownloadAddr):
                pass
        else:
            self.Printf('Fail.\n')
            return False
        self.Printf('Done.\n')

        self.Printf(r' -> Downloading Firmware ......  0%')
        vDataBufLen = len(aFwBuf)
        while aFwBuf != []:
            vFrameStart = aFwBuf[0]
            vFrameLen   = 2+aFwBuf[1]

            if vFrameStart != ord('$'):
                if (vFrameStart == 0xFF) and (len(aFwBuf) < 4):
                    # to the end of firmware
                    break
                else:
                    raise Exception('invalid frame detected ... %.2X' % vFrameStart)

            # send this frame to target device
            self._if.Write(SMB_DownloadAddr, None, aFwBuf[:vFrameLen])

            # wait for target device responding
            while not self._if.Probe(SMB_DownloadAddr):
                pass

            # check reply
            vReply = self._if.Read(SMB_DownloadAddr, None)
            if vReply != ord('@'):
                raise Exception('invalid reply detected ... %.2X' % vReply)

            aFwBuf = aFwBuf[vFrameLen:]
            self.Printf('\b\b\b\b\b %3d%%' % ((vDataBufLen-len(aFwBuf))*100/vDataBufLen))

        self.Printf('\b\b\b\b\b Done.\n')
        return True
