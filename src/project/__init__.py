"""
 ******************************************************************************
 *
 * COPYRIGHT:
 *   Copyright (c) 2017-2019      TAC-GENRAY INC.      All Rights Reserved.
 *
 *   This is unpublished proprietary source code of TAC-GENRAY INC.
 *   The copyright notice above does not evidence any actual or intended
 *   publication of such source code.
 *
 * DESCRIPTION:
 *    Project list related scripts.
 *
 * USAGE:
 *    RDI <options>

 *    <options> definition:
 *     --product=[d|f|i|u]       : Product prefix name;    (Optional)
 *     --project=<projectId>     : Project id;             (Optional)
 *     --bridge=<string>         : Bridge name;            (Optional)
 *     --server=[xmlrpc|ip|port] : Running in server mode; (Optional)
 *
 * EXAMPLE:
 *     RDI --product=d --project=EVB-I2CM --bridge=USB-BRIDGE_1210900001 --server=xmlrpc
 *
 * HISTORY:
 *   2017.05.19        Panda.Xiong          Create
 *   2019.10.15        Panda.Xiong          Updated
 *
******************************************************************************
"""

import os     # 引入os模块，提供了与操作系统交互的功能，允许开发者执行对文件和目录操作、环境变量管理、进程管理等任务
import sys    # sys模块包含了与Python解释器和它的环境有关的函数。 https://zhuanlan.zhihu.com/p/685114153
import time   # 引入time模块。提供函数对时间操作  以秒为单位
import importlib
import collections  # 该模块提供了额外的高性能数据类型
# 
from common.converter import *
from common.utility   import *
from common.vt import VT
from common.autoTest import read_Dev_Info # 引入read_Dev_Info模块


def getProductName(baseDir, argProductName=None):
    # scan supported products
    dirList = os.listdir(baseDir)   #返回指定目录下的文件和子目录的名称列表
    # dirList列表中包含了src/project下的DUT FVT Instrument UDF
    dirList.remove(os.path.basename(__file__))  # remove os.path.basename(__file__)获取（不含当前文件名）文件所在路径
    dirList.sort()                              # 方法 对列表进行排序 默认是按照字母顺序升序对列表排序
    productList = collections.OrderedDict()     # 创建有序字典 保存字典被添加的顺序，有序字典
    for i in dirList:                           # 
        productList[i[0].lower()] = i           # 使用.lower()的主要目的是将列表中的字符串元素转换为小写字母。.lower()是Python的字符串方法，它返回一个新的字符串，其中所有的字母都被转换为小写形式。

    # check whether need to quick select product name
    if argProductName in productList:
        return productList[argProductName]

    # fast return, if only 1 product exists
    if len(productList) == 1:
        return productList[GetFirstKey(productList)]

    # display supported products
    for i in productList:
        _vt.WriteLine(" Press '%s' within 9 second, to select %-10s ..." % (i, productList[i]))

    # wait for user to manually select product
    selectKey = GetFirstKey(productList)
    for elaspedTime in range(90):
        time.sleep(0.1)
        key = _vt.ReadKey()
        if key == -1:
            continue
        if (ord(key) > 0x20) and (ord(key) < 0x7F):
            key = key.lower()
        if key in productList:
            selectKey = key
            break

    productName = productList[selectKey]
    _vt.WriteLine(selectKey)
    time.sleep(0.2)
    return productName

def getProjectName(projectDir, argProjectName=None):
    # scan project directory, to get the entire project list
    # 扫描项目目录来获取文件列表
    fileList = os.listdir(projectDir)   #返回指定目录下的文件和子目录的名称列表
    projectFileList = []   #声明一个空列表
    for i in fileList:
        fileName = os.path.splitext(i)[0] # 将文件名和扩展名分开
        fileExt  = os.path.splitext(i)[1]
        if (fileName[0] == '_') and (fileExt == '.py'):
            projectFileList.append(fileName) # 使用append()方法追加项目  将文件名添加到该列表中
    projectList = []
    for i in projectFileList:
        projectList.append(i.replace('_','-')[1:]) # 使用append()方法追加项目

    # check whether need to quick select project name
    # 检查是否需要快速选择项目名称
    if argProjectName in projectList:
        projectId = projectList.index(argProjectName)  # 返回具有指定值的第一个元素的索引
        return (projectList[projectId], projectFileList[projectId])

    # fast return, if only 1 project exists
    # 快速返回，如果只有一个项目存在
    if len(projectList) == 1:
        return (projectList[0], projectFileList[0])

    # display supported project list
    _vt.WriteLine('   ID    Project Name ')
    _vt.WriteLine(' ------ --------------')
    for i in range(len(projectList)):
        _vt.WriteLine('  %3d    %s' % (i, projectList[i]))
    _vt.WriteLine('')

    # wait for user to manually select project
    # 等待用户选择项目
    projectId = None
    while projectId is None:
        sProjectId = _vt.ReadLine('Enter Project ID to Test: ')
        try:
            projectId = ToInt(sProjectId)
            if (projectId < 0) or (projectId >= len(projectList)):
                raise Exception()
        except:
            _vt.WriteLine(' Invalid Project ID!')
            projectId = None

    return (projectList[projectId], projectFileList[projectId])

