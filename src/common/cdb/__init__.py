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
 *   Common-CDB Related.
 * HISTORY:
 *   2017.11.17        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
import sys
import time
from common import converter

# CDB related MDIO memory
CDB_CmdAndReply                  = 0xAC00
CDB_PayloadSize                  = 0xAC01
CDB_PayloadAndCRC                = 0xAC02

# CDB internal related parameters
CDB_TimeoutMs                    = 5000   # CDB timeout
CDB_TimeoutCheckIntervalMs       = 10     # CDB timeout check interval
CDB_BufferSizeMax                = 1024   # CDB buffer maximum size
CDB_DataBlockSizeMax             = 1019   # CDB data block maximum size
CDB_RetryTimeMax                 = 10     # CDB retry maximum times

################################################################################
# CDB Command
################################################################################
# CDB Command Class 0 - System Operation
CDB_CMD_EnterPwd                 = 0x0001   # System Command: Commit Password
CDB_CMD_SavePwd                  = 0x0002   # System Command: Save New Password
CDB_CMD_EnablePwd                = 0x0003   # System Command: Enable Password
CDB_CMD_DisablePwd               = 0x0004   # System Command: Disable Password
CDB_CMD_EnableCRC                = 0x0005   # System Command: Enable CDB CRC
CDB_CMD_DisableCRC               = 0x0006   # System Command: Disable CDB CRC
CDB_CMD_EnableInterrupt          = 0x0007   # System Command: Enable CDB Global Alarm Interrupt
CDB_CMD_DisableInterrupt         = 0x0008   # System Command: Disable CDB Global Alarm Interrupt
CDB_CMD_Image_DownloadStart      = 0x0011   # Image  Command: Start Firmware Download
CDB_CMD_Image_DownloadEnd        = 0x0012   # Image  Command: Complete Firmware Download
CDB_CMD_Image_RunA               = 0x0013   # Image  Command: Run Image A
CDB_CMD_Image_RunB               = 0x0014   # Image  Command: Run Image B
CDB_CMD_Image_DownloadAbort      = 0x0015   # Image  Command: Abort Image Download
CDB_CMD_Image_CopyAtoB           = 0x0016   # Image  Command: Copy Image A to B
CDB_CMD_Image_CopyBtoA           = 0x0017   # Image  Command: Copy Image B to A
CDB_CMD_Image_CommitA            = 0x0018   # Image  Command: Commit Image A
CDB_CMD_Image_CommitB            = 0x0019   # Image  Command: Commit Image B
CDB_CMD_Image_GetStatus          = 0x0020   # Image  Command: Get Software Upgrade Status
CDB_CMD_Image_DownloadBlock      = 0x0021   # Image  Command: Download Image Block
# CDB Command Class 0 - Register Access
CDB_CMD_CFP_MultiRegRead         = 0x0101   # CFP    Command: Multiple Register Read
CDB_CMD_CFP_MultiRegWrite        = 0x0102   # CFP    Command: Multiple Register Write
CDB_CMD_CFP_BulkDataRead         = 0x0103   # CFP    Command: Bulk Data Read
CDB_CMD_CFP_BulkDataWrite        = 0x0104   # CFP    Command: Bulk Data Write
CDB_CMD_CFP_SelectRegRead        = 0x0105   # CFP    Command: Selected Register Read
CDB_CMD_CFP_SelectRegWrite       = 0x0106   # CFP    Command: Selected Register Write
# CDB Command Class F - Vendor Specific
CDB_CMD_Vendor_DownloadNVM       = 0x0FFD   # Vendor Command: Download NVM
CDB_CMD_Vendor_UploadNVM         = 0x0FFE   # Vendor Command: Upload NVM
CDB_CMD_Vendor_GetDUTInformation = 0x0FFF   # Vendor Command: Get DUT Information

################################################################################
# CDB State
################################################################################
CDB_STATE_Idle                   = 0x00     # Idle
CDB_STATE_Done                   = 0x01     # Command completed successfully
CDB_STATE_Busy                   = 0x02     # Command in progress
CDB_STATE_Fail                   = 0x03     # Command failed

