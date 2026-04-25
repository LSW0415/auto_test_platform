@echo off
chcp 65001 >nul 2>&1
title 修复依赖并打包工具
color 0A
 
echo.
echo ========================================
echo    修复依赖并打包工具
echo ========================================
echo.
 
echo [信息] 正在修复PyInstaller依赖...
echo.
 
REM 安装必需的依赖包
echo [执行] python -m pip install pywin32-ctypes
python -m pip install pywin32-ctypes
 
echo [执行] python -m pip install pywin32
python -m pip install pywin32
 
echo [执行] python -m pip install pefile
python -m pip install pefile
 
echo [执行] python -m pip install altgraph
python -m pip install altgraph
 
echo [执行] python -m pip install future
python -m pip install future
 
echo.
echo [信息] 依赖修复完成，开始打包...
echo.
 
REM 运行增强版打包脚本
echo [执行] python simple_pack_enhanced.py
python simple_pack_enhanced.py
 
echo.
echo ========================================
echo 处理完成！
echo ========================================
echo.
pause