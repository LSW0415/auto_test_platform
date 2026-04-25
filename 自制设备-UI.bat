@echo off
:: 启动程序（使用start命令，避免.bat等待程序结束）
start "" "RDI" --product=t --project=auto-Test-UI

:: 启动后立即退出.bat窗口（可选，某些情况下可省略）
exit