################################################################################
# CDB Reply
################################################################################
CDB_REPLY_Idle_Ready             = 0x0001   # Standard Reply: Ready to accept host command
CDB_REPLY_Busy_CmdCaptured       = 0x0201   # Standard Reply: Command is captured but not processed
CDB_REPLY_Busy_CmdChecking       = 0x0202   # Standard Reply: Command checking is in progress, CDB Reply CRC is not valid
CDB_REPLY_Busy_CmdExecuting      = 0x0203   # Standard Reply: Command execution is in progress
CDB_REPLY_Busy_CmdExecutingReady = 0x0204   # Standard Reply: Command execution is in progress, but CDB Payload is open for host write
CDB_REPLY_Done_NoMsg             = 0x0101   # Standard Reply: No specific message
CDB_REPLY_Fail_InvalidLen        = 0x0301   # Standard Reply: CDB Data Length error
CDB_REPLY_Fail_InvalidCmd        = 0x0302   # Standard Reply: Unknown command
CDB_REPLY_Fail_CmdCheckFail      = 0x0303   # Standard Reply: Command checking error without detail
CDB_REPLY_Fail_CmdCheckTimeout   = 0x0304   # Standard Reply: Command checking time out
CDB_REPLY_Fail_InvalidCRC        = 0x0305   # Standard Reply: CRC error
CDB_REPLY_Fail_InvalidPwd        = 0x0306   # Standard Reply: Password error
CDB_REPLY_Fail_CmdExecFail       = 0x0307   # Standard Reply: Command execution error without detail
CDB_REPLY_Done_ExecNoError       = 0x0340   # Extended Reply: Command execution without error
CDB_REPLY_Fail_ExecErrorCode0    = 0x0340   # Extended Reply: Command execution with error code 0
CDB_REPLY_Fail_ExecErrorCode1    = 0x0341   # Extended Reply: Command execution with error code 1
CDB_REPLY_Fail_ExecErrorCode2    = 0x0342   # Extended Reply: Command execution with error code 2


