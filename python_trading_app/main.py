"""
主GUI应用程序
使用tkinter创建用户界面
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import time
import logging
from datetime import datetime
import sys
import os
from typing import Dict, Optional

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.binance_client import BinanceAPIClient
from src.strategy_engine import StrategyEngine
from src.config_manager import ConfigManager

class TradingApp:
    """主应用程序类"""
    
    def __init__(self):
        # 初始化组件
        self.config_manager = ConfigManager()
        self.api_client = None
        self.strategy_engine = StrategyEngine()
        
        # 状态变量
        self.is_running = False
        self.current_data = {}
        self.last_update_time = None
        self.real_time_mode = False  # 实时模式状态
        self.real_time_timer = None  # 实时模式定时器
        
        # 设置日志
        self.setup_logging()
        
        # 创建主窗口
        self.create_main_window()
        
        # 初始化API客户端
        self.init_api_client()
        
        # 设置更新线程
        self.update_thread = None
        
        self.logger.info("应用程序初始化完成")
    
    def setup_logging(self):
        """设置日志"""
        log_level = self.config_manager.get('LOGGING', 'level', 'INFO')
        
        # 创建日志目录
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        
        # 配置日志
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(os.path.join(log_dir, f'app_{datetime.now().strftime("%Y%m%d")}.log'), encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def create_main_window(self):
        """创建主窗口"""
        self.root = tk.Tk()
        self.root.title("Python量化交易应用 v1.0")
        
        # 设置窗口大小和位置
        width, height = self.config_manager.get_window_size()
        self.root.geometry(f"{width}x{height}")
        
        # 设置深色主题
        self.setup_dark_theme()
        
        # 创建主菜单
        self.create_menu()
        
        # 创建主界面
        self.create_main_interface()
        
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_dark_theme(self):
        """设置深色主题"""
        # 深色主题配色
        self.colors = {
            'bg': '#1e1e1e',           # 主背景
            'fg': '#ffffff',           # 主文字
            'panel_bg': '#2d2d2d',     # 面板背景
            'input_bg': '#3d3d3d',     # 输入框背景
            'button_bg': '#404040',    # 按钮背景
            'select_bg': '#505050',    # 选中背景
            'border': '#555555',       # 边框颜色
            'success': '#4CAF50',      # 成功绿色
            'warning': '#FF9800',      # 警告橙色
            'error': '#F44336',        # 错误红色
            'info': '#2196F3',         # 信息蓝色
            'profit': '#00E676',       # 盈利绿色
            'loss': '#FF5252'          # 亏损红色
        }
        
        # 设置根窗口背景
        self.root.configure(bg=self.colors['bg'])
        
        # 创建并配置样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 配置深色样式
        self.style.configure('Dark.TFrame', 
                           background=self.colors['panel_bg'],
                           relief='flat',
                           borderwidth=1)
        
        self.style.configure('Dark.TLabelframe', 
                           background=self.colors['panel_bg'],
                           foreground=self.colors['fg'],
                           relief='solid',
                           borderwidth=1)
        
        self.style.configure('Dark.TLabelframe.Label', 
                           background=self.colors['panel_bg'],
                           foreground=self.colors['fg'],
                           font=('Arial', 10, 'bold'))
        
        self.style.configure('Dark.TLabel', 
                           background=self.colors['panel_bg'],
                           foreground=self.colors['fg'])
        
        self.style.configure('Dark.TButton',
                           background=self.colors['button_bg'],
                           foreground=self.colors['fg'],
                           relief='flat',
                           borderwidth=1)
        
        self.style.map('Dark.TButton',
                      background=[('active', self.colors['select_bg']),
                                ('pressed', self.colors['border'])])
        
        self.style.configure('Dark.TCombobox',
                           fieldbackground=self.colors['input_bg'],
                           background=self.colors['button_bg'],
                           foreground=self.colors['fg'],
                           borderwidth=1,
                           insertcolor=self.colors['fg'])
        
        self.style.configure('Dark.TCheckbutton',
                           background=self.colors['panel_bg'],
                           foreground=self.colors['fg'],
                           focuscolor='none')
        
        self.style.configure('Dark.Treeview',
                           background=self.colors['input_bg'],
                           foreground=self.colors['fg'],
                           fieldbackground=self.colors['input_bg'],
                           borderwidth=1,
                           relief='solid')
        
        self.style.configure('Dark.Treeview.Heading',
                           background=self.colors['button_bg'],
                           foreground=self.colors['fg'],
                           relief='flat',
                           borderwidth=1)
    
    def create_menu(self):
        """创建菜单栏"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="导出配置", command=self.export_config)
        file_menu.add_command(label="导入配置", command=self.import_config)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.on_closing)
        
        # 设置菜单
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="设置", menu=settings_menu)
        settings_menu.add_command(label="API配置", command=self.open_api_config)
        settings_menu.add_command(label="交易设置", command=self.open_trading_config)
        settings_menu.add_command(label="显示设置", command=self.open_display_config)
        
        # 帮助菜单
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="使用说明", command=self.show_help)
        help_menu.add_command(label="关于", command=self.show_about)
    
    def create_main_interface(self):
        """创建主界面 - 新布局：左侧策略，右侧数据"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, style='Dark.TFrame', padding="5")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=2)  # 左侧策略面板
        main_frame.columnconfigure(1, weight=3)  # 右侧数据面板
        main_frame.rowconfigure(1, weight=1)
        
        # 顶部控制面板（跨两列）
        self.create_control_panel(main_frame)
        
        # 左侧策略分析面板
        self.create_strategy_panel(main_frame)
        
        # 右侧数据面板
        self.create_data_panel(main_frame)
        
        # 底部状态栏（跨两列）
        self.create_status_bar(main_frame)
    
    def create_control_panel(self, parent):
        """创建控制面板"""
        control_frame = ttk.LabelFrame(parent, text="🎛️ 控制面板", style='Dark.TLabelframe', padding="10")
        control_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 启动/停止按钮
        self.start_button = ttk.Button(
            control_frame,
            text="🚀 启动监控",
            command=self.toggle_monitoring,
            style="Dark.TButton"
        )
        self.start_button.grid(row=0, column=0, padx=(0, 10))
        
        # API状态指示器
        status_label = ttk.Label(control_frame, text="API状态:", style='Dark.TLabel')
        status_label.grid(row=0, column=1, padx=(0, 5))
        self.api_status_label = tk.Label(control_frame, text="未连接", 
                                       bg=self.colors['panel_bg'], fg=self.colors['error'],
                                       font=('Arial', 9, 'bold'))
        self.api_status_label.grid(row=0, column=2, padx=(0, 20))
        
        # 更新间隔设置
        interval_label = ttk.Label(control_frame, text="更新间隔:", style='Dark.TLabel')
        interval_label.grid(row=0, column=3, padx=(0, 5))
        self.interval_var = tk.StringVar(value=str(self.config_manager.get_update_interval()))
        interval_combo = ttk.Combobox(
            control_frame,
            textvariable=self.interval_var,
            values=["5", "10", "15", "30", "60"],
            width=5,
            state="readonly",
            style="Dark.TCombobox"
        )
        interval_combo.grid(row=0, column=4, padx=(0, 5))
        interval_combo.bind('<<ComboboxSelected>>', self.on_interval_changed)
        sec_label = ttk.Label(control_frame, text="秒", style='Dark.TLabel')
        sec_label.grid(row=0, column=5, padx=(0, 20))
        
        # 实时模式复选框
        self.real_time_var = tk.BooleanVar(value=self.config_manager.get_real_time_mode())
        real_time_check = ttk.Checkbutton(
            control_frame,
            text="⚡ 实时模式",
            variable=self.real_time_var,
            command=self.toggle_real_time_mode,
            style="Dark.TCheckbutton"
        )
        real_time_check.grid(row=0, column=6, padx=(0, 5))
        
        # 实时模式间隔选择
        self.real_time_interval_var = tk.StringVar(value=str(self.config_manager.get_real_time_interval()))
        real_time_interval_combo = ttk.Combobox(
            control_frame,
            textvariable=self.real_time_interval_var,
            values=['0.5', '1', '2', '3', '5'],
            width=5,
            state="readonly",
            style="Dark.TCombobox"
        )
        real_time_interval_combo.grid(row=0, column=7, padx=(0, 5))
        real_time_interval_combo.bind('<<ComboboxSelected>>', self.on_real_time_interval_changed)
        sec2_label = ttk.Label(control_frame, text="秒", style='Dark.TLabel')
        sec2_label.grid(row=0, column=8, padx=(0, 20))
        
        # 手动刷新按钮
        refresh_button = ttk.Button(
            control_frame,
            text="🔄 手动刷新",
            command=self.manual_refresh,
            style="Dark.TButton"
        )
        refresh_button.grid(row=0, column=9, padx=(0, 10))
        
        # API配置按钮
        api_button = ttk.Button(
            control_frame,
            text="⚙️ API设置",
            command=self.open_api_config,
            style="Dark.TButton"
        )
        api_button.grid(row=0, column=10)
    
    def create_strategy_panel(self, parent):
        """创建左侧策略分析面板"""
        strategy_frame = ttk.LabelFrame(parent, text="📊 交易策略分析", style='Dark.TLabelframe', padding="5")
        strategy_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        strategy_frame.columnconfigure(0, weight=1)
        strategy_frame.rowconfigure(0, weight=1)
        
        # 创建滚动画布
        canvas = tk.Canvas(strategy_frame, bg=self.colors['panel_bg'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(strategy_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas, style='Dark.TFrame')
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # 基础策略信号
        basic_frame = ttk.LabelFrame(scrollable_frame, text="🎯 基础交易信号", style='Dark.TLabelframe', padding="10")
        basic_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        basic_frame.columnconfigure(1, weight=1)
        
        # 推荐方向
        rec_label = ttk.Label(basic_frame, text="推荐方向:", style='Dark.TLabel', font=("Arial", 10, "bold"))
        rec_label.grid(row=0, column=0, sticky=tk.W)
        self.recommendation_label = tk.Label(basic_frame, text="观望", 
                                           bg=self.colors['panel_bg'], fg=self.colors['info'],
                                           font=("Arial", 12, "bold"))
        self.recommendation_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # 信心度
        conf_label = ttk.Label(basic_frame, text="信心度:", style='Dark.TLabel', font=("Arial", 10))
        conf_label.grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.confidence_label = tk.Label(basic_frame, text="0%", 
                                        bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                        font=("Arial", 11))
        self.confidence_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=(5, 0))
        
        # 短线策略面板
        short_term_frame = ttk.LabelFrame(scrollable_frame, text="⚡ 短线策略", style='Dark.TLabelframe', padding="10")
        short_term_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        short_term_frame.columnconfigure(0, weight=1)
        
        # 短线综合信号
        st_signal_frame = ttk.Frame(short_term_frame, style='Dark.TFrame')
        st_signal_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        st_signal_frame.columnconfigure(1, weight=1)
        
        st_label = ttk.Label(st_signal_frame, text="短线信号:", style='Dark.TLabel', font=("Arial", 10, "bold"))
        st_label.grid(row=0, column=0, sticky=tk.W)
        self.short_term_signal_label = tk.Label(st_signal_frame, text="观望", 
                                               bg=self.colors['panel_bg'], fg=self.colors['info'],
                                               font=("Arial", 11, "bold"))
        self.short_term_signal_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        st_conf_label = ttk.Label(st_signal_frame, text="置信度:", style='Dark.TLabel')
        st_conf_label.grid(row=1, column=0, sticky=tk.W)
        self.short_term_confidence_label = tk.Label(st_signal_frame, text="0%", 
                                                   bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                                   font=("Arial", 10))
        self.short_term_confidence_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        # 短线策略详情
        self.short_term_text = tk.Text(short_term_frame, height=6, width=40, 
                                      bg=self.colors['input_bg'], fg=self.colors['fg'],
                                      font=("Arial", 9), wrap=tk.WORD,
                                      insertbackground=self.colors['fg'])
        self.short_term_text.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 先进策略面板
        advanced_frame = ttk.LabelFrame(scrollable_frame, text="🚀 先进策略", style='Dark.TLabelframe', padding="10")
        advanced_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        advanced_frame.columnconfigure(0, weight=1)
        
        # 先进策略综合信号
        adv_signal_frame = ttk.Frame(advanced_frame, style='Dark.TFrame')
        adv_signal_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        adv_signal_frame.columnconfigure(1, weight=1)
        
        adv_label = ttk.Label(adv_signal_frame, text="先进信号:", style='Dark.TLabel', font=("Arial", 10, "bold"))
        adv_label.grid(row=0, column=0, sticky=tk.W)
        self.advanced_signal_label = tk.Label(adv_signal_frame, text="观望", 
                                             bg=self.colors['panel_bg'], fg=self.colors['info'],
                                             font=("Arial", 11, "bold"))
        self.advanced_signal_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        adv_conf_label = ttk.Label(adv_signal_frame, text="置信度:", style='Dark.TLabel')
        adv_conf_label.grid(row=1, column=0, sticky=tk.W)
        self.advanced_confidence_label = tk.Label(adv_signal_frame, text="0%", 
                                                 bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                                 font=("Arial", 10))
        self.advanced_confidence_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0))
        
        # 先进策略详情
        self.advanced_text = tk.Text(advanced_frame, height=8, width=40, 
                                    bg=self.colors['input_bg'], fg=self.colors['fg'],
                                    font=("Arial", 9), wrap=tk.WORD,
                                    insertbackground=self.colors['fg'])
        self.advanced_text.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 支撑阻力位
        sr_frame = ttk.LabelFrame(scrollable_frame, text="📏 支撑阻力位", style='Dark.TLabelframe', padding="10")
        sr_frame.grid(row=3, column=0, sticky=(tk.W, tk.E))
        sr_frame.columnconfigure(0, weight=1)
        
        self.support_resistance_text = tk.Text(sr_frame, height=4, width=40, 
                                              bg=self.colors['input_bg'], fg=self.colors['fg'],
                                              font=("Arial", 9), wrap=tk.WORD,
                                              insertbackground=self.colors['fg'])
        self.support_resistance_text.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        # 绑定鼠标滚轮事件
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
    
    def create_data_panel(self, parent):
        """创建右侧数据面板"""
        data_frame = ttk.Frame(parent, style='Dark.TFrame')
        data_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        data_frame.columnconfigure(0, weight=1)
        data_frame.rowconfigure(1, weight=1)
        
        # 价格信息面板
        self.create_price_panel(data_frame)
        
        # 技术指标面板
        self.create_indicators_panel(data_frame)
    
    def create_price_panel(self, parent):
        """创建价格信息面板"""
        price_frame = ttk.LabelFrame(parent, text="💰 价格信息", style='Dark.TLabelframe', padding="10")
        price_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        price_frame.columnconfigure(1, weight=1)
        
        # ETH价格显示
        price_info_frame = ttk.Frame(price_frame, style='Dark.TFrame')
        price_info_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        price_info_frame.columnconfigure(1, weight=1)
        
        # 价格标签
        price_title = ttk.Label(price_info_frame, text="ETH/USDT:", style='Dark.TLabel', 
                               font=("Arial", 12, "bold"))
        price_title.grid(row=0, column=0, sticky=tk.W)
        
        self.price_label = tk.Label(price_info_frame, text="$0.00", 
                                   bg=self.colors['panel_bg'], fg=self.colors['success'],
                                   font=("Arial", 18, "bold"))
        self.price_label.grid(row=0, column=1, sticky=tk.W, padx=(10, 0))
        
        # 变化百分比
        change_title = ttk.Label(price_info_frame, text="24h变化:", style='Dark.TLabel')
        change_title.grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        
        self.change_label = tk.Label(price_info_frame, text="0.00%", 
                                    bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                    font=("Arial", 12, "bold"))
        self.change_label.grid(row=1, column=1, sticky=tk.W, padx=(10, 0), pady=(5, 0))
        
        # 详细信息网格
        details_frame = ttk.Frame(price_frame, style='Dark.TFrame')
        details_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        details_frame.columnconfigure(1, weight=1)
        details_frame.columnconfigure(3, weight=1)
        
        # 24h高价
        high_title = ttk.Label(details_frame, text="24h高:", style='Dark.TLabel')
        high_title.grid(row=0, column=0, sticky=tk.W, pady=2)
        self.high_label = tk.Label(details_frame, text="$0.00", 
                                  bg=self.colors['panel_bg'], fg=self.colors['profit'],
                                  font=("Arial", 10))
        self.high_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 20), pady=2)
        
        # 24h低价
        low_title = ttk.Label(details_frame, text="24h低:", style='Dark.TLabel')
        low_title.grid(row=0, column=2, sticky=tk.W, pady=2)
        self.low_label = tk.Label(details_frame, text="$0.00", 
                                 bg=self.colors['panel_bg'], fg=self.colors['loss'],
                                 font=("Arial", 10))
        self.low_label.grid(row=0, column=3, sticky=tk.W, padx=(5, 0), pady=2)
        
        # 成交量
        vol_title = ttk.Label(details_frame, text="24h量:", style='Dark.TLabel')
        vol_title.grid(row=1, column=0, sticky=tk.W, pady=2)
        self.volume_label = tk.Label(details_frame, text="0 ETH", 
                                    bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                    font=("Arial", 10))
        self.volume_label.grid(row=1, column=1, sticky=tk.W, padx=(5, 20), pady=2)
        
        # 市场类型
        market_title = ttk.Label(details_frame, text="市场:", style='Dark.TLabel')
        market_title.grid(row=1, column=2, sticky=tk.W, pady=2)
        self.market_type_label = tk.Label(details_frame, text="未知", 
                                         bg=self.colors['panel_bg'], fg=self.colors['warning'],
                                         font=("Arial", 10))
        self.market_type_label.grid(row=1, column=3, sticky=tk.W, padx=(5, 0), pady=2)
        
        # 数据源信息
        source_frame = ttk.Frame(price_frame, style='Dark.TFrame')
        source_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        source_frame.columnconfigure(1, weight=1)
        
        source_title = ttk.Label(source_frame, text="数据源:", style='Dark.TLabel')
        source_title.grid(row=0, column=0, sticky=tk.W)
        
        self.data_source_label = tk.Label(source_frame, text="未连接", 
                                         bg=self.colors['panel_bg'], fg=self.colors['error'],
                                         font=("Arial", 9))
        self.data_source_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        self.source_label = tk.Label(source_frame, text="", 
                                    bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                    font=("Arial", 9))
        self.source_label.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(2, 0))
    
    def create_indicators_panel(self, parent):
        """创建技术指标面板"""
        indicators_frame = ttk.LabelFrame(parent, text="📈 技术指标", style='Dark.TLabelframe', padding="10")
        indicators_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        indicators_frame.columnconfigure(0, weight=1)
        indicators_frame.rowconfigure(0, weight=1)
        
        # 创建树形视图显示指标
        columns = ("指标", "数值", "信号", "描述")
        self.indicators_tree = ttk.Treeview(indicators_frame, columns=columns, show="headings", 
                                          height=12, style='Dark.Treeview')
        
        for col in columns:
            self.indicators_tree.heading(col, text=col)
        
        # 设置列宽
        self.indicators_tree.column("指标", width=80)
        self.indicators_tree.column("数值", width=80)
        self.indicators_tree.column("信号", width=100)
        self.indicators_tree.column("描述", width=300)
        
        self.indicators_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 添加滚动条
        tree_scrollbar = ttk.Scrollbar(indicators_frame, orient=tk.VERTICAL, command=self.indicators_tree.yview)
        tree_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.indicators_tree.configure(yscrollcommand=tree_scrollbar.set)
    
    def create_status_bar(self, parent):
        """创建状态栏"""
        status_frame = ttk.Frame(parent, style='Dark.TFrame')
        status_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        status_frame.columnconfigure(2, weight=1)
        
        status_title = ttk.Label(status_frame, text="状态:", style='Dark.TLabel', font=("Arial", 9))
        status_title.grid(row=0, column=0, sticky=tk.W)
        
        self.status_label = tk.Label(status_frame, text="就绪", 
                                    bg=self.colors['panel_bg'], fg=self.colors['success'],
                                    font=("Arial", 9))
        self.status_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))
        
        # 实时模式状态
        self.real_time_status_label = tk.Label(status_frame, text="", 
                                              bg=self.colors['panel_bg'], fg=self.colors['success'],
                                              font=("Arial", 9))
        self.real_time_status_label.grid(row=0, column=2, sticky=tk.W, padx=(10, 0))
        
        self.last_update_label = tk.Label(status_frame, text="", 
                                         bg=self.colors['panel_bg'], fg=self.colors['fg'],
                                         font=("Arial", 9))
        self.last_update_label.grid(row=0, column=3, sticky=tk.E)
    
    def init_api_client(self):
        """初始化API客户端"""
        try:
            api_config = self.config_manager.load_api_config()
            
            if api_config['enabled']:
                self.api_client = BinanceAPIClient(
                    api_config['api_key'],
                    api_config['secret_key'],
                    api_config['testnet']
                )
                
                # 测试连接
                if self.api_client.test_connection():
                    self.api_status_label.config(text="已连接", fg=self.colors['success'])
                    self.logger.info("API连接成功")
                    
                    # 显示当前使用的API端点
                    env_text = "测试网" if api_config['testnet'] else "主网"
                else:
                    self.api_status_label.config(text="连接失败", fg=self.colors['warning'])
                    self.logger.warning("API连接失败，将使用备用数据源")
            else:
                self.api_status_label.config(text="未配置", fg=self.colors['warning'])
                
        except Exception as e:
            self.logger.error(f"初始化API客户端失败: {e}")
            self.api_status_label.config(text="错误", fg=self.colors['error'])
    
    def toggle_real_time_mode(self):
        """切换实时模式"""
        self.real_time_mode = self.real_time_var.get()
        self.config_manager.set_real_time_mode(self.real_time_mode)
        
        if self.real_time_mode:
            interval = self.config_manager.get_real_time_interval()
            self.real_time_status_label.config(
                text=f"🔄 实时模式 ({interval}s)",
                foreground="green"
            )
            self.logger.info("启用实时模式")
            if self.is_running:
                self.start_real_time_updates()
        else:
            self.real_time_status_label.config(text="", foreground="black")
            self.logger.info("禁用实时模式")
            self.stop_real_time_updates()
    
    def start_real_time_updates(self):
        """启动实时更新"""
        if self.real_time_mode and self.is_running:
            interval = self.config_manager.get_real_time_interval() * 1000  # 转换为毫秒
            self.real_time_timer = self.root.after(interval, self.real_time_update)
    
    def stop_real_time_updates(self):
        """停止实时更新"""
        if self.real_time_timer:
            self.root.after_cancel(self.real_time_timer)
            self.real_time_timer = None
    
    def real_time_update(self):
        """实时更新函数"""
        if self.real_time_mode and self.is_running:
            # 在后台线程中更新数据，避免阻塞UI
            threading.Thread(target=self.update_data, daemon=True).start()
            # 安排下一次更新
            self.start_real_time_updates()
    
    def toggle_monitoring(self):
        """切换监控状态"""
        if not self.is_running:
            self.start_monitoring()
        else:
            self.stop_monitoring()
    
    def start_monitoring(self):
        """开始监控"""
        self.is_running = True
        self.start_button.config(text="⏹️ 停止监控")
        self.status_label.config(text="监控运行中...")
        
        # 启动更新线程
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        self.update_thread.start()
        
        # 如果启用了实时模式，启动实时更新
        if self.real_time_mode:
            self.start_real_time_updates()
        
        self.logger.info("开始监控")
    
    def stop_monitoring(self):
        """停止监控"""
        self.is_running = False
        self.start_button.config(text="🚀 启动监控")
        self.status_label.config(text="监控已停止")
        
        # 停止实时更新
        self.stop_real_time_updates()
        
        self.logger.info("停止监控")
    
    def update_loop(self):
        """更新循环"""
        while self.is_running:
            try:
                # 如果不是实时模式，才在这里更新数据
                if not self.real_time_mode:
                    self.update_data()
                    interval = self.config_manager.get_update_interval()
                    time.sleep(interval)
                else:
                    # 实时模式下，这个循环只负责保持运行状态
                    time.sleep(1)
            except Exception as e:
                self.logger.error(f"更新循环错误: {e}")
                time.sleep(5)  # 出错时等待5秒后重试
    
    def update_data(self):
        """更新数据"""
        try:
            self.root.after(0, lambda: self.status_label.config(text="正在更新数据...", fg=self.colors['info']))
            
            if self.api_client:
                # 获取实时价格
                price_data = self.api_client.get_eth_price()
                
                # 获取K线数据用于技术分析
                kline_data = self.api_client.get_kline_data('ETHUSDT', '1m', 100)
                
                # 生成技术分析信号
                signals = self.strategy_engine.generate_signals(kline_data)
                
                # 计算支撑阻力位
                support_resistance = self.strategy_engine.calculate_support_resistance(kline_data)
                
                # 生成短线策略分析
                short_term_analysis = self.strategy_engine.get_short_term_strategy_analysis(kline_data)
                
                # 生成先进策略分析
                advanced_analysis = self.strategy_engine.get_advanced_strategy_analysis(kline_data)
                
                # 更新界面
                self.root.after(0, lambda: self.update_ui(price_data, signals, support_resistance, 
                                                         short_term_analysis, advanced_analysis))
                
                self.current_data = {
                    'price': price_data,
                    'signals': signals,
                    'support_resistance': support_resistance,
                    'short_term': short_term_analysis,
                    'advanced': advanced_analysis,
                    'source': '币安实时数据'
                }
                
            else:
                # 使用模拟数据
                self.root.after(0, lambda: self.status_label.config(text="使用模拟数据", fg=self.colors['warning']))
                
        except Exception as e:
            error_msg = f"更新数据失败: {e}"
            self.logger.error(error_msg)
            self.root.after(0, lambda: self.status_label.config(text=error_msg, fg=self.colors['error']))
    
    def update_ui(self, price_data: Dict, signals: Dict, support_resistance: Dict, 
                  short_term_analysis: Dict = None, advanced_analysis: Dict = None):
        """更新用户界面"""
        try:
            # 更新价格信息
            self.price_label.config(text=f"${price_data['price']:.2f}", fg=self.colors['fg'])
            
            change_percent = price_data['price_change_percent']
            change_text = f"{change_percent:+.2f}%"
            change_color = self.colors['profit'] if change_percent >= 0 else self.colors['loss']
            self.change_label.config(text=change_text, fg=change_color)
            
            self.high_label.config(text=f"${price_data['high_24h']:.2f}", fg=self.colors['fg'])
            self.low_label.config(text=f"${price_data['low_24h']:.2f}", fg=self.colors['fg'])
            self.volume_label.config(text=f"{price_data['volume']:.0f} ETH", fg=self.colors['fg'])
            
            # 更新市场类型显示
            market_type = price_data.get('market_type', 'unknown')
            if market_type == 'futures':
                self.market_type_label.config(text="U本位合约", fg=self.colors['info'])
                self.data_source_label.config(text="币安合约API", fg=self.colors['success'])
            elif market_type == 'spot':
                self.market_type_label.config(text="现货(备用)", fg=self.colors['warning'])
                self.data_source_label.config(text="币安现货API", fg=self.colors['warning'])
            else:
                self.market_type_label.config(text="备用数据", fg=self.colors['fg'])
                self.data_source_label.config(text="第三方API", fg=self.colors['fg'])
            
            # 更新综合信号
            overall = signals.get('overall', {})
            recommendation = overall.get('recommendation', '观望')
            confidence = overall.get('confidence', 0)
            
            self.recommendation_label.config(text=recommendation, fg=self.colors['fg'])
            self.confidence_label.config(text=f"{confidence:.1f}%", fg=self.colors['fg'])
            
            # 设置推荐颜色（合约交易）
            if '做多' in recommendation:
                rec_color = self.colors['profit']
            elif '做空' in recommendation:
                rec_color = self.colors['loss']
            elif '观望' in recommendation:
                rec_color = self.colors['info']
            else:
                rec_color = self.colors['fg']
            self.recommendation_label.config(fg=rec_color)
            
            # 更新技术指标表格
            self.update_indicators_tree(signals)
            
            # 更新支撑阻力位
            self.update_support_resistance(support_resistance)
            
            # 更新短线策略分析
            if short_term_analysis:
                self.update_short_term_analysis(short_term_analysis)
            
            # 更新先进策略分析
            if advanced_analysis:
                self.update_advanced_analysis(advanced_analysis)
            
            # 更新状态
            self.last_update_time = datetime.now()
            self.status_label.config(text="✅ 数据更新完成", fg=self.colors['success'])
            self.last_update_label.config(text=f"最后更新: {self.last_update_time.strftime('%H:%M:%S')}", fg=self.colors['fg'])
            
        except Exception as e:
            self.logger.error(f"更新UI失败: {e}")
            self.status_label.config(text=f"❌ 更新失败: {str(e)}", fg=self.colors['error'])
    
    def update_indicators_tree(self, signals: Dict):
        """更新技术指标树形视图"""
        # 清空现有数据
        for item in self.indicators_tree.get_children():
            self.indicators_tree.delete(item)
        
        # 添加指标数据
        indicators_info = [
            ("RSI", f"{signals.get('rsi', {}).get('value', 0):.1f}", 
             signals.get('rsi', {}).get('signal', ''), 
             signals.get('rsi', {}).get('description', '')),
            
            ("移动平均", f"{signals.get('ma', {}).get('sma_20', 0):.2f}", 
             signals.get('ma', {}).get('signal', ''), 
             signals.get('ma', {}).get('description', '')),
            
            ("布林带", f"{signals.get('bollinger', {}).get('middle', 0):.2f}", 
             signals.get('bollinger', {}).get('signal', ''), 
             signals.get('bollinger', {}).get('description', '')),
            
            ("MACD", f"{signals.get('macd', {}).get('macd', 0):.4f}", 
             signals.get('macd', {}).get('signal', ''), 
             signals.get('macd', {}).get('description', '')),
            
            ("成交量", f"{signals.get('volume', {}).get('current', 0):.0f}", 
             signals.get('volume', {}).get('signal', ''), 
             signals.get('volume', {}).get('description', ''))
        ]
        
        for info in indicators_info:
            self.indicators_tree.insert("", "end", values=info)
    
    def update_support_resistance(self, sr_data: Dict):
        """更新支撑阻力位"""
        self.support_resistance_text.delete(1.0, tk.END)
        
        text = "🔴 阻力位:\n"
        for level in sr_data.get('resistance_levels', []):
            text += f"  ${level:.2f}\n"
        
        text += "\n🟢 支撑位:\n"
        for level in sr_data.get('support_levels', []):
            text += f"  ${level:.2f}\n"
        
        text += f"\n📊 {sr_data.get('description', '')}"
        
        self.support_resistance_text.insert(1.0, text)
    
    def update_short_term_analysis(self, st_data: Dict):
        """更新短线策略分析"""
        # 更新短线信号标签
        overall_signal = st_data.get('overall_signal', '观望')
        confidence = st_data.get('confidence', 0)
        
        self.short_term_signal_label.config(text=overall_signal)
        self.short_term_confidence_label.config(text=f"{confidence:.1f}%")
        
        # 设置信号颜色
        if '做多' in overall_signal:
            signal_color = "green"
        elif '做空' in overall_signal:
            signal_color = "red"
        else:
            signal_color = "blue"
        self.short_term_signal_label.config(foreground=signal_color)
        
        # 更新详细分析文本
        self.short_term_text.delete(1.0, tk.END)
        
        text = f"📈 {st_data.get('description', '暂无分析')}\n\n"
        
        # 显示各策略详情
        strategies = st_data.get('strategies', {})
        active_strategies = st_data.get('active_strategies', [])
        
        if active_strategies:
            text += "🎯 活跃策略:\n"
            
            for strategy in active_strategies:
                strategy_data = strategies.get(strategy, {})
                strategy_name = {
                    'support_resistance': '支撑阻力位突破',
                    'trend_line': '趋势线交易',
                    'candlestick': '蜡烛图形态'
                }.get(strategy, strategy)
                
                signal = strategy_data.get('signal', '观望')
                conf = strategy_data.get('confidence', 0)
                desc = strategy_data.get('description', '')
                
                text += f"• {strategy_name}: {signal} ({conf:.0f}%)\n"
                if desc and len(desc) < 50:  # 只显示简短描述
                    text += f"  {desc}\n"
        else:
            text += "⏳ 暂无明确的短线交易机会\n"
            text += "建议继续观察市场动态"
        
        # 显示信号统计
        signal_count = st_data.get('signal_count', {})
        if signal_count.get('total', 0) > 0:
            text += f"\n📊 信号统计: 做多{signal_count.get('long', 0)} | 做空{signal_count.get('short', 0)}"
        
        self.short_term_text.insert(1.0, text)
    
    def update_advanced_analysis(self, advanced_data: Dict):
        """更新先进策略分析"""
        # 更新先进分析标签
        overall_signal = advanced_data.get('overall_signal', '观望')
        confidence = advanced_data.get('confidence', 0)
        
        # 创建标签如果不存在
        if not hasattr(self, 'advanced_signal_label'):
            self.advanced_signal_label = tk.Label(self.strategy_frame, text="观望", 
                                                  font=("Arial", 12, "bold"),
                                                  bg=self.colors['bg'], fg=self.colors['fg'])
            self.advanced_signal_label.pack(pady=2)
            
        if not hasattr(self, 'advanced_confidence_label'):
            self.advanced_confidence_label = tk.Label(self.strategy_frame, text="0.0%",
                                                       bg=self.colors['bg'], fg=self.colors['fg'])
            self.advanced_confidence_label.pack(pady=2)
        
        # 更新标签内容
        self.advanced_signal_label.config(text=overall_signal)
        self.advanced_confidence_label.config(text=f"{confidence:.1f}%")
        
        # 设置信号颜色
        if '做多' in overall_signal:
            signal_color = self.colors['profit']
        elif '做空' in overall_signal:
            signal_color = self.colors['loss']
        else:
            signal_color = self.colors['info']
        self.advanced_signal_label.config(fg=signal_color)
        
        # 创建先进分析文本框如果不存在
        if not hasattr(self, 'advanced_text'):
            tk.Label(self.strategy_frame, text="📊 先进策略分析:", 
                     font=("Arial", 10, "bold"),
                     bg=self.colors['bg'], fg=self.colors['accent']).pack(anchor="w", pady=(10,5))
            
            self.advanced_text = scrolledtext.ScrolledText(
                self.strategy_frame, height=8, width=40,
                bg=self.colors['bg'], fg=self.colors['fg'],
                font=("Consolas", 9),
                insertbackground=self.colors['fg']
            )
            self.advanced_text.pack(pady=5, padx=5, fill="x")
        
        # 更新详细分析文本
        self.advanced_text.delete(1.0, tk.END)
        
        text = f"🚀 {advanced_data.get('description', '暂无分析')}\n\n"
        
        # 显示各策略详情
        strategies = advanced_data.get('strategies', {})
        active_strategies = advanced_data.get('active_strategies', [])
        
        if active_strategies:
            text += "⚡ 活跃策略:\n"
            
            for strategy in active_strategies:
                strategy_data = strategies.get(strategy, {})
                strategy_name = {
                    'volume_price_trend': '量价趋势分析',
                    'order_flow_imbalance': '订单流失衡',
                    'market_microstructure': '市场微观结构',
                    'liquidity_hunting': '流动性猎杀',
                    'smart_money_concepts': '聪明钱概念'
                }.get(strategy, strategy)
                
                signal = strategy_data.get('signal', '观望')
                conf = strategy_data.get('confidence', 0)
                desc = strategy_data.get('description', '')
                
                text += f"• {strategy_name}: {signal} ({conf:.0f}%)\n"
                if desc and len(desc) < 80:  # 显示详细描述
                    text += f"  {desc}\n"
        else:
            text += "⏳ 暂无明确的先进交易信号\n"
            text += "市场正在观察期，等待最佳入场时机"
        
        # 显示信号统计
        signal_count = advanced_data.get('signal_count', {})
        if signal_count.get('total', 0) > 0:
            text += f"\n📈 信号统计: 做多{signal_count.get('long', 0)} | 做空{signal_count.get('short', 0)}"
        
        # 显示市场状态
        market_state = advanced_data.get('market_state', {})
        if market_state:
            text += f"\n🎯 市场状态: {market_state.get('state', '未知')}"
            if market_state.get('trend'):
                text += f" | 趋势: {market_state.get('trend')}"
        
        self.advanced_text.insert(1.0, text)
    
    def manual_refresh(self):
        """手动刷新"""
        if not self.is_running:
            threading.Thread(target=self.update_data, daemon=True).start()
    
    def on_interval_changed(self, event):
        """更新间隔改变"""
        new_interval = int(self.interval_var.get())
        self.config_manager.set_update_interval(new_interval)
    
    def on_real_time_interval_changed(self, event):
        """实时间隔改变"""
        new_interval = float(self.real_time_interval_var.get())
        self.config_manager.set_real_time_interval(new_interval)
        
        # 更新状态显示
        if self.real_time_mode:
            self.real_time_status_label.config(
                text=f"🔄 实时模式 ({new_interval}s)",
                foreground="green"
            )
            
            # 如果正在运行实时更新，重新启动以应用新间隔
            if self.is_running:
                self.stop_real_time_updates()
                self.start_real_time_updates()
    
    def open_api_config(self):
        """打开API配置窗口"""
        APIConfigWindow(self.root, self.config_manager, self.on_api_config_changed)
    
    def on_api_config_changed(self):
        """API配置改变回调"""
        self.init_api_client()
    
    def open_trading_config(self):
        """打开交易配置窗口"""
        TradingConfigWindow(self.root, self.config_manager)
    
    def open_display_config(self):
        """打开显示配置窗口"""
        DisplayConfigWindow(self.root, self.config_manager)
    
    def export_config(self):
        """导出配置"""
        filename = filedialog.asksaveasfilename(
            title="导出配置",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            if self.config_manager.export_config(filename):
                messagebox.showinfo("成功", "配置导出成功！")
            else:
                messagebox.showerror("错误", "配置导出失败！")
    
    def import_config(self):
        """导入配置"""
        filename = filedialog.askopenfilename(
            title="导入配置",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            if self.config_manager.import_config(filename):
                messagebox.showinfo("成功", "配置导入成功！请重启应用程序以生效。")
            else:
                messagebox.showerror("错误", "配置导入失败！")
    
    def show_help(self):
        """显示帮助"""
        help_text = """