def main():  #主函数
    # 更改命令提示符窗口的标题 动态设置窗口标题
    # os.system('title %s - V%s' % (os.environ.get('PROJECT_NAME'), os.environ.get('PROJECT_VERSION')))
    os.system('title 智能设备部--自制设备自动化测试')
    # 用在Windows命令提示符窗口中清除屏幕的命令
    os.system('cls')

    # 定义参数，使用旧版RDI逻辑(True)或者使用新版RDI逻辑(False)
    isUseOldRDI = True
    if isUseOldRDI:
        # 声明变量 Python中首次为其赋值时，才会创建变量
        argProductName = None
        argProjectName = None
        argBridgeName  = None
        argServerMode  = None
        for arg in sys.argv:  #遍历sys.argv列表，检查每个命令行参数，并根据参数前缀提取相应的值。 sys.argv是一个包含命令行参数的列表，其中第一个元素是脚本名称
            if arg.startswith('--product='):   # startswitch()方法用于检查一个字符串是否以指定的前缀开头。如果字符串以指定的前缀开头，则返回True，否则返回false
                argProductName = arg[10:]
            elif arg.startswith('--project='):
                argProjectName = arg[10:]
            elif arg.startswith('--bridge='):
                argBridgeName  = arg[9:]
            elif arg.startswith('--server='):
                argServerMode  = arg[9:]
            elif arg.startswith('--help'):
                _vt.Write(__doc__)
                return
            else:
                pass

        # 这两行代码就会进入命令行窗口的项目选择页面
        # 获取文件所在路径的方法，其中file代表文件名或文件路径。该方法返回的是文件路径和文件名的元组，通过[0]索引取得路径
        baseDir     = os.path.split(os.path.realpath(__file__))[0]  # __file__包含当前执行脚本的路径  os.path.realpath(__file__)获取脚本的实际路径，解析任何符号链接   os.path.split()[0]切割[0]是索引目录，[1]是索引文件名称，未加[]与加[]的区别：加[]对应返回目录或文件名
        # baseDir 是str数据类型
        productName = getProductName(baseDir, argProductName)       # 用于根据基目录(baseDir)和命令行参数(argProductName) 来得到productName的值
        os.system('cls')
        os.system('title %s.%s - V%s' % (os.environ.get('PROJECT_NAME'), productName, os.environ.get('PROJECT_VERSION'))) 
        productDir  = os.path.join(baseDir, productName)            # 文件路径拼接 构建路径
        (projectName,projectFileName) = getProjectName(productDir, argProjectName)

    
        # load corresponding project script, and execute it
        os.system('cls')
        os.system('title %s : %s' % (productName,projectName))
        sys.path.append(productDir)
        print(projectFileName)
        projectImport = importlib.import_module(projectFileName)
    else:
        # 先读取设备信息
        # readDevPN = read_Dev_Info.ReadDevInfo()
        readDevPN = 'TEC-C01X50QFA'
        readScriptBaseDir = os.path.split(os.path.realpath(__file__))[0] + '/AutoTestAbsProgram/projects'
        readScriptProductDir = os.path.join(readScriptBaseDir, readDevPN[:3])
        


    cmd = None
    try:
        cmd = projectImport.PROJECT_CMD()
        cmd.cmdloop(argBridgeName,argServerMode)
        
        if cmd._rdi:
            cmd._rdi.Disconnect()
    except KeyboardInterrupt:
        if not cmd:
            if cmd._rdi:
                cmd._rdi.Disconnect()
        raise KeyboardInterrupt


# script start from here
if __name__ == '__main__':
    'auto-test scripts'

    _vt = VT()
    # try...except...  异常处理  如果try块引发错误，则会执行except块
    # finally  无论try块是否引发错误，都会执行finally块
    try:
        main()
    except KeyboardInterrupt:   # 用于捕获用户在程序运行过程中按下Ctrl+C键所引发的异常
        _vt.Write('\n\n(Exit)\n')
    except Exception as e:  # 捕获非特殊类型的异常  Exception 所有异常的基类
        _vt.Write('\n')
        _vt.Write(str(e), bHighlight='RED') #bHighlight 文本高亮
        import traceback   # 导入traceback模块，并打印回溯信息
        _vt.Write('\n\n %s' % traceback.format_exc())
    finally:
        _vt.Write('\n\n             ')
        _vt.Write('----------    Press Any Key to Exit    ----------', bHighlight=True)
        _vt.Write('\n')
        # os.system('pause >nul')
        # os.system('pause >nul') 是一个用于Windows操作系统的命令，它通过调用命令行中的pause命令来暂停程序的执行，
        # 并等待用户按键继续。
        # >nul部分的作用是将pause命令输出的信息（即“Press any key to continue . . .”）重定向到空设备（nul），
        # 这条语句的效果是隐藏这条信息。
