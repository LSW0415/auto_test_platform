"""
/******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2021     TAC-GENRAY INC.      All rights reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   BL32Fxxxx Factory I2C-BOOT Related.
 * HISTORY:
 *   2021.1.5        Xin.Liu          Create
 *****************************************************************************/
 """

import sys
import time


# parameters for CoCPU firmware upgrading
CoCPU_DownloadPwd_VMA = 0xFC
CoCPU_DownloadPwd     = 0xC6F1D2BF

# BL32Fxxxx boot protocol related
BOOT_ADDR          = 0x60
BOOT_REPLY_LEN     = 10
BOOT_REPLY_OFFSET  = 0x03
BOOT_REPLY_PASS    = 0x55
BOOT_DataBulkLen   = 256
BOOT_FlashPageSize = 512

# BL32Fxxxx boot command related
BOOT_CMD_ConnectBOOT         = 0x01
BOOT_CMD_DisableWriteProtect = 0x02
BOOT_CMD_EnableWriteProtect  = 0x03
BOOT_CMD_MassErase           = 0x04
BOOT_CMD_WriteFlash          = 0x05
BOOT_CMD_Verify              = 0x06
BOOT_CMD_ExecuteApp          = 0x07

# BL32Fxxxx boot reply related
BOOT_REPLY_PASS = 0x55