Python量化交易应用使用说明

1. API配置
   - 设置 → API配置
   - 输入币安API密钥和Secret密钥
   - 选择测试网或实盘环境
   - 测试连接确保配置正确

2. 开始监控
   - 点击"启动监控"按钮
   - 应用将定期获取实时数据
   - 查看技术分析信号和建议

3. 技术指标说明
   - RSI: 相对强弱指数，超买超卖指标
   - 移动平均: 价格趋势指标
   - 布林带: 价格波动范围指标
   - MACD: 趋势和动量指标
   - 成交量: 市场活跃度指标

4. 交易建议
   - 基于多种技术指标综合分析
   - 提供买入/卖出/持有建议
   - 显示信心度作为参考

注意：本应用仅供学习和参考，不构成投资建议！
        """
        
        HelpWindow(self.root, "使用说明", help_text)
    
    def show_about(self):
        """显示关于信息"""
        about_text = """
Python量化交易应用 v1.0

这是一个基于Python开发的量化交易分析工具，
用于ETH/USDT交易对的实时监控和技术分析。

主要功能：
• 实时价格监控
• 技术指标分析
• 交易信号生成
• 支撑阻力位计算
• 风险管理工具

开发语言：Python
GUI框架：Tkinter
数据来源：币安API

免责声明：
本软件仅供学习和研究使用，所有交易建议
仅供参考，不构成投资建议。使用者需要
自行承担投资风险。

