@echo off
chcp 65001 >nul
title Python量化交易应用

echo ================================
echo  Python量化交易应用
echo ================================
echo.

:: 检查Python环境
echo 正在检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到Python环境
    echo 请确保Python已正确安装并添加到系统PATH
    echo.
    pause
    exit /b 1
)

:: 检查依赖包
echo 正在检查依赖包...
python -c "import requests, pandas, numpy, tkinter" >nul 2>&1
if errorlevel 1 (
    echo 警告：部分依赖包未安装
    echo 请先运行 install.bat 安装依赖包
    echo.
    pause
    exit /b 1
)

:: 启动应用
echo 正在启动应用...
echo.
python main.py

:: 如果程序异常退出，暂停以查看错误信息
if errorlevel 1 (
    echo.
    echo 程序异常退出，请检查错误信息
    pause
)