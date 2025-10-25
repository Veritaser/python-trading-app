"""
配置管理模块
处理API密钥、应用设置等配置信息
"""
import configparser
import os
import json
import logging
from typing import Dict, Optional
from cryptography.fernet import Fernet
import base64
from datetime import datetime

class ConfigManager:
    """配置管理器"""
    
    def __init__(self, config_dir: str = "config"):
        """
        初始化配置管理器
        
        Args:
            config_dir: 配置文件目录
        """
        self.config_dir = config_dir
        self.config_file = os.path.join(config_dir, "app_config.ini")
        self.api_config_file = os.path.join(config_dir, "api_config.json")
        self.key_file = os.path.join(config_dir, ".key")
        
        # 确保配置目录存在
        os.makedirs(config_dir, exist_ok=True)
        
        # 初始化配置解析器
        self.config = configparser.ConfigParser()
        
        # 设置日志
        self.logger = logging.getLogger(__name__)
        
        # 加载配置
        self._load_config()
        self._ensure_encryption_key()
    
    def _load_config(self):
        """加载配置文件"""
        # 默认配置
        default_config = {
            'APP': {
                'name': 'Python量化交易应用',
                'version': '1.0.0',
                'update_interval': '15',  # 秒
                'auto_start': 'false',
                'theme': 'light',
                'real_time_mode': 'false',  # 实时模式
                'real_time_interval': '1'   # 实时模式间隔（秒）
            },
            'TRADING': {
                'default_symbol': 'ETHUSDT',
                'risk_level': 'medium',
                'max_position_size': '0.1',
                'stop_loss_percent': '5.0',
                'take_profit_percent': '10.0'
            },
            'DISPLAY': {
                'window_width': '1200',
                'window_height': '800',
                'show_charts': 'true',
                'show_indicators': 'true',
                'decimal_places': '2'
            },
            'LOGGING': {
                'level': 'INFO',
                'file_logging': 'true',
                'max_log_files': '5',
                'max_log_size_mb': '10'
            }
        }
        
        # 如果配置文件不存在，创建默认配置
        if not os.path.exists(self.config_file):
            for section, options in default_config.items():
                self.config.add_section(section)
                for key, value in options.items():
                    self.config.set(section, key, value)
            self.save_config()
        else:
            self.config.read(self.config_file, encoding='utf-8')
            
            # 检查并添加缺失的配置项
            for section, options in default_config.items():
                if not self.config.has_section(section):
                    self.config.add_section(section)
                
                for key, value in options.items():
                    if not self.config.has_option(section, key):
                        self.config.set(section, key, value)
            
            self.save_config()
    
    def _ensure_encryption_key(self):
        """确保加密密钥存在"""
        if not os.path.exists(self.key_file):
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            self.logger.info("生成新的加密密钥")
    
    def _get_encryption_key(self) -> bytes:
        """获取加密密钥"""
        with open(self.key_file, 'rb') as f:
            return f.read()
    
    def _encrypt_data(self, data: str) -> str:
        """加密数据"""
        key = self._get_encryption_key()
        f = Fernet(key)
        encrypted_data = f.encrypt(data.encode())
        return base64.b64encode(encrypted_data).decode()
    
    def _decrypt_data(self, encrypted_data: str) -> str:
        """解密数据"""
        try:
            key = self._get_encryption_key()
            f = Fernet(key)
            decoded_data = base64.b64decode(encrypted_data.encode())
            return f.decrypt(decoded_data).decode()
        except Exception as e:
            self.logger.error(f"解密失败: {e}")
            return ""
    
    def save_config(self):
        """保存配置文件"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                self.config.write(f)
            self.logger.debug("配置文件已保存")
        except Exception as e:
            self.logger.error(f"保存配置文件失败: {e}")
    
    def get(self, section: str, key: str, fallback: str = "") -> str:
        """获取配置值"""
        try:
            return self.config.get(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def set(self, section: str, key: str, value: str):
        """设置配置值"""
        if not self.config.has_section(section):
            self.config.add_section(section)
        
        self.config.set(section, key, value)
        self.save_config()
    
    def get_int(self, section: str, key: str, fallback: int = 0) -> int:
        """获取整数配置值"""
        try:
            return self.config.getint(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def get_float(self, section: str, key: str, fallback: float = 0.0) -> float:
        """获取浮点数配置值"""
        try:
            return self.config.getfloat(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def get_boolean(self, section: str, key: str, fallback: bool = False) -> bool:
        """获取布尔配置值"""
        try:
            return self.config.getboolean(section, key)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    # API配置相关方法
    def save_api_config(self, api_key: str, secret_key: str, testnet: bool = True):
        """保存API配置（加密存储）"""
        try:
            api_config = {
                'api_key': self._encrypt_data(api_key) if api_key else "",
                'secret_key': self._encrypt_data(secret_key) if secret_key else "",
                'testnet': testnet,
                'enabled': bool(api_key and secret_key)
            }
            
            with open(self.api_config_file, 'w', encoding='utf-8') as f:
                json.dump(api_config, f, indent=2)
            
            self.logger.info("API配置已保存")
            
        except Exception as e:
            self.logger.error(f"保存API配置失败: {e}")
    
    def load_api_config(self) -> Dict:
        """加载API配置"""
        default_config = {
            'api_key': "",
            'secret_key': "",
            'testnet': True,
            'enabled': False
        }
        
        try:
            if os.path.exists(self.api_config_file):
                with open(self.api_config_file, 'r', encoding='utf-8') as f:
                    encrypted_config = json.load(f)
                
                # 解密API密钥
                api_key = self._decrypt_data(encrypted_config.get('api_key', '')) if encrypted_config.get('api_key') else ""
                secret_key = self._decrypt_data(encrypted_config.get('secret_key', '')) if encrypted_config.get('secret_key') else ""
                
                return {
                    'api_key': api_key,
                    'secret_key': secret_key,
                    'testnet': encrypted_config.get('testnet', True),
                    'enabled': encrypted_config.get('enabled', False) and bool(api_key and secret_key)
                }
            
        except Exception as e:
            self.logger.error(f"加载API配置失败: {e}")
        
        return default_config
    
    def clear_api_config(self):
        """清除API配置"""
        try:
            if os.path.exists(self.api_config_file):
                os.remove(self.api_config_file)
            self.logger.info("API配置已清除")
        except Exception as e:
            self.logger.error(f"清除API配置失败: {e}")
    
    def is_api_configured(self) -> bool:
        """检查API是否已配置"""
        api_config = self.load_api_config()
        return api_config.get('enabled', False)
    
    # 快捷方法
    def get_update_interval(self) -> int:
        """获取更新间隔（秒）"""
        return self.get_int('APP', 'update_interval', 15)
    
    def set_update_interval(self, interval: int):
        """设置更新间隔"""
        self.set('APP', 'update_interval', str(interval))
    
    def get_real_time_mode(self) -> bool:
        """获取实时模式状态"""
        return self.get_boolean('APP', 'real_time_mode', False)
    
    def set_real_time_mode(self, enabled: bool):
        """设置实时模式"""
        self.set('APP', 'real_time_mode', str(enabled).lower())
    
    def get_real_time_interval(self) -> int:
        """获取实时模式间隔"""
        return self.get_int('APP', 'real_time_interval', 1)
    
    def set_real_time_interval(self, interval: int):
        """设置实时模式间隔"""
        # 限制在0.5-5秒之间
        interval = max(0.5, min(5, interval))
        self.set('APP', 'real_time_interval', str(interval))
    
    def get_window_size(self) -> tuple:
        """获取窗口大小"""
        width = self.get_int('DISPLAY', 'window_width', 1200)
        height = self.get_int('DISPLAY', 'window_height', 800)
        return width, height
    
    def set_window_size(self, width: int, height: int):
        """设置窗口大小"""
        self.set('DISPLAY', 'window_width', str(width))
        self.set('DISPLAY', 'window_height', str(height))
    
    def get_risk_level(self) -> str:
        """获取风险等级"""
        return self.get('TRADING', 'risk_level', 'medium')
    
    def set_risk_level(self, level: str):
        """设置风险等级"""
        if level in ['low', 'medium', 'high']:
            self.set('TRADING', 'risk_level', level)
    
    def get_trading_config(self) -> Dict:
        """获取交易配置"""
        return {
            'symbol': self.get('TRADING', 'default_symbol', 'ETHUSDT'),
            'risk_level': self.get('TRADING', 'risk_level', 'medium'),
            'max_position_size': self.get_float('TRADING', 'max_position_size', 0.1),
            'stop_loss_percent': self.get_float('TRADING', 'stop_loss_percent', 5.0),
            'take_profit_percent': self.get_float('TRADING', 'take_profit_percent', 10.0)
        }
    
    def export_config(self, file_path: str) -> bool:
        """导出配置"""
        try:
            export_data = {
                'app_config': dict(self.config._sections),
                'api_configured': self.is_api_configured(),
                'export_time': str(datetime.now())
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"配置已导出到: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"导出配置失败: {e}")
            return False
    
    def import_config(self, file_path: str) -> bool:
        """导入配置"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            if 'app_config' in import_data:
                # 恢复应用配置
                for section, options in import_data['app_config'].items():
                    if not self.config.has_section(section):
                        self.config.add_section(section)
                    
                    for key, value in options.items():
                        self.config.set(section, key, value)
                
                self.save_config()
            
            self.logger.info(f"配置已从 {file_path} 导入")
            return True
            
        except Exception as e:
            self.logger.error(f"导入配置失败: {e}")
            return False