版权所有 © 2025
        """
        
        HelpWindow(self.root, "关于", about_text)
    
    def on_closing(self):
        """窗口关闭事件"""
        if self.is_running:
            self.stop_monitoring()
        
        # 保存窗口大小
        geometry = self.root.geometry()
        if 'x' in geometry:
            size_part = geometry.split('+')[0]
            if 'x' in size_part:
                width, height = size_part.split('x')
                self.config_manager.set_window_size(int(width), int(height))
        
        self.root.destroy()
    
    def run(self):
        """运行应用程序"""
        self.root.mainloop()

# 配置窗口类
class APIConfigWindow:
    """API配置窗口"""
    
    def __init__(self, parent, config_manager, callback=None):
        self.config_manager = config_manager
        self.callback = callback
        
        # 创建配置窗口
        self.window = tk.Toplevel(parent)
        self.window.title("API配置")
        self.window.geometry("550x600")  # 进一步增加窗口大小
        self.window.resizable(True, True)  # 允许调整大小
        self.window.minsize(500, 550)  # 设置最小尺寸
        
        # 使窗口模态
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_current_config()
        
        # 居中显示
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (self.window.winfo_width() // 2)
        y = (self.window.winfo_screenheight() // 2) - (self.window.winfo_height() // 2)
        self.window.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """创建控件"""
        # 创建主容器，使用grid布局
        self.window.grid_rowconfigure(0, weight=1)
        self.window.grid_columnconfigure(0, weight=1)
        
        # 创建滚动框架
        canvas = tk.Canvas(self.window, bg='white')
        scrollbar = ttk.Scrollbar(self.window, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # 配置滚动
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 布局滚动组件
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        
        # 主内容框架
        main_frame = ttk.Frame(scrollable_frame, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, text="币安API配置", font=("Arial", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # API Key区域
        api_frame = ttk.LabelFrame(main_frame, text="API密钥", padding="10")
        api_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(api_frame, text="API Key:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.api_key_var = tk.StringVar()
        api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*")
        api_key_entry.pack(pady=(5, 10), fill=tk.X)
        
        ttk.Label(api_frame, text="Secret Key:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.secret_key_var = tk.StringVar()
        secret_key_entry = ttk.Entry(api_frame, textvariable=self.secret_key_var, width=50, show="*")
        secret_key_entry.pack(pady=(5, 0), fill=tk.X)
        
        # 环境选择
        env_frame = ttk.LabelFrame(main_frame, text="环境选择", padding="10")
        env_frame.pack(fill=tk.X, pady=(10, 10))
        
        self.testnet_var = tk.BooleanVar(value=True)
        
        ttk.Radiobutton(
            env_frame,
            text="测试网（推荐新手使用，安全无风险）",
            variable=self.testnet_var,
            value=True
        ).pack(anchor=tk.W, pady=2)
        
        ttk.Radiobutton(
            env_frame,
            text="实盘（谨慎使用，涉及真实资金）",
            variable=self.testnet_var,
            value=False
        ).pack(anchor=tk.W, pady=2)
        
        # 说明文本
        info_frame = ttk.LabelFrame(main_frame, text="使用说明", padding="10")
        info_frame.pack(fill=tk.X, pady=(10, 10))
        
        info_text = """1. 请在币安官网申请API密钥
