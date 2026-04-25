"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2018      GenRay Inc.      All rights reserved.
 *
 *   This is unpublished proprietary source code of GenRay Inc.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   FTP-Client Related.
 * HISTORY:
 *   2018.11.29        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import os
from ftplib import FTP


class FtpClient(object):
    'FTP-Client Related'

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.Disconnect()

    def __init__(self, host='gr-data', port=21, user='gr_instrument', pwd='uTwMO8lr8cgVxfaE', timeout=1):
        '''FTP-Client Init.
           <host>: FTP Server Host;
           <port>: FTP Server Port;
           <user>: FTP Server Username, for login;
           <pwd> : FTP Server Password, for login;
        '''

        self._host = host.replace('ftp://', '')
        self._port = port
        self._user = user
        self._pwd  = pwd
        self._ftp = FTP(timeout=timeout)

    def Connect(self):
        '''Connect to FTP Server.
        Return: =True,  Connect to FTP Server Successfully;
                =False, Connect to FTP Server Failed;
        '''

        try:
            self._ftp.connect(self._host, self._port)
            self._ftp.login(self._user, self._pwd)
            return True
        except:
            self.Disconnect()
            return False

    def Disconnect(self):
        try:
            self._ftp.quit()
        except:
            pass

    def Download(self, remoteFilePath, localFilePath):
        '''Download File from FTP Server.
           <remoteFilePath>: Remote FTP File Path.
           <localFilePath> : Local File Path.
        '''

        try:
            fp = open(localFilePath, 'wb')
            self._ftp.retrbinary('RETR '+remoteFilePath, fp.write, 1024)
            fp.close()
            return True
        except:
            return False

    def Upload(self, remoteFilePath, localFilePath):
        '''Upload File to FTP Server.
           <remoteFilePath>: Remote FTP File Path.
           <localFilePath> : Local File Path.
        '''

        # try to create directory
        try:
            if os.path.isfile(localFilePath):
                index = remoteFilePath.rfind('\\')
                if index == -1:
                    index = remoteFilePath.rfind('/')
                remoteDirPath = remoteFilePath[:index]
            self._ftp.mkd(remoteDirPath)
        except:
            pass

        try:
            fp = open(localFilePath, 'rb')
            self._ftp.storbinary('STOR '+remoteFilePath, fp, 1024)
            fp.close()
            return True
        except:
            return False

    def List(self, remotePath):
        '''Get FTP file list of specific path.
           <remotePath>: Remote FTP Path.
        '''

        fileList = []
        try:
            fileList = self._ftp.nlst(remotePath)
            for i in range(len(fileList)):
                fileList[i] = fileList[i].replace(remotePath,'')
        except:
            pass

        return fileList