class CDB(object):
    'Common-CDB Related'

    def __init__(self, mdiom, dutAddr):
        'CDB Init'

        self._mdiom   = mdiom
        self._dutAddr = dutAddr

    def getErrMsg(self, vCmd, vReply):
        if vReply == CDB_REPLY_Fail_InvalidLen:
            return 'CDB Data Length Error'
        elif vReply == CDB_REPLY_Fail_InvalidCmd:
            return 'Unknown Command'
        elif vReply == CDB_REPLY_Fail_CmdCheckFail:
            return 'Command Checking Error Without Detail'
        elif vReply == CDB_REPLY_Fail_CmdCheckTimeout:
            return 'Command Checking Timeout'
        elif vReply == CDB_REPLY_Fail_InvalidCRC:
            return 'CRC Error'
        elif vReply == CDB_REPLY_Fail_InvalidPwd:
            return 'Password Error'
        elif vReply == CDB_REPLY_Fail_ExecErrorCode0:
            if vCmd == CDB_CMD_EnablePwd:
                return 'Password Failure'
            elif vCmd == CDB_CMD_SavePwd:
                return 'New Password Save Failed'
            elif vCmd == CDB_CMD_Image_DownloadStart:
                return 'Not Enough NVM Space'
            elif vCmd == CDB_CMD_Image_DownloadEnd:
                return 'Image is Incomplete'
            elif vCmd == CDB_CMD_Image_RunA:
                return 'Image B is not Valid, Execution Bborted'
            elif vCmd == CDB_CMD_Image_RunB:
                return 'Image B is not Valid, Execution Bborted'
            elif vCmd == CDB_CMD_Image_DownloadAbort:
                return 'Command Error'
            elif vCmd == CDB_CMD_Image_CopyAtoB:
                return 'Not Enough Memory, Execution Aborted'
            elif vCmd == CDB_CMD_Image_CopyBtoA:
                return 'Not Enough Memory, Execution Aborted'
            elif vCmd == CDB_CMD_Image_CommitA:
                return 'Command Error'
            elif vCmd == CDB_CMD_Image_CommitB:
                return 'Command Error'
            elif vCmd == CDB_CMD_Image_GetStatus:
                return 'Status Read Error'
            elif vCmd == CDB_CMD_Image_DownloadBlock:
                return 'CRC Image Block CRC Error'
        elif vReply == CDB_REPLY_Fail_ExecErrorCode1:
            if ((vCmd == CDB_CMD_EnablePwd)
                    or (vCmd == CDB_CMD_SavePwd)
                    or (vCmd == CDB_CMD_Image_DownloadStart)
                    or (vCmd == CDB_CMD_Image_RunA)
                    or (vCmd == CDB_CMD_Image_RunB)):
                return 'Other Errors'
            elif vCmd == CDB_CMD_Image_DownloadEnd:
                return 'Image is Complete But CRC Error'
            elif ((vCmd == CDB_CMD_Image_CopyAtoB)
                    or (vCmd == CDB_CMD_Image_CopyBtoA)):
                return 'Copying is Not Successful'
        elif vCmd == CDB_REPLY_Fail_ExecErrorCode2:
            if ((vCmd == CDB_CMD_Image_CopyAtoB)
                    or (vCmd == CDB_CMD_Image_CopyBtoA)):
                return 'Other Errors'

        return 'Unknown CDB Command[%.4X], Reply[%.4X]!' % (vCmd, vReply)

    def ExecCmd(self, vCmd, aPayload, bCheckReply=True):
        'CDB Execute Command'

        # wait for target CDB idle
        vElaspedTimeMs = 0
        while self._mdiom.Read(self._dutAddr, CDB_CmdAndReply) != CDB_REPLY_Idle_Ready:
            if vElaspedTimeMs >= CDB_TimeoutMs:
                raise Exception('CDB Execute Command [%.4X] Timeout!' % vCmd)
            vElaspedTimeMs += CDB_TimeoutCheckIntervalMs
            time.sleep(CDB_TimeoutCheckIntervalMs/1000.0)

        # write CDB command: payload size -> payload -> command
        writeDelay_Prev = self._mdiom.GetWriteDelay()
        self._mdiom.SetWriteDelay(0)
        self._mdiom.Write(self._dutAddr, CDB_PayloadSize,   len(aPayload))
        self._mdiom.Write(self._dutAddr, CDB_PayloadAndCRC, aPayload)
        self._mdiom.Write(self._dutAddr, CDB_CmdAndReply,   vCmd)
        self._mdiom.SetWriteDelay(writeDelay_Prev)
        time.sleep(0.2)

        # check whether need to check reply
        if not bCheckReply:
            # no need to check reply
            return []

        # wait for target processing
        vElaspedTimeMs = 0
        while True:
            vReply = self._mdiom.Read(self._dutAddr, CDB_CmdAndReply)

            # check CDB reply
            vState = (vReply>>8) & 0xFF
            if vState == CDB_STATE_Busy:
                # busy, do nothing
                pass
            elif vState == CDB_STATE_Done:
                # done, read CDB command reply payload
                vPayloadSize = self._mdiom.Read(self._dutAddr, CDB_PayloadSize)
                aPayload = self._mdiom.Read(self._dutAddr, CDB_PayloadAndCRC, vPayloadSize)
                return aPayload
            elif vState == CDB_STATE_Fail:
                # fail
                raise Exception('CDB Execute Command [%.4X] Failed! ErrCode[%.4X]'
                                % (vCmd, vReply))
            else:
                raise Exception('CDB Execute Command [%.4X] Invalid-Reply! ErrCode[%.4X], ErrMsg:%s'
                                % (vCmd, vReply, self.getErrMsg(vCmd, vReply)))

            if vElaspedTimeMs >= CDB_TimeoutMs:
                raise Exception('CDB Execute Command [%.4X] Timeout!' % vCmd)
            vElaspedTimeMs += CDB_TimeoutCheckIntervalMs
            time.sleep(CDB_TimeoutCheckIntervalMs/1000)

    def EnterPwd(self, vPwd, bCheckReply=True):
        'CDB Enter Password'

        aPayload = [(vPwd>>16)&0xFFFF, (vPwd>>0)&0xFFFF]
        return self.ExecCmd(CDB_CMD_EnterPwd, aPayload, bCheckReply)

    def Read(self, vOffset, vReadLen=1):
        'CDB Bulk-Read Register(s)'

        # extend page field
        if (vOffset>=0x00) and (vOffset<=0xFF):
            vOffset |= 0x9F00

        aPayload = [vOffset, vReadLen]
        return self.ExecCmd(CDB_CMD_CFP_MultiRegRead, aPayload)

    def Write(self, vOffset, aWriteBuf):
        'CDB Bulk-Write Register(s)'

        # extend page field
        if (vOffset>=0x00) and (vOffset<=0xFF):
            vOffset |= 0x9F00

        aPayload = [vOffset, len(aWriteBuf)]
        aPayload += aWriteBuf
        return self.ExecCmd(CDB_CMD_CFP_MultiRegWrite, aPayload)
