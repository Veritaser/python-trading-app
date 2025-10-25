@echo off
chcp 65001 >nul
title Python量化交易应用安装脚本

echo ================================
echo  Python量化交易应用安装脚本
echo ================================
echo.

echo 正在检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到Python环境
    echo 请先安装Python 3.8或更高版本
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

echo ✅ Python环境检查通过

echo.
echo 正在升级pip...
python -m pip install --upgrade pip

echo.
echo 正在安装依赖包，这可能需要几分钟...
pip install -r requirements.txt
if errorlevel 1 (
    echo 警告：部分依赖包安装失败，尝试单独安装...
    
    echo 安装基础包...
    pip install requests pandas numpy matplotlib seaborn
    pip install python-binance websocket-client python-dotenv pytz
    pip install plotly dash dash-bootstrap-components
    pip install cryptography loguru configparser
    pip install psutil
    
    echo 尝试安装TA-Lib...
    pip install TA-Lib
    if errorlevel 1 (
        echo 注意：TA-Lib安装失败，将使用内置技术指标计算
        echo 如需TA-Lib，请访问：https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
    )
)

echo.
echo ================================
echo  安装完成！
echo ================================
echo.
echo 使用说明：
echo 1. 双击 start.bat 启动应用
echo 2. 首次运行需要配置币安API密钥
echo 3. 建议先在测试网环境测试
echo.
echo 注意事项：
echo - 确保网络连接正常
echo - API密钥将加密保存在本地
echo - 所有交易建议仅供参考
echo - 依赖包已安装到系统Python环境
echo.
pause