class BOOT(object):
    'BL32Fxxxx Factory I2C-BOOT Related'

    def __init__(self, interface, dutAddr, bVerbose=False):
        'BL32Fxxxx Factory I2C-BOOT Init'

        self._if      = interface
        self._dutAddr = dutAddr
        self._verbose = bVerbose

    def Printf(self, sMsg):
        if self._verbose:
            sys.stdout.write(sMsg)

    def _InvertUint8(self, x):
        y = 0

        for i in range(0, 8):
            if 0 != (x & (1 << i)):
                y |= ((1 << (7 - i)) & 0xFF)

        return y

    def _InvertUint16(self, x):
        y = 0

        for i in range(0, 16):
            if 0 != (x & (1 << i)):
                y |= ((1 << (15 - i)) & 0xFFFF)

        return y

    def _CRC16Check(self, aBuf, len):
        wChar = 0
        wCPoly = 0x1021
        wCRCin = 0

        for i in range(len):
            pidx = (i & 0xFFFFFFFC) | (3 - (i & 3))
            wChar = self._InvertUint8(aBuf[pidx])
            wCRCin ^= ((wChar << 8) & 0xFFFF)
            for j in range(0, 8):
                if 0x8000 == (wCRCin & 0x8000):
                    wCRCin = (((wCRCin << 1) ^ wCPoly) & 0xFFFF)
                else:
                    wCRCin <<= 1

        return self._InvertUint16(wCRCin)

    def _execCmd(self, aCmdBuf, vWriteDelay=0.1, bCheckReply=True):
        # execute command
        self._if.Write(BOOT_ADDR, None, aCmdBuf)
        time.sleep(vWriteDelay)

        # check reply
        if bCheckReply:
            aReplyBuf = self._if.Read(BOOT_ADDR, None, BOOT_REPLY_LEN)
            return (aReplyBuf[BOOT_REPLY_OFFSET] == BOOT_REPLY_PASS)
        else:
            return True

    def _ConnectBoot(self):
        'Connect to BOOT'

        if not self._if.Probe(BOOT_ADDR):
            return False

        # Start + 0x60 R/W + 0x7C + 0x01 + 0xFE + 0xFF + 0x7E + Stop
        aCmdBuf = [0x7C, BOOT_CMD_ConnectBOOT, 0xFE, 0xFF, 0x7E]
        if not self._execCmd(aCmdBuf):
            return False

        return True

    def _MassErase(self):
        'Mass-Erase, for Application Erea Only'

        # Disable Write-Protect
        # Start + 0x60 R/W + 0x7C + 0x02 + 0xFD + 0xFF + 0x7E + Stop
        aCmdBuf = [0x7C, BOOT_CMD_DisableWriteProtect, 0xFD, 0xFF, 0x7E]
        if not self._execCmd(aCmdBuf):
            return False

        # Mass-Erase
        aCmdBuf = [0x7C, BOOT_CMD_MassErase, 0xFB, 0xFF, 0x7E]
        if not self._execCmd(aCmdBuf, vWriteDelay=1.0):
            return False

        return True

    def _WritePage(self, vFlashAddr, aDataBuf):
        'Flash Write-Page'

        for i in range(0, len(aDataBuf), BOOT_DataBulkLen):
            aCmdBuf = [0x7C, BOOT_CMD_WriteFlash, 0xFA]

            # calculate flash address
            aAddrBuf = []
            aAddrBuf.append(((vFlashAddr+i)>>24)&0xFF)
            aAddrBuf.append(((vFlashAddr+i)>>16)&0xFF)
            aAddrBuf.append(((vFlashAddr+i)>> 8)&0xFF)
            aAddrBuf.append(((vFlashAddr+i)>> 0)&0xFF)

            # calculate address checksum
            vAddrCheck = 0
            for vLoop in range(len(aAddrBuf)):
                vAddrCheck += aAddrBuf[vLoop]
                aCmdBuf.append(aAddrBuf[vLoop])
            aCmdBuf.append(vAddrCheck&0xFF)

            # write data length range is 0 ~ 256, protocol length = real length - 1
            aCmdBuf.append(BOOT_DataBulkLen-1)
            aCmdBuf.extend(aDataBuf[i : i+BOOT_DataBulkLen])

            # calculate frame checksum
            vFrameCheck = 0
            for vIndex in range(1, len(aCmdBuf)):
                vFrameCheck += aCmdBuf[vIndex]

            aCmdBuf.append(vFrameCheck&0xFF)
            aCmdBuf.append(0x7E)

            if not self._execCmd(aCmdBuf):
                return False

        return True

    def _Program(self, aFwBuf):
        'Flash Auto-Program'

        # image base address offset to 0x01001000
        vImageBaseAddr = 0x00000000

        for vLoop in range(0, len(aFwBuf), BOOT_FlashPageSize):
            vFlashAddr = vImageBaseAddr + vLoop
            aWriteBuf  = aFwBuf[vLoop : vLoop+BOOT_FlashPageSize]

            bEqual = True
            for vIndex in range(0, len(aWriteBuf)):
                if aWriteBuf[vIndex] != 0xFF:
                    bEqual = False
                    break

            if not bEqual:
                if not self._WritePage(vFlashAddr, aWriteBuf):
                    return False

        return True

    def _Verify(self, aFwBuf):
        'Flash Verify'

        vCheckSum = self._CRC16Check(aFwBuf, len(aFwBuf))

        # Start + 0x60 R/W + 0x7C + 0x06 + 0xF9 + checkSum MSB + checkSum LSB + Frame checkSum + 0x7E + Stop
        aCmdBuf = [0x7C, BOOT_CMD_Verify, 0xF9, 0x00, 0x00, ((vCheckSum>>8)&0xFF), (vCheckSum&0xFF)]
        vFrameCheck = 0
        for vIndex in range(1, len(aCmdBuf)):
            vFrameCheck += aCmdBuf[vIndex]
        aCmdBuf.append(vFrameCheck&0xFF)
        aCmdBuf.append(0x7E)

        if not self._execCmd(aCmdBuf):
            return False

        return True

    def _Finalize(self):
        'Finalizing'

        # Enable Write-Protect
        aCmdBuf = [0x7C, BOOT_CMD_EnableWriteProtect, 0xFC, 0xFF, 0x7E]
        if not self._execCmd(aCmdBuf):
            return False

        # Execute Application
        aCmdBuf = [0x7C, BOOT_CMD_ExecuteApp, 0xF8, 0xFF, 0x7E]
        if not self._execCmd(aCmdBuf, vWriteDelay=1.0, bCheckReply=False):
            return False

        return True

    def Download(self, aFwBuf, aPwdDownload=CoCPU_DownloadPwd):
        'Download Firmware via BL32Fxxxx Factory I2C-BOOT'

        self.Printf('\r\n -> Connecting to BOOT ... ')
        if self._if.Probe(BOOT_ADDR):
            # already in BOOT-Mode
            pass
        elif self._if.Probe(self._dutAddr):
            # application mode, force entering BOOT-Mode
            aBuf = [(aPwdDownload>>24)&0xFF,
                    (aPwdDownload>>16)&0xFF,
                    (aPwdDownload>> 8)&0xFF,
                    (aPwdDownload>> 0)&0xFF]
            self._if.Write(self._dutAddr, CoCPU_DownloadPwd_VMA, aBuf)
            while not self._if.Probe(BOOT_ADDR):
                pass
        else:
            self.Printf('Fail.')
            return False
        if not self._ConnectBoot():
            self.Printf('Fail.')
            return False
        self.Printf('Done.')

        self.Printf('\r\n -> Flash Mass-Erasing ... ')
        if not self._MassErase():
            self.Printf('Fail.')
            return False
        self.Printf('Done.')

        self.Printf('\r\n -> Flash Auto-Programming ... ')
        if not self._Program(aFwBuf):
            self.Printf('Fail.')
            return False
        self.Printf('Done.')

        self.Printf('\r\n -> Flash Verifying ... ')
        if not self._Verify(aFwBuf):
            self.Printf('Fail.')
            return False
        self.Printf('Done.')

        self.Printf('\r\n -> Finalizing ... ')
        if not self._Finalize():
            self.Printf('Fail.')
            return False
        self.Printf('Done.')

        return True
