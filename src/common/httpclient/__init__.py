"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2019      TAC-GENRAY INC.      All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *   HTTP-Client Related. (tested w/ tool: "HttpFileServer 2.3m")
 * HISTORY:
 *   2023.04.25        Panda.Xiong          Create
 *
 ******************************************************************************
"""

import socket
from urllib import request


class HttpClient(object):
    'HTTP-Client Related'

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass

    def __init__(self, host='gr-data', port=8188, timeout=3):
        '''HTTP-Client Init.
           <host>: HTTP Server Host;
           <port>: HTTP Server Port;
        '''

        self._host    = host.replace('http://', '')
        self._port    = port
        self._timeout = timeout
        self._urlBase = 'http://%s:%d' % (self._host, self._port)

    def Download(self, remoteFilePath, localFilePath):
        '''Download File from HTTP Server.
           <remoteFilePath>: Remote HTTP File Path.
           <localFilePath> : Local File Path.
        '''

        try:
            socket.setdefaulttimeout(self._timeout)
            request.urlretrieve(self._urlBase+remoteFilePath, localFilePath)
            return True
        except:
            return False

    def Upload(self, remoteFilePath, localFilePath):
        '''Upload File to HTTP Server.
           <remoteFilePath>: Remote HTTP File Path.
           <localFilePath> : Local File Path.
        '''

        pass

    def List(self, remotePath=''):
        '''Get HTTP file list of specific path.
           <remotePath>: Remote HTTP Path.
        '''

        try:
            socket.setdefaulttimeout(self._timeout)
            response = request.urlopen(self._urlBase+remotePath+'/?tpl=list')
            if response.status == 200:
                fileList = [i.decode().split('/')[-2] for i in response.readlines()]
                return fileList
        except:
            pass

        return []
