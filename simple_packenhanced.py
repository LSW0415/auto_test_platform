#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RDI自动化测试系统打包工具 - 终极解决方案
"""

import os
import sys
import subprocess
from pathlib import Path

def get_python_exe():
    """获取Python解释器路径"""
    return sys.executable

def get_pip_exe():
    """获取pip可执行文件路径"""
    python_exe = get_python_exe()
    return f'"{python_exe}" -m pip'

def run_command(cmd):
    """运行命令并返回结果"""
    print(f"[执行] {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    return result

def main():
    print("="*60)
    print(" RDI自动化测试系统打包工具 - 终极解决方案 ")
    print("="*60)
    
    # 获取项目路径
    project_dir = Path(__file__).parent.absolute()
    src_dir = project_dir / "src"
    entry_file = src_dir / "project" / "__init__.py"
    
    print(f"\n[信息] 项目目录: {project_dir}")
    print(f"[信息] 源码目录: {src_dir}")
    print(f"[信息] 入口文件: {entry_file}")
    
    # 验证文件存在
    if not entry_file.exists():
        print(f"[错误] 入口文件不存在: {entry_file}")
        input("\n按回车键退出...")
        return
    
    # 清理旧的打包文件
    print("\n[信息] 清理旧的打包文件...")
    for path in [project_dir / "dist", project_dir / "build"]:
        if path.exists():
            import shutil
            shutil.rmtree(path, ignore_errors=True)
    
    # 安装PyInstaller
    print("\n[信息] 安装PyInstaller...")
    run_command(f'{get_pip_exe()} install PyInstaller')
    
    # 直接使用pip安装的PyInstaller路径
    pyinstaller_exe = project_dir / "python" / "Scripts" / "pyinstaller.exe"
    if not pyinstaller_exe.exists():
        # 尝试其他可能的路径
        pyinstaller_exe = Path(get_python_exe()).parent / "Scripts" / "pyinstaller.exe"
    
    if not pyinstaller_exe.exists():
        print("\n[错误] 未找到PyInstaller可执行文件")
        print("请手动安装PyInstaller:")
        print(f"  {get_pip_exe()} install PyInstaller")
        input("\n按回车键退出...")
        return
    
    print(f"\n[成功] 找到PyInstaller: {pyinstaller_exe}")
    
    # 执行打包
    print("\n[信息] 开始打包...")
    print("[提示] 这可能需要5-10分钟，请耐心等待...")
    
    # 构建打包命令
    cmd = f'"{pyinstaller_exe}" '
    cmd += f'--onefile '
    cmd += f'--windowed '
    cmd += f'--name=RDI_AutoTest_System '
    cmd += f'--distpath="{project_dir / "dist"}" '
    cmd += f'--workpath="{project_dir / "build"}" '
    cmd += f'--specpath="{project_dir}" '
    cmd += f'--clean '
    cmd += f'--noconfirm '
    cmd += f'"{entry_file}"'
    
    print(f"\n[执行] 打包命令: {cmd[:150]}...")
    
    # 执行打包
    result = run_command(cmd)
    
    if result.returncode == 0:
        exe_path = project_dir / "dist" / "RDI_AutoTest_System.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"\n[成功] 打包完成！")
            print(f"[信息] 输出文件: {exe_path}")
            print(f"[信息] 文件大小: {size_mb:.1f} MB")
        else:
            print(f"\n[警告] 打包完成但未找到输出文件")
    else:
        print(f"\n[错误] 打包失败，返回码: {result.returncode}")
        print("请尝试手动运行:")
        print(f"  {cmd}")
    
    print("\n" + "="*60)
    input("按回车键退出...")

if __name__ == "__main__":
    main()