2. 确保API密钥具有"读取"权限
3. 测试网环境安全无风险，适合学习使用
4. 实盘环境请谨慎设置，注意资金安全
5. 配置信息将加密保存在本地"""
        
        ttk.Label(info_frame, text=info_text.strip(), justify=tk.LEFT, font=("Arial", 9)).pack(anchor=tk.W)
        
        # 状态显示区域
        status_frame = ttk.LabelFrame(main_frame, text="状态", padding="10")
        status_frame.pack(fill=tk.X, pady=(10, 10))
        
        self.status_label = ttk.Label(status_frame, text="📝 请输入API配置信息", font=("Arial", 10, "bold"))
        self.status_label.pack()
        
        # 按钮区域 - 使用固定框架确保显示
        button_container = ttk.Frame(main_frame)
        button_container.pack(fill=tk.X, pady=(20, 0))
        
        # 第一行按钮
        btn_row1 = ttk.Frame(button_container)
        btn_row1.pack(fill=tk.X, pady=(0, 5))
        
        self.test_btn = ttk.Button(
            btn_row1,
            text="🔍 测试连接",
            command=self.test_connection,
            width=20
        )
        self.test_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.save_btn = ttk.Button(
            btn_row1,
            text="💾 保存配置",
            command=self.save_config,
            width=20
        )
        self.save_btn.pack(side=tk.LEFT)
        
        # 第二行按钮
        btn_row2 = ttk.Frame(button_container)
        btn_row2.pack(fill=tk.X, pady=(5, 0))
        
        self.clear_btn = ttk.Button(
            btn_row2,
            text="🗑️ 清除配置",
            command=self.clear_config,
            width=20
        )
        self.clear_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.cancel_btn = ttk.Button(
            btn_row2,
            text="❌ 取消",
            command=self.window.destroy,
            width=20
        )
        self.cancel_btn.pack(side=tk.LEFT)
        
        # 确保画布能够滚动到底部
        self.window.after(100, lambda: canvas.configure(scrollregion=canvas.bbox("all")))
    
    def load_current_config(self):
        """加载当前配置"""
        try:
            config = self.config_manager.load_api_config()
            self.api_key_var.set(config.get('api_key', ''))
            self.secret_key_var.set(config.get('secret_key', ''))
            self.testnet_var.set(config.get('testnet', True))
            
            if config.get('enabled', False):
                self.status_label.config(text="✅ API已配置并可用", foreground="green")
            else:
                self.status_label.config(text="📝 请输入API配置信息", foreground="blue")
        except Exception as e:
            self.status_label.config(text=f"❌ 加载配置失败: {str(e)}", foreground="red")
    
    def test_connection(self):
        """测试连接"""
        api_key = self.api_key_var.get().strip()
        secret_key = self.secret_key_var.get().strip()
        testnet = self.testnet_var.get()
        
        if not api_key or not secret_key:
            self.status_label.config(text="❌ 请输入完整的API密钥信息", foreground="red")
            return
        
        try:
            # 禁用测试按钮防止重复点击
            self.test_btn.config(state='disabled')
            self.status_label.config(text="🔄 正在测试连接，请稍候...", foreground="blue")
            self.window.update()
            
            client = BinanceAPIClient(api_key, secret_key, testnet)
            
            if client.test_connection():
                self.status_label.config(text="✅ 连接测试成功！可以保存配置", foreground="green")
                # 启用保存按钮
                self.save_btn.config(state='normal')
            else:
                self.status_label.config(text="❌ 连接测试失败，请检查密钥", foreground="red")
                
        except Exception as e:
            self.status_label.config(text=f"❌ 连接失败: {str(e)}", foreground="red")
        finally:
            # 重新启用测试按钮
            self.test_btn.config(state='normal')
    
    def save_config(self):
        """保存配置"""
        api_key = self.api_key_var.get().strip()
        secret_key = self.secret_key_var.get().strip()
        testnet = self.testnet_var.get()
        
        if not api_key or not secret_key:
            self.status_label.config(text="❌ 请输入完整的API密钥信息", foreground="red")
            return
        
        try:
            self.save_btn.config(state='disabled')
            self.status_label.config(text="💾 正在保存配置...", foreground="blue")
            self.window.update()
            
            self.config_manager.save_api_config(api_key, secret_key, testnet)
            self.status_label.config(text="✅ 配置保存成功！", foreground="green")
            
            if self.callback:
                self.callback()
                
        except Exception as e:
            self.status_label.config(text=f"❌ 保存失败: {str(e)}", foreground="red")
        finally:
            self.save_btn.config(state='normal')
    
    def clear_config(self):
        """清除配置"""
        if messagebox.askyesno("确认", "确定要清除API配置吗？\n这将删除本地保存的所有API信息。"):
            try:
                self.config_manager.clear_api_config()
                self.api_key_var.set("")
                self.secret_key_var.set("")
                self.testnet_var.set(True)
                self.status_label.config(text="🗑️ 配置已清除", foreground="orange")
                
                if self.callback:
                    self.callback()
            except Exception as e:
                self.status_label.config(text=f"❌ 清除失败: {str(e)}", foreground="red")

class TradingConfigWindow:
    """交易配置窗口"""
    
    def __init__(self, parent, config_manager):
        self.config_manager = config_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("交易设置")
        self.window.geometry("400x300")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_current_config()
        
        # 居中显示
        self.center_window()
    
    def center_window(self):
        """居中显示窗口"""
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (self.window.winfo_width() // 2)
        y = (self.window.winfo_screenheight() // 2) - (self.window.winfo_height() // 2)
        self.window.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """创建控件"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        ttk.Label(main_frame, text="交易设置", font=("Arial", 14, "bold")).pack(pady=(0, 20))
        
        # 风险等级
        ttk.Label(main_frame, text="风险等级:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.risk_var = tk.StringVar()
        risk_combo = ttk.Combobox(
            main_frame,
            textvariable=self.risk_var,
            values=["low", "medium", "high"],
            state="readonly"
        )
        risk_combo.pack(pady=(5, 15), fill=tk.X)
        
        # 最大仓位
        ttk.Label(main_frame, text="最大仓位比例:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.position_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.position_var).pack(pady=(5, 15), fill=tk.X)
        
        # 止损比例
        ttk.Label(main_frame, text="止损比例 (%):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.stop_loss_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.stop_loss_var).pack(pady=(5, 15), fill=tk.X)
        
        # 止盈比例
        ttk.Label(main_frame, text="止盈比例 (%):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.take_profit_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.take_profit_var).pack(pady=(5, 15), fill=tk.X)
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        ttk.Button(button_frame, text="保存", command=self.save_config).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="取消", command=self.window.destroy).pack(side=tk.RIGHT)
    
    def load_current_config(self):
        """加载当前配置"""
        self.risk_var.set(self.config_manager.get('TRADING', 'risk_level', 'medium'))
        self.position_var.set(self.config_manager.get('TRADING', 'max_position_size', '0.1'))
        self.stop_loss_var.set(self.config_manager.get('TRADING', 'stop_loss_percent', '5.0'))
        self.take_profit_var.set(self.config_manager.get('TRADING', 'take_profit_percent', '10.0'))
    
    def save_config(self):
        """保存配置"""
        try:
            self.config_manager.set('TRADING', 'risk_level', self.risk_var.get())
            self.config_manager.set('TRADING', 'max_position_size', self.position_var.get())
            self.config_manager.set('TRADING', 'stop_loss_percent', self.stop_loss_var.get())
            self.config_manager.set('TRADING', 'take_profit_percent', self.take_profit_var.get())
            
            messagebox.showinfo("成功", "交易设置已保存！")
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存设置失败: {e}")

class DisplayConfigWindow:
    """显示配置窗口"""
    
    def __init__(self, parent, config_manager):
        self.config_manager = config_manager
        
        self.window = tk.Toplevel(parent)
        self.window.title("显示设置")
        self.window.geometry("350x250")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()
        
        self.create_widgets()
        self.load_current_config()
        self.center_window()
    
    def center_window(self):
        """居中显示窗口"""
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (self.window.winfo_width() // 2)
        y = (self.window.winfo_screenheight() // 2) - (self.window.winfo_height() // 2)
        self.window.geometry(f"+{x}+{y}")
    
    def create_widgets(self):
        """创建控件"""
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        ttk.Label(main_frame, text="显示设置", font=("Arial", 14, "bold")).pack(pady=(0, 20))
        
        # 小数位数
        ttk.Label(main_frame, text="价格小数位数:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.decimal_var = tk.StringVar()
        decimal_combo = ttk.Combobox(
            main_frame,
            textvariable=self.decimal_var,
            values=["0", "1", "2", "3", "4"],
            state="readonly"
        )
        decimal_combo.pack(pady=(5, 15), fill=tk.X)
        
        # 显示选项
        options_frame = ttk.LabelFrame(main_frame, text="显示选项", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.show_charts_var = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="显示图表",
            variable=self.show_charts_var
        ).pack(anchor=tk.W)
        
        self.show_indicators_var = tk.BooleanVar()
        ttk.Checkbutton(
            options_frame,
            text="显示技术指标",
            variable=self.show_indicators_var
        ).pack(anchor=tk.W, pady=(5, 0))
        
        # 按钮
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        ttk.Button(button_frame, text="保存", command=self.save_config).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="取消", command=self.window.destroy).pack(side=tk.RIGHT)
    
    def load_current_config(self):
        """加载当前配置"""
        self.decimal_var.set(self.config_manager.get('DISPLAY', 'decimal_places', '2'))
        self.show_charts_var.set(self.config_manager.get_boolean('DISPLAY', 'show_charts', True))
        self.show_indicators_var.set(self.config_manager.get_boolean('DISPLAY', 'show_indicators', True))
    
    def save_config(self):
        """保存配置"""
        try:
            self.config_manager.set('DISPLAY', 'decimal_places', self.decimal_var.get())
            self.config_manager.set('DISPLAY', 'show_charts', str(self.show_charts_var.get()).lower())
            self.config_manager.set('DISPLAY', 'show_indicators', str(self.show_indicators_var.get()).lower())
            
            messagebox.showinfo("成功", "显示设置已保存！")
            self.window.destroy()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存设置失败: {e}")

class HelpWindow:
    """帮助窗口"""
    
    def __init__(self, parent, title, content):
        self.window = tk.Toplevel(parent)
        self.window.title(title)
        self.window.geometry("600x500")
        self.window.transient(parent)
        
        # 创建滚动文本框
        main_frame = ttk.Frame(self.window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        text_widget = tk.Text(main_frame, wrap=tk.WORD, font=("Arial", 10))
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        text_widget.insert(1.0, content)
        text_widget.config(state=tk.DISABLED)
        
        # 关闭按钮
        ttk.Button(self.window, text="关闭", command=self.window.destroy).pack(pady=10)
        
        # 居中显示
        self.center_window()
    
    def center_window(self):
        """居中显示窗口"""
        self.window.update_idletasks()
        x = (self.window.winfo_screenwidth() // 2) - (self.window.winfo_width() // 2)
        y = (self.window.winfo_screenheight() // 2) - (self.window.winfo_height() // 2)
        self.window.geometry(f"+{x}+{y}")

if __name__ == "__main__":
    app = TradingApp()
    app.run()