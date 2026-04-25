
@echo off

set _PY=python
set _UNZIP=unzip

if "%1"=="" (
  set _TOP_DIR=..
) else (
  set _TOP_DIR=.
)

cd %_TOP_DIR%
set TOP_DIR=%CD%
set PY_DIR=%TOP_DIR%\python
set PATH=%TOP_DIR%\doc;%PY_DIR%
set PyPI=https://pypi.tuna.tsinghua.edu.cn/simple
set PY_PKT_DIR=%PY_DIR%\site-packages
cd %PY_DIR%

:: unzip required zip files
%_UNZIP% -n tcl.zip

:: install basic package: setuptools
set PY_PACKAGES=setuptools==41.2.0 wheel==0.34.2
%_PY% -m pip install --upgrade %PY_PACKAGES% --target=%PY_PKT_DIR% -i %PyPI%

:: install other required packages
set PY_PACKAGES=xlrd==1.2.0 bitstring==3.1.7 numpy==1.18.4 matplotlib==3.2.1 pyserial==3.4 requests==2.26.0
%_PY% -m pip install --upgrade %PY_PACKAGES% --target=%PY_PKT_DIR% -i %PyPI%

:: install other required packages
set PY_PACKAGES=pythonnet==2.4.0
%_PY% -m pip install --upgrade %PY_PACKAGES% --target=%PY_PKT_DIR% -i %PyPI%

echo.
echo ============================
echo =          DONE            =
echo ============================
echo.
echo Press Any Key to Exit ...
pause>nul
