'''
Author: Created by Geralt on {time}
Last Modified: Last Modified by Geralt on {time}
File Name: {fileName}
File Format: {fileFormat}
Project Name: {projectName}
Project Version: {projectVersion}
Project Description: {projectDescription}
'''
import os
import sys
import time
from common.converter import *
from instrument.i2cm.cmd import CLI as _CLI

from instrument import i2cm
from instrument import mdiom
from instrument.osw.osw2 import *
from instrument.voa.voa2 import *
from instrument.opm.opm2 import *

DUT_ADDR       = 0xA0
WRITE_DELAY_MS = 0   # ms
WRITE_MAX_LEN  = 8   # bytes


class PROJECT_CMD(_CLI):
    def preloop(self):
        _CLI.preloop(self, vWriteDelayMs=WRITE_DELAY_MS, vWriteMaxLen=WRITE_MAX_LEN)