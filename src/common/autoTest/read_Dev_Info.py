'''
Author: Created by Geralt on 2025年4月10日
Last Modified: Last Modified by Geralt on 2025年4月10日
File Name: {fileName}
File Format: {fileFormat}
Project Name: {projectName}
Project Version: {projectVersion}
Project Description: 读取设备信息，包括
'''
import os
from dut.evb_i2cm import PROJECT_CMD as _RDI_CMD


class ReadDevInfo(_RDI_CMD):
    def readDeviceInfo(self):

        getDrivceSN = self.GetVendorSN()
        getDrivcePN = self.GetVendorPN()
        getDrivceName = getDrivcePN + '_' + getDrivceSN
        getVendorName = self.GetVendorName()

        return getDrivcePN
