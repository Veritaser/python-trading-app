#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API连接诊断工具
帮助诊断API配置和连接问题
"""

import sys
import os
import requests
import time
import json
from urllib.parse import urlencode
import hmac
import hashlib

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.config_manager import ConfigManager
from src.binance_client import BinanceAPIClient

def test_network_connectivity():
    """测试网络连接"""
    print("=== 测试网络连接 ===")
    
    # 测试常规网络连接
    test_urls = [
        "https://www.google.com",
        "https://api.binance.com/api/v3/ping",
        "https://testnet.binance.vision/api/v3/ping"
    ]
    
    for url in test_urls:
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                print(f"✅ {url} - 连接成功")
            else:
                print(f"⚠️ {url} - 状态码: {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"❌ {url} - 连接失败: {e}")
    
    print()

def test_binance_api_without_keys():
    """测试币安API（无需密钥的公共接口）"""
    print("=== 测试币安公共API ===")
    
    # 测试主网
    try:
        response = requests.get("https://api.binance.com/api/v3/ping", timeout=10)
        if response.status_code == 200:
            print("✅ 币安主网API - 连接成功")
        else:
            print(f"❌ 币安主网API - 状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 币安主网API - 连接失败: {e}")
    
    # 测试测试网
    try:
        response = requests.get("https://testnet.binance.vision/api/v3/ping", timeout=10)
        if response.status_code == 200:
            print("✅ 币安测试网API - 连接成功")
        else:
            print(f"❌ 币安测试网API - 状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 币安测试网API - 连接失败: {e}")
    
    # 测试获取ETH价格（公共接口）
    try:
        response = requests.get("https://api.binance.com/api/v3/ticker/24hr?symbol=ETHUSDT", timeout=10)
        if response.status_code == 200:
            data = response.json()
            price = data.get('lastPrice', 'N/A')
            print(f"✅ 获取ETH价格成功: {price} USDT")
        else:
            print(f"❌ 获取ETH价格失败 - 状态码: {response.status_code}")
    except Exception as e:
        print(f"❌ 获取ETH价格失败: {e}")
    
    print()

def load_and_validate_config():
    """加载并验证配置"""
    print("=== 加载API配置 ===")
    
    try:
        config_manager = ConfigManager()
        api_config = config_manager.load_api_config()
        
        print(f"API已启用: {api_config.get('enabled', False)}")
        print(f"使用测试网: {api_config.get('testnet', True)}")
        
        api_key = api_config.get('api_key', '')
        secret_key = api_config.get('secret_key', '')
        
        if api_key:
            masked_key = api_key[:8] + "..." + api_key[-8:] if len(api_key) > 16 else "***"
            print(f"API Key: {masked_key}")
        else:
            print("❌ API Key 为空")
            return None
            
        if secret_key:
            print(f"Secret Key: 已设置 (长度: {len(secret_key)})")
        else:
            print("❌ Secret Key 为空")
            return None
        
        return api_config
        
    except Exception as e:
        print(f"❌ 加载配置失败: {e}")
        return None

def test_api_with_keys(api_config):
    """使用密钥测试API"""
    print("=== 测试API认证 ===")
    
    if not api_config:
        print("❌ 没有有效的API配置")
        return
    
    try:
        # 创建API客户端
        client = BinanceAPIClient(
            api_config['api_key'],
            api_config['secret_key'],
            api_config['testnet']
        )
        
        print(f"使用环境: {'测试网' if api_config['testnet'] else '主网'}")
        print(f"API基础URL: {client.base_url}")
        
        # 测试连接
        print("\n1. 测试基础连接...")
        if client.test_connection():
            print("✅ 基础连接测试成功")
        else:
            print("❌ 基础连接测试失败")
            return
        
        # 测试服务器时间
        print("\n2. 测试服务器时间...")
        try:
            server_time = client.get_server_time()
            print(f"✅ 服务器时间: {server_time}")
        except Exception as e:
            print(f"❌ 获取服务器时间失败: {e}")
        
        # 测试获取价格（不需要认证）
        print("\n3. 测试获取价格...")
        try:
            price_data = client.get_eth_price()
            print(f"✅ ETH价格: {price_data['price']} USDT")
            print(f"   24h变化: {price_data['price_change_percent']:.2f}%")
        except Exception as e:
            print(f"❌ 获取价格失败: {e}")
        
        # 测试需要认证的接口（如果不是测试网）
        if not api_config['testnet']:
            print("\n4. 测试账户信息（需要认证）...")
            try:
                # 这里可以添加需要认证的API测试
                print("⚠️ 跳过认证测试（需要有效的API密钥权限）")
            except Exception as e:
                print(f"❌ 认证测试失败: {e}")
    
    except Exception as e:
        print(f"❌ API测试失败: {e}")
        import traceback
        traceback.print_exc()

def test_manual_request(api_config):
    """手动构造请求进行测试"""
    print("\n=== 手动请求测试 ===")
    
    if not api_config:
        print("❌ 没有有效的API配置")
        return
    
    try:
        base_url = "https://testnet.binance.vision" if api_config['testnet'] else "https://api.binance.com"
        
        # 测试不需要签名的接口
        print("1. 测试ping接口...")
        response = requests.get(f"{base_url}/api/v3/ping", timeout=10)
        print(f"   状态码: {response.status_code}")
        print(f"   响应: {response.text}")
        
        # 测试价格接口
        print("\n2. 测试价格接口...")
        response = requests.get(f"{base_url}/api/v3/ticker/24hr?symbol=ETHUSDT", timeout=10)
        print(f"   状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"   ETH价格: {data.get('lastPrice', 'N/A')}")
        else:
            print(f"   错误响应: {response.text}")
            
    except Exception as e:
        print(f"❌ 手动请求测试失败: {e}")

def check_firewall_and_proxy():
    """检查防火墙和代理设置"""
    print("\n=== 检查网络环境 ===")
    
    # 检查是否有代理设置
    import os
    http_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
    https_proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    
    if http_proxy:
        print(f"检测到HTTP代理: {http_proxy}")
    if https_proxy:
        print(f"检测到HTTPS代理: {https_proxy}")
    
    if not http_proxy and not https_proxy:
        print("✅ 未检测到代理设置")
    
    # 检查DNS解析
    print("\n检查DNS解析...")
    import socket
    try:
        ip = socket.gethostbyname('api.binance.com')
        print(f"✅ api.binance.com 解析到: {ip}")
    except Exception as e:
        print(f"❌ DNS解析失败: {e}")

def main():
    """主诊断函数"""
    print("🔍 币安API连接诊断工具")
    print("=" * 60)
    
    # 1. 测试网络连接
    test_network_connectivity()
    
    # 2. 测试币安公共API
    test_binance_api_without_keys()
    
    # 3. 检查网络环境
    check_firewall_and_proxy()
    
    # 4. 加载配置
    api_config = load_and_validate_config()
    
    # 5. 测试API认证
    if api_config and api_config.get('enabled'):
        test_api_with_keys(api_config)
        test_manual_request(api_config)
    else:
        print("\n⚠️ API配置未完成或未启用，跳过认证测试")
    
    print("\n" + "=" * 60)
    print("🎯 诊断完成！")
    print("\n💡 常见问题解决方案:")
    print("1. 如果网络连接失败 - 检查防火墙和网络设置")
    print("2. 如果DNS解析失败 - 尝试更换DNS服务器")
    print("3. 如果API认证失败 - 检查API密钥是否正确")
    print("4. 如果权限错误 - 确保API密钥有足够的权限")
    print("5. 建议先在测试网环境测试")

if __name__ == "__main__":
    main()