"""
策略引擎
实现各种交易策略和技术分析
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime, timedelta
import math

class TechnicalIndicators:
    """技术指标计算类"""
    
    @staticmethod
    def sma(data: List[float], window: int) -> List[float]:
        """简单移动平均线"""
        if len(data) < window:
            return [np.nan] * len(data)
        
        sma_values = []
        for i in range(len(data)):
            if i < window - 1:
                sma_values.append(np.nan)
            else:
                sma_values.append(sum(data[i-window+1:i+1]) / window)
        
        return sma_values
    
    @staticmethod
    def ema(data: List[float], window: int) -> List[float]:
        """指数移动平均线"""
        if len(data) < window:
            return [np.nan] * len(data)
        
        ema_values = [np.nan] * (window - 1)
        ema_values.append(sum(data[:window]) / window)
        
        multiplier = 2 / (window + 1)
        
        for i in range(window, len(data)):
            ema_value = (data[i] * multiplier) + (ema_values[-1] * (1 - multiplier))
            ema_values.append(ema_value)
        
        return ema_values
    
    @staticmethod
    def rsi(data: List[float], window: int = 14) -> List[float]:
        """相对强弱指数"""
        if len(data) < window + 1:
            return [np.nan] * len(data)
        
        gains = []
        losses = []
        
        for i in range(1, len(data)):
            change = data[i] - data[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0)
            else:
                gains.append(0)
                losses.append(abs(change))
        
        rsi_values = [np.nan] * window
        
        if len(gains) >= window:
            avg_gain = sum(gains[:window]) / window
            avg_loss = sum(losses[:window]) / window
            
            if avg_loss != 0:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
                rsi_values.append(rsi)
                
                for i in range(window, len(gains)):
                    avg_gain = ((avg_gain * (window - 1)) + gains[i]) / window
                    avg_loss = ((avg_loss * (window - 1)) + losses[i]) / window
                    
                    if avg_loss != 0:
                        rs = avg_gain / avg_loss
                        rsi = 100 - (100 / (1 + rs))
                        rsi_values.append(rsi)
                    else:
                        rsi_values.append(100)
            else:
                rsi_values.extend([100] * (len(gains) - window + 1))
        
        return rsi_values
    
    @staticmethod
    def bollinger_bands(data: List[float], window: int = 20, std_dev: float = 2) -> Tuple[List[float], List[float], List[float]]:
        """布林带"""
        if len(data) < window:
            return [np.nan] * len(data), [np.nan] * len(data), [np.nan] * len(data)
        
        sma_values = TechnicalIndicators.sma(data, window)
        upper_band = []
        lower_band = []
        
        for i in range(len(data)):
            if i < window - 1 or math.isnan(sma_values[i]):
                upper_band.append(np.nan)
                lower_band.append(np.nan)
            else:
                subset = data[i-window+1:i+1]
                std = np.std(subset)
                upper_band.append(sma_values[i] + (std_dev * std))
                lower_band.append(sma_values[i] - (std_dev * std))
        
        return upper_band, sma_values, lower_band
    
    @staticmethod
    def macd(data: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[List[float], List[float], List[float]]:
        """MACD指标"""
        ema_fast = TechnicalIndicators.ema(data, fast)
        ema_slow = TechnicalIndicators.ema(data, slow)
        
        macd_line = []
        for i in range(len(data)):
            if math.isnan(ema_fast[i]) or math.isnan(ema_slow[i]):
                macd_line.append(np.nan)
            else:
                macd_line.append(ema_fast[i] - ema_slow[i])
        
        signal_line = TechnicalIndicators.ema(macd_line, signal)
        
        histogram = []
        for i in range(len(macd_line)):
            if math.isnan(macd_line[i]) or math.isnan(signal_line[i]):
                histogram.append(np.nan)
            else:
                histogram.append(macd_line[i] - signal_line[i])
        
        return macd_line, signal_line, histogram

class StrategyEngine:
    """策略引擎主类"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.price_history = []
        self.indicators = TechnicalIndicators()
        
    def add_price_data(self, price: float):
        """添加价格数据"""
        self.price_history.append(price)
        # 保持最近1000个数据点
        if len(self.price_history) > 1000:
            self.price_history.pop(0)
    
    def generate_signals(self, kline_data: List[Dict]) -> Dict:
        """生成交易信号"""
        if len(kline_data) < 50:
            return self._default_signals()
        
        # 提取收盘价
        closes = [k['close'] for k in kline_data]
        highs = [k['high'] for k in kline_data]
        lows = [k['low'] for k in kline_data]
        volumes = [k['volume'] for k in kline_data]
        
        # 计算技术指标
        signals = {}
        
        # RSI信号
        rsi_values = self.indicators.rsi(closes, 14)
        current_rsi = rsi_values[-1] if not math.isnan(rsi_values[-1]) else 50
        
        signals['rsi'] = {
            'value': current_rsi,
            'signal': self._analyze_rsi(current_rsi),
            'description': f'RSI: {current_rsi:.1f}'
        }
        
        # 移动平均线信号
        sma_20 = self.indicators.sma(closes, 20)
        sma_50 = self.indicators.sma(closes, 50)
        
        current_price = closes[-1]
        current_sma_20 = sma_20[-1] if not math.isnan(sma_20[-1]) else current_price
        current_sma_50 = sma_50[-1] if not math.isnan(sma_50[-1]) else current_price
        
        signals['ma'] = {
            'sma_20': current_sma_20,
            'sma_50': current_sma_50,
            'signal': self._analyze_ma(current_price, current_sma_20, current_sma_50),
            'description': f'价格: {current_price:.2f}, SMA20: {current_sma_20:.2f}, SMA50: {current_sma_50:.2f}'
        }
        
        # 布林带信号
        bb_upper, bb_middle, bb_lower = self.indicators.bollinger_bands(closes, 20, 2)
        
        current_bb_upper = bb_upper[-1] if not math.isnan(bb_upper[-1]) else current_price * 1.02
        current_bb_lower = bb_lower[-1] if not math.isnan(bb_lower[-1]) else current_price * 0.98
        current_bb_middle = bb_middle[-1] if not math.isnan(bb_middle[-1]) else current_price
        
        signals['bollinger'] = {
            'upper': current_bb_upper,
            'middle': current_bb_middle,
            'lower': current_bb_lower,
            'signal': self._analyze_bollinger(current_price, current_bb_upper, current_bb_lower),
            'description': f'布林带位置: {((current_price - current_bb_lower) / (current_bb_upper - current_bb_lower) * 100):.1f}%'
        }
        
        # MACD信号
        macd_line, signal_line, histogram = self.indicators.macd(closes)
        
        current_macd = macd_line[-1] if not math.isnan(macd_line[-1]) else 0
        current_signal = signal_line[-1] if not math.isnan(signal_line[-1]) else 0
        current_histogram = histogram[-1] if not math.isnan(histogram[-1]) else 0
        
        signals['macd'] = {
            'macd': current_macd,
            'signal': current_signal,
            'histogram': current_histogram,
            'signal': self._analyze_macd(current_macd, current_signal, histogram[-5:] if len(histogram) >= 5 else [0]),
            'description': f'MACD: {current_macd:.4f}, Signal: {current_signal:.4f}'
        }
        
        # 成交量分析
        avg_volume = sum(volumes[-20:]) / min(20, len(volumes))
        current_volume = volumes[-1]
        
        signals['volume'] = {
            'current': current_volume,
            'average': avg_volume,
            'signal': self._analyze_volume(current_volume, avg_volume),
            'description': f'成交量比: {(current_volume / avg_volume):.1f}x'
        }
        
        # 综合信号
        signals['overall'] = self._calculate_overall_signal(signals)
        
        return signals
    
    def _analyze_rsi(self, rsi: float) -> str:
        """分析RSI信号（合约交易）"""
        if rsi < 25:
            return "强烈做多"
        elif rsi < 35:
            return "做多"
        elif rsi > 75:
            return "强烈做空"
        elif rsi > 65:
            return "做空"
        else:
            return "观望"
    
    def _analyze_ma(self, price: float, sma_20: float, sma_50: float) -> str:
        """分析移动平均线信号（合约交易）"""
        if price > sma_20 > sma_50 and (price - sma_20) / sma_20 > 0.005:
            return "强烈做多"
        elif price > sma_20:
            return "做多"
        elif price < sma_20 < sma_50 and (sma_20 - price) / sma_20 > 0.005:
            return "强烈做空"
        elif price < sma_20:
            return "做空"
        else:
            return "观望"
    
    def _analyze_bollinger(self, price: float, upper: float, lower: float) -> str:
        """分析布林带信号（合约交易）"""
        if upper == lower:  # 避免除零错误
            return "观望"
            
        position = (price - lower) / (upper - lower)
        
        if position < 0.05:
            return "强烈做多"
        elif position < 0.25:
            return "做多"
        elif position > 0.95:
            return "强烈做空"
        elif position > 0.75:
            return "做空"
        else:
            return "观望"
    
    def _analyze_macd(self, macd: float, signal: float, histogram_trend: List[float]) -> str:
        """分析MACD信号（合约交易）"""
        if macd > signal:
            if len(histogram_trend) >= 2 and histogram_trend[-1] > histogram_trend[-2]:
                return "做多"
            else:
                return "观望"
        elif macd < signal:
            if len(histogram_trend) >= 2 and histogram_trend[-1] < histogram_trend[-2]:
                return "做空"
            else:
                return "观望"
        else:
            return "观望"
    
    def _analyze_volume(self, current: float, average: float) -> str:
        """分析成交量信号"""
        ratio = current / average
        
        if ratio > 2.0:
            return "异常放量"
        elif ratio > 1.5:
            return "放量"
        elif ratio < 0.5:
            return "缩量"
        else:
            return "正常"
    
    def _calculate_overall_signal(self, signals: Dict) -> Dict:
        """计算综合信号（合约交易）"""
        long_signals = 0   # 做多信号
        short_signals = 0  # 做空信号
        
        signal_weights = {
            'rsi': 1.0,
            'ma': 1.5,
            'bollinger': 1.0,
            'macd': 1.2,
            'volume': 0.5
        }
        
        for key, weight in signal_weights.items():
            if key in signals:
                signal_text = signals[key]['signal']
                if '强烈做多' in signal_text:
                    long_signals += 2 * weight
                elif '做多' in signal_text:
                    long_signals += 1 * weight
                elif '强烈做空' in signal_text:
                    short_signals += 2 * weight
                elif '做空' in signal_text:
                    short_signals += 1 * weight
        
        total_signals = long_signals + short_signals
        
        if total_signals == 0:
            recommendation = "观望"
            confidence = 0
        elif long_signals > short_signals:
            ratio = long_signals / total_signals
            if ratio > 0.7:
                recommendation = "强烈做多"
                confidence = min(90, ratio * 100)
            else:
                recommendation = "做多"
                confidence = min(70, ratio * 100)
        else:
            ratio = short_signals / total_signals
            if ratio > 0.7:
                recommendation = "强烈做空"
                confidence = min(90, ratio * 100)
            else:
                recommendation = "做空"
                confidence = min(70, ratio * 100)
        
        return {
            'recommendation': recommendation,
            'confidence': confidence,
            'long_score': long_signals,
            'short_score': short_signals,
            'description': f'做多信号强度: {long_signals:.1f}, 做空信号强度: {short_signals:.1f}'
        }
    
    def _default_signals(self) -> Dict:
        """默认信号（数据不足时）"""
        return {
            'rsi': {'value': 50, 'signal': '数据不足', 'description': 'RSI: 数据不足'},
            'ma': {'signal': '数据不足', 'description': '移动平均线: 数据不足'},
            'bollinger': {'signal': '数据不足', 'description': '布林带: 数据不足'},
            'macd': {'signal': '数据不足', 'description': 'MACD: 数据不足'},
            'volume': {'signal': '数据不足', 'description': '成交量: 数据不足'},
            'overall': {'recommendation': '观望', 'confidence': 0, 'description': '数据不足，建议观望'}
        }
    
    def calculate_support_resistance(self, kline_data: List[Dict]) -> Dict:
        """计算支撑和阻力位"""
        if len(kline_data) < 20:
            current_price = kline_data[-1]['close'] if kline_data else 2650.0
            return {
                'support_levels': [current_price * 0.98, current_price * 0.95],
                'resistance_levels': [current_price * 1.02, current_price * 1.05],
                'description': '数据不足，使用基础支撑阻力位'
            }
        
        highs = [k['high'] for k in kline_data[-50:]]  # 最近50个数据点
        lows = [k['low'] for k in kline_data[-50:]]
        current_price = kline_data[-1]['close']
        
        # 找到局部高点和低点
        resistance_levels = []
        support_levels = []
        
        # 斐波那契回撤位
        period_high = max(highs)
        period_low = min(lows)
        price_range = period_high - period_low
        
        fib_levels = [0.236, 0.382, 0.5, 0.618, 0.786]
        
        for level in fib_levels:
            fib_price = period_high - (price_range * level)
            if fib_price > current_price:
                resistance_levels.append(fib_price)
            else:
                support_levels.append(fib_price)
        
        # 心理价位
        for multiplier in [50, 100]:
            lower_level = (current_price // multiplier) * multiplier
            upper_level = lower_level + multiplier
            
            if upper_level > current_price:
                resistance_levels.append(upper_level)
            if lower_level < current_price:
                support_levels.append(lower_level)
        
        # 排序并取最近的几个
        resistance_levels.sort()
        support_levels.sort(reverse=True)
        
        return {
            'support_levels': support_levels[:3],
            'resistance_levels': resistance_levels[:3],
            'period_high': period_high,
            'period_low': period_low,
            'description': f'基于最近50个数据点计算，区间: {period_low:.2f} - {period_high:.2f}'
        }
    
    def analyze_support_resistance_trading(self, kline_data: List[Dict]) -> Dict:
        """
        短线支撑位&阻力位交易策略
        识别重要价位，交易突破
        """
        if len(kline_data) < 20:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析支撑阻力位交易'
            }
        
        recent_data = kline_data[-20:]  # 最近20个K线
        current_price = recent_data[-1]['close']
        highs = [k['high'] for k in recent_data]
        lows = [k['low'] for k in recent_data]
        
        # 识别关键支撑阻力位
        sr_levels = self.calculate_support_resistance(kline_data)
        support_levels = sr_levels['support_levels']
        resistance_levels = sr_levels['resistance_levels']
        
        # 检查价格是否接近关键位置
        near_support = False
        near_resistance = False
        key_level = 0
        
        # 检查是否在支撑位附近（2%以内）
        for support in support_levels:
            distance = abs(current_price - support) / support
            if distance < 0.02:  # 2%以内
                near_support = True
                key_level = support
                break
        
        # 检查是否在阻力位附近（2%以内）
        for resistance in resistance_levels:
            distance = abs(current_price - resistance) / resistance
            if distance < 0.02:  # 2%以内
                near_resistance = True
                key_level = resistance
                break
        
        # 检查是否有突破信号
        if len(recent_data) >= 3:
            last_3_candles = recent_data[-3:]
            
            # 支撑位突破（向下突破做空）
            if near_support:
                # 检查是否有向下突破
                breakthrough_count = 0
                for candle in last_3_candles:
                    if candle['low'] <= key_level:
                        breakthrough_count += 1
                
                if breakthrough_count >= 2 and current_price < key_level:
                    return {
                        'signal': '做空',
                        'confidence': 75,
                        'entry_price': current_price,
                        'stop_loss': key_level * 1.005,  # 止损设在支撑位上方
                        'take_profit': current_price * 0.985,  # 1.5%止盈
                        'key_level': key_level,
                        'description': f'支撑位{key_level:.2f}被突破，建议做空'
                    }
            
            # 阻力位突破（向上突破做多）
            if near_resistance:
                # 检查是否有向上突破
                breakthrough_count = 0
                for candle in last_3_candles:
                    if candle['high'] >= key_level:
                        breakthrough_count += 1
                
                if breakthrough_count >= 2 and current_price > key_level:
                    return {
                        'signal': '做多',
                        'confidence': 75,
                        'entry_price': current_price,
                        'stop_loss': key_level * 0.995,  # 止损设在阻力位下方
                        'take_profit': current_price * 1.015,  # 1.5%止盈
                        'key_level': key_level,
                        'description': f'阻力位{key_level:.2f}被突破，建议做多'
                    }
        
        return {
            'signal': '观望',
            'confidence': 0,
            'description': '暂无明确的支撑阻力位突破信号',
            'support_levels': support_levels,
            'resistance_levels': resistance_levels
        }
    
    def analyze_trend_line_trading(self, kline_data: List[Dict]) -> Dict:
        """
        短线趋势交易策略
        跟随并利用日内趋势
        """
        if len(kline_data) < 10:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析趋势线交易'
            }
        
        recent_data = kline_data[-15:]  # 最近15个K线
        current_price = recent_data[-1]['close']
        
        # 寻找趋势线
        highs = [(i, k['high']) for i, k in enumerate(recent_data)]
        lows = [(i, k['low']) for i, k in enumerate(recent_data)]
        
        # 寻找上升趋势线（连接低点）
        uptrend_touches = self._find_trend_line_touches(lows, 'up')
        
        # 寻找下降趋势线（连接高点）
        downtrend_touches = self._find_trend_line_touches(highs, 'down')
        
        # 检查是否有至少3次触碰趋势线
        if len(uptrend_touches) >= 3:
            # 上升趋势
            trend_line_value = self._calculate_trend_line_value(uptrend_touches, len(recent_data) - 1)
            
            # 检查价格是否在趋势线附近反弹
            distance = abs(current_price - trend_line_value) / trend_line_value
            if distance < 0.01:  # 1%以内
                return {
                    'signal': '做多',
                    'confidence': 70,
                    'entry_price': current_price,
                    'stop_loss': trend_line_value * 0.995,  # 止损设在趋势线下方
                    'take_profit': current_price * 1.02,   # 2%止盈
                    'trend_line': trend_line_value,
                    'trend_type': '上升趋势',
                    'touches': len(uptrend_touches),
                    'description': f'价格在上升趋势线{trend_line_value:.2f}附近反弹，第{len(uptrend_touches)}次触碰'
                }
        
        if len(downtrend_touches) >= 3:
            # 下降趋势
            trend_line_value = self._calculate_trend_line_value(downtrend_touches, len(recent_data) - 1)
            
            # 检查价格是否在趋势线附近反弹
            distance = abs(current_price - trend_line_value) / trend_line_value
            if distance < 0.01:  # 1%以内
                return {
                    'signal': '做空',
                    'confidence': 70,
                    'entry_price': current_price,
                    'stop_loss': trend_line_value * 1.005,  # 止损设在趋势线上方
                    'take_profit': current_price * 0.98,    # 2%止盈
                    'trend_line': trend_line_value,
                    'trend_type': '下降趋势',
                    'touches': len(downtrend_touches),
                    'description': f'价格在下降趋势线{trend_line_value:.2f}附近反弹，第{len(downtrend_touches)}次触碰'
                }
        
        # 检查趋势突破
        if len(uptrend_touches) >= 2:
            trend_line_value = self._calculate_trend_line_value(uptrend_touches, len(recent_data) - 1)
            if current_price < trend_line_value * 0.995:  # 跌破上升趋势线
                return {
                    'signal': '做空',
                    'confidence': 65,
                    'entry_price': current_price,
                    'stop_loss': trend_line_value,
                    'take_profit': current_price * 0.985,
                    'trend_line': trend_line_value,
                    'trend_type': '上升趋势突破',
                    'description': f'跌破上升趋势线{trend_line_value:.2f}，趋势可能反转'
                }
        
        if len(downtrend_touches) >= 2:
            trend_line_value = self._calculate_trend_line_value(downtrend_touches, len(recent_data) - 1)
            if current_price > trend_line_value * 1.005:  # 突破下降趋势线
                return {
                    'signal': '做多',
                    'confidence': 65,
                    'entry_price': current_price,
                    'stop_loss': trend_line_value,
                    'take_profit': current_price * 1.015,
                    'trend_line': trend_line_value,
                    'trend_type': '下降趋势突破',
                    'description': f'突破下降趋势线{trend_line_value:.2f}，趋势可能反转'
                }
        
        return {
            'signal': '观望',
            'confidence': 0,
            'description': '暂无明确的趋势线交易信号'
        }
    
    def analyze_candlestick_patterns(self, kline_data: List[Dict]) -> Dict:
        """
        短线蜡烛图交易策略
        利用蜡烛图形态进行剥头皮交易
        """
        if len(kline_data) < 5:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析蜡烛图形态'
            }
        
        recent_candles = kline_data[-5:]  # 最近5根K线
        current_candle = recent_candles[-1]
        current_price = current_candle['close']
        
        # 检查各种蜡烛图形态
        patterns = []
        
        # 1. 检查倒置锤头（看涨反转）
        hammer_pattern = self._detect_hammer_pattern(recent_candles)
        if hammer_pattern:
            patterns.append(hammer_pattern)
        
        # 2. 检查射击之星（看跌反转）
        shooting_star_pattern = self._detect_shooting_star_pattern(recent_candles)
        if shooting_star_pattern:
            patterns.append(shooting_star_pattern)
        
        # 3. 检查孕育形态（反转信号）
        harami_pattern = self._detect_harami_pattern(recent_candles)
        if harami_pattern:
            patterns.append(harami_pattern)
        
        # 4. 检查吞没形态（强烈反转）
        engulfing_pattern = self._detect_engulfing_pattern(recent_candles)
        if engulfing_pattern:
            patterns.append(engulfing_pattern)
        
        # 5. 检查十字星（犹豫信号）
        doji_pattern = self._detect_doji_pattern(recent_candles)
        if doji_pattern:
            patterns.append(doji_pattern)
        
        # 选择最强的信号
        if patterns:
            best_pattern = max(patterns, key=lambda x: x['confidence'])
            return best_pattern
        
        return {
            'signal': '观望',
            'confidence': 0,
            'description': '暂无明确的蜡烛图形态信号'
        }
    
    def _find_trend_line_touches(self, points: List[Tuple[int, float]], trend_type: str) -> List[Tuple[int, float]]:
        """寻找趋势线触碰点"""
        if len(points) < 2:
            return []
        
        touches = []
        
        if trend_type == 'up':
            # 寻找上升趋势的低点
            for i in range(1, len(points) - 1):
                if points[i][1] <= points[i-1][1] and points[i][1] <= points[i+1][1]:
                    touches.append(points[i])
        else:
            # 寻找下降趋势的高点
            for i in range(1, len(points) - 1):
                if points[i][1] >= points[i-1][1] and points[i][1] >= points[i+1][1]:
                    touches.append(points[i])
        
        return touches
    
    def _calculate_trend_line_value(self, touches: List[Tuple[int, float]], current_index: int) -> float:
        """计算趋势线在当前位置的值"""
        if len(touches) < 2:
            return touches[0][1] if touches else 0
        
        # 使用最后两个触碰点计算斜率
        x1, y1 = touches[-2]
        x2, y2 = touches[-1]
        
        if x2 == x1:
            return y2
        
        slope = (y2 - y1) / (x2 - x1)
        return y2 + slope * (current_index - x2)
    
    def _detect_hammer_pattern(self, candles: List[Dict]) -> Optional[Dict]:
        """检测锤头形态（看涨反转）"""
        if len(candles) < 2:
            return None
        
        current = candles[-1]
        open_price = current['open']
        close_price = current['close']
        high_price = current['high']
        low_price = current['low']
        
        body = abs(close_price - open_price)
        upper_shadow = high_price - max(open_price, close_price)
        lower_shadow = min(open_price, close_price) - low_price
        total_range = high_price - low_price
        
        # 锤头条件：下影线长度至少是实体的2倍，上影线很短
        if (total_range > 0 and 
            lower_shadow >= body * 2 and 
            upper_shadow <= body * 0.1 and
            body > 0):
            
            candle_range = high_price - low_price
            
            return {
                'signal': '做多',
                'confidence': 65,
                'pattern': '锤头形态',
                'entry_price': close_price,
                'stop_loss': low_price * 0.999,
                'take_profit': close_price + candle_range,
                'description': f'检测到锤头形态，看涨反转信号，目标{close_price + candle_range:.2f}'
            }
        
        return None
    
    def _detect_shooting_star_pattern(self, candles: List[Dict]) -> Optional[Dict]:
        """检测射击之星形态（看跌反转）"""
        if len(candles) < 2:
            return None
        
        current = candles[-1]
        open_price = current['open']
        close_price = current['close']
        high_price = current['high']
        low_price = current['low']
        
        body = abs(close_price - open_price)
        upper_shadow = high_price - max(open_price, close_price)
        lower_shadow = min(open_price, close_price) - low_price
        total_range = high_price - low_price
        
        # 射击之星条件：上影线长度至少是实体的2倍，下影线很短
        if (total_range > 0 and 
            upper_shadow >= body * 2 and 
            lower_shadow <= body * 0.1 and
            body > 0):
            
            candle_range = high_price - low_price
            
            return {
                'signal': '做空',
                'confidence': 65,
                'pattern': '射击之星',
                'entry_price': close_price,
                'stop_loss': high_price * 1.001,
                'take_profit': close_price - candle_range,
                'description': f'检测到射击之星形态，看跌反转信号，目标{close_price - candle_range:.2f}'
            }
        
        return None
    
    def _detect_harami_pattern(self, candles: List[Dict]) -> Optional[Dict]:
        """检测孕育形态（反转信号）"""
        if len(candles) < 2:
            return None
        
        prev_candle = candles[-2]
        current_candle = candles[-1]
        
        prev_body = abs(prev_candle['close'] - prev_candle['open'])
        current_body = abs(current_candle['close'] - current_candle['open'])
        
        prev_high = max(prev_candle['open'], prev_candle['close'])
        prev_low = min(prev_candle['open'], prev_candle['close'])
        current_high = max(current_candle['open'], current_candle['close'])
        current_low = min(current_candle['open'], current_candle['close'])
        
        # 孕育形态：当前K线完全包含在前一根K线内
        if (current_high <= prev_high and 
            current_low >= prev_low and 
            current_body < prev_body * 0.7):
            
            # 判断是看涨还是看跌孕育
            if prev_candle['close'] < prev_candle['open']:  # 前一根是阴线
                # 看涨孕育
                return {
                    'signal': '做多',
                    'confidence': 60,
                    'pattern': '看涨孕育形态',
                    'entry_price': current_candle['close'],
                    'stop_loss': prev_low * 0.999,
                    'take_profit': current_candle['close'] + prev_body,
                    'description': f'检测到看涨孕育形态，目标{current_candle["close"] + prev_body:.2f}'
                }
            else:  # 前一根是阳线
                # 看跌孕育
                return {
                    'signal': '做空',
                    'confidence': 60,
                    'pattern': '看跌孕育形态',
                    'entry_price': current_candle['close'],
                    'stop_loss': prev_high * 1.001,
                    'take_profit': current_candle['close'] - prev_body,
                    'description': f'检测到看跌孕育形态，目标{current_candle["close"] - prev_body:.2f}'
                }
        
        return None
    
    def _detect_engulfing_pattern(self, candles: List[Dict]) -> Optional[Dict]:
        """检测吞没形态（强烈反转）"""
        if len(candles) < 2:
            return None
        
        prev_candle = candles[-2]
        current_candle = candles[-1]
        
        prev_body = abs(prev_candle['close'] - prev_candle['open'])
        current_body = abs(current_candle['close'] - current_candle['open'])
        
        # 看涨吞没：前阴后阳，当前实体完全吞没前一个实体
        if (prev_candle['close'] < prev_candle['open'] and  # 前一根是阴线
            current_candle['close'] > current_candle['open'] and  # 当前是阳线
            current_candle['open'] < prev_candle['close'] and  # 当前开盘价低于前一收盘价
            current_candle['close'] > prev_candle['open'] and  # 当前收盘价高于前一开盘价
            current_body > prev_body * 1.1):  # 当前实体更大
            
            return {
                'signal': '做多',
                'confidence': 75,
                'pattern': '看涨吞没',
                'entry_price': current_candle['close'],
                'stop_loss': current_candle['open'] * 0.998,
                'take_profit': current_candle['close'] + current_body,
                'description': f'检测到看涨吞没形态，强烈反转信号，目标{current_candle["close"] + current_body:.2f}'
            }
        
        # 看跌吞没：前阳后阴，当前实体完全吞没前一个实体
        if (prev_candle['close'] > prev_candle['open'] and  # 前一根是阳线
            current_candle['close'] < current_candle['open'] and  # 当前是阴线
            current_candle['open'] > prev_candle['close'] and  # 当前开盘价高于前一收盘价
            current_candle['close'] < prev_candle['open'] and  # 当前收盘价低于前一开盘价
            current_body > prev_body * 1.1):  # 当前实体更大
            
            return {
                'signal': '做空',
                'confidence': 75,
                'pattern': '看跌吞没',
                'entry_price': current_candle['close'],
                'stop_loss': current_candle['open'] * 1.002,
                'take_profit': current_candle['close'] - current_body,
                'description': f'检测到看跌吞没形态，强烈反转信号，目标{current_candle["close"] - current_body:.2f}'
            }
        
        return None
    
    def _detect_doji_pattern(self, candles: List[Dict]) -> Optional[Dict]:
        """检测十字星形态（犹豫信号）"""
        if len(candles) < 1:
            return None
        
        current = candles[-1]
        open_price = current['open']
        close_price = current['close']
        high_price = current['high']
        low_price = current['low']
        
        body = abs(close_price - open_price)
        total_range = high_price - low_price
        
        # 十字星条件：实体很小（开盘价和收盘价几乎相等）
        if total_range > 0 and body <= total_range * 0.1:
            return {
                'signal': '观望',
                'confidence': 40,
                'pattern': '十字星',
                'entry_price': close_price,
                'stop_loss': None,
                'take_profit': None,
                'description': f'检测到十字星形态，市场犹豫不决，建议观望等待突破'
            }
        
        return None
    
    def get_short_term_strategy_analysis(self, kline_data: List[Dict]) -> Dict:
        """
        综合短线策略分析
        整合三种短线交易策略的结果
        """
        if len(kline_data) < 5:
            return {
                'overall_signal': '数据不足',
                'confidence': 0,
                'strategies': {},
                'description': '数据不足，无法进行短线策略分析'
            }
        
        # 分析三种策略
        sr_analysis = self.analyze_support_resistance_trading(kline_data)
        trend_analysis = self.analyze_trend_line_trading(kline_data)
        candle_analysis = self.analyze_candlestick_patterns(kline_data)
        
        strategies = {
            'support_resistance': sr_analysis,
            'trend_line': trend_analysis,
            'candlestick': candle_analysis
        }
        
        # 综合信号分析
        signals = []
        confidences = []
        
        for strategy, result in strategies.items():
            if result.get('signal') not in ['观望', '数据不足']:
                signals.append(result['signal'])
                confidences.append(result.get('confidence', 0))
        
        if not signals:
            overall_signal = '观望'
            overall_confidence = 0
        else:
            # 如果多个策略信号一致，增加置信度
            long_signals = signals.count('做多')
            short_signals = signals.count('做空')
            
            if long_signals > short_signals:
                overall_signal = '做多'
                overall_confidence = min(85, sum(confidences) / len(confidences) + (long_signals - 1) * 10)
            elif short_signals > long_signals:
                overall_signal = '做空'
                overall_confidence = min(85, sum(confidences) / len(confidences) + (short_signals - 1) * 10)
            else:
                overall_signal = '观望'
                overall_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # 生成综合描述
        active_strategies = [k for k, v in strategies.items() if v.get('signal') not in ['观望', '数据不足']]
        
        if active_strategies:
            description = f"活跃策略: {', '.join(active_strategies)}。"
            if len(set(signals)) == 1:  # 所有信号一致
                description += f"所有策略都指向{signals[0]}，信号较强。"
            else:
                description += "策略信号存在分歧，建议谨慎操作。"
        else:
            description = "暂无明确的短线交易机会，建议继续观察。"
        
        return {
            'overall_signal': overall_signal,
            'confidence': round(overall_confidence, 1),
            'strategies': strategies,
            'active_strategies': active_strategies,
            'description': description,
            'signal_count': {
                'long': long_signals if signals else 0,
                'short': short_signals if signals else 0,
                'total': len(signals)
            }
        }
    
    def analyze_volume_price_trend(self, kline_data: List[Dict]) -> Dict:
        """
        成交量价格趋势分析策略 (VPT)
        基于成交量和价格变化的关系进行分析
        """
        if len(kline_data) < 10:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析成交量价格趋势'
            }
        
        recent_data = kline_data[-10:]
        closes = [k['close'] for k in recent_data]
        volumes = [k['volume'] for k in recent_data]
        
        # 计算成交量加权价格变化
        vpt_values = []
        vpt = 0
        
        for i in range(1, len(recent_data)):
            price_change = (closes[i] - closes[i-1]) / closes[i-1]
            vpt += volumes[i] * price_change
            vpt_values.append(vpt)
        
        if len(vpt_values) < 3:
            return {'signal': '观望', 'confidence': 0, 'description': 'VPT数据不足'}
        
        # 分析VPT趋势
        recent_vpt = vpt_values[-3:]
        vpt_trend = 'up' if recent_vpt[-1] > recent_vpt[0] else 'down'
        
        # 结合价格趋势
        price_trend = 'up' if closes[-1] > closes[-3] else 'down'
        
        # 成交量分析
        avg_volume = sum(volumes[-5:]) / 5
        current_volume = volumes[-1]
        volume_ratio = current_volume / avg_volume
        
        confidence = 0
        signal = '观望'
        description = ''
        
        if vpt_trend == 'up' and price_trend == 'up' and volume_ratio > 1.2:
            signal = '做多'
            confidence = min(75, 50 + volume_ratio * 15)
            description = f'VPT上升，价格上涨，成交量放大{volume_ratio:.1f}倍，多头趋势强劲'
        elif vpt_trend == 'down' and price_trend == 'down' and volume_ratio > 1.2:
            signal = '做空' 
            confidence = min(75, 50 + volume_ratio * 15)
            description = f'VPT下降，价格下跌，成交量放大{volume_ratio:.1f}倍，空头趋势强劲'
        elif vpt_trend != price_trend:
            signal = '观望'
            confidence = 30
            description = f'VPT与价格趋势背离，可能出现反转，建议观望'
        else:
            description = f'VPT趋势：{vpt_trend}，价格趋势：{price_trend}，成交量比：{volume_ratio:.1f}x'
        
        return {
            'signal': signal,
            'confidence': confidence,
            'vpt_trend': vpt_trend,
            'price_trend': price_trend,
            'volume_ratio': volume_ratio,
            'entry_price': closes[-1],
            'stop_loss': closes[-1] * (0.995 if signal == '做多' else 1.005),
            'take_profit': closes[-1] * (1.015 if signal == '做多' else 0.985),
            'description': description
        }
    
    def analyze_order_flow_imbalance(self, kline_data: List[Dict]) -> Dict:
        """
        订单流失衡分析策略
        基于买卖力量对比分析短线机会
        """
        if len(kline_data) < 5:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析订单流失衡'
            }
        
        recent_data = kline_data[-5:]
        
        buying_pressure = 0
        selling_pressure = 0
        
        for candle in recent_data:
            open_price = candle['open']
            close_price = candle['close']
            high_price = candle['high']
            low_price = candle['low']
            volume = candle['volume']
            
            # 计算买卖压力
            if close_price > open_price:  # 阳线
                body_ratio = (close_price - open_price) / (high_price - low_price) if high_price != low_price else 0.5
                upper_shadow_ratio = (high_price - close_price) / (high_price - low_price) if high_price != low_price else 0
                
                buying_pressure += volume * body_ratio
                selling_pressure += volume * upper_shadow_ratio
            else:  # 阴线
                body_ratio = (open_price - close_price) / (high_price - low_price) if high_price != low_price else 0.5
                lower_shadow_ratio = (close_price - low_price) / (high_price - low_price) if high_price != low_price else 0
                
                selling_pressure += volume * body_ratio
                buying_pressure += volume * lower_shadow_ratio
        
        total_pressure = buying_pressure + selling_pressure
        if total_pressure == 0:
            return {'signal': '观望', 'confidence': 0, 'description': '订单流数据异常'}
        
        buying_ratio = buying_pressure / total_pressure
        selling_ratio = selling_pressure / total_pressure
        
        imbalance_ratio = abs(buying_ratio - selling_ratio)
        dominant_side = '买方' if buying_ratio > selling_ratio else '卖方'
        
        current_price = recent_data[-1]['close']
        
        if buying_ratio > 0.65 and imbalance_ratio > 0.3:
            signal = '做多'
            confidence = min(80, 40 + imbalance_ratio * 100)
            description = f'买方优势明显({buying_ratio:.1%})，订单流失衡{imbalance_ratio:.1%}，建议做多'
        elif selling_ratio > 0.65 and imbalance_ratio > 0.3:
            signal = '做空'
            confidence = min(80, 40 + imbalance_ratio * 100)
            description = f'卖方优势明显({selling_ratio:.1%})，订单流失衡{imbalance_ratio:.1%}，建议做空'
        else:
            signal = '观望'
            confidence = 20
            description = f'买卖力量相对平衡，买方{buying_ratio:.1%}，卖方{selling_ratio:.1%}'
        
        return {
            'signal': signal,
            'confidence': confidence,
            'buying_ratio': buying_ratio,
            'selling_ratio': selling_ratio,
            'imbalance_ratio': imbalance_ratio,
            'dominant_side': dominant_side,
            'entry_price': current_price,
            'stop_loss': current_price * (0.997 if signal == '做多' else 1.003),
            'take_profit': current_price * (1.01 if signal == '做多' else 0.99),
            'description': description
        }
    
    def analyze_market_microstructure(self, kline_data: List[Dict]) -> Dict:
        """
        市场微观结构分析策略
        分析价格行为的微观特征
        """
        if len(kline_data) < 20:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法进行微观结构分析'
            }
        
        recent_data = kline_data[-20:]
        
        # 分析价格跳空
        gaps = []
        for i in range(1, len(recent_data)):
            prev_close = recent_data[i-1]['close']
            current_open = recent_data[i]['open']
            gap = (current_open - prev_close) / prev_close
            gaps.append(gap)
        
        # 分析K线实体大小分布
        body_sizes = []
        for candle in recent_data:
            body_size = abs(candle['close'] - candle['open']) / candle['open']
            body_sizes.append(body_size)
        
        avg_body_size = sum(body_sizes) / len(body_sizes)
        current_body_size = body_sizes[-1]
        
        # 分析上下影线比例
        shadow_ratios = []
        for candle in recent_data:
            range_size = candle['high'] - candle['low']
            if range_size > 0:
                upper_shadow = candle['high'] - max(candle['open'], candle['close'])
                lower_shadow = min(candle['open'], candle['close']) - candle['low']
                shadow_ratio = (upper_shadow + lower_shadow) / range_size
                shadow_ratios.append(shadow_ratio)
        
        avg_shadow_ratio = sum(shadow_ratios) / len(shadow_ratios) if shadow_ratios else 0.5
        current_shadow_ratio = shadow_ratios[-1] if shadow_ratios else 0.5
        
        # 综合分析
        current_price = recent_data[-1]['close']
        signal = '观望'
        confidence = 0
        description = ''
        
        # 突破信号检测
        if current_body_size > avg_body_size * 2 and current_shadow_ratio < 0.3:
            if recent_data[-1]['close'] > recent_data[-1]['open']:
                signal = '做多'
                confidence = 70
                description = f'大阳线突破，实体是平均的{current_body_size/avg_body_size:.1f}倍，影线短，突破力度强'
            else:
                signal = '做空'
                confidence = 70
                description = f'大阴线突破，实体是平均的{current_body_size/avg_body_size:.1f}倍，影线短，下跌力度强'
        
        # 反转信号检测
        elif current_shadow_ratio > 0.7 and current_body_size < avg_body_size * 0.5:
            signal = '观望'
            confidence = 50
            description = f'长影线小实体，市场犹豫，等待方向明确'
        
        # 缺口分析
        recent_gaps = gaps[-3:] if len(gaps) >= 3 else gaps
        if recent_gaps:
            avg_gap = sum(recent_gaps) / len(recent_gaps)
            if abs(avg_gap) > 0.005:  # 0.5%以上的平均缺口
                gap_direction = '向上' if avg_gap > 0 else '向下'
                description += f'，连续{gap_direction}跳空{abs(avg_gap):.2%}'
        
        return {
            'signal': signal,
            'confidence': confidence,
            'body_size_ratio': current_body_size / avg_body_size,
            'shadow_ratio': current_shadow_ratio,
            'avg_gap': sum(recent_gaps) / len(recent_gaps) if recent_gaps else 0,
            'entry_price': current_price,
            'stop_loss': current_price * (0.995 if signal == '做多' else 1.005),
            'take_profit': current_price * (1.02 if signal == '做多' else 0.98),
            'description': description
        }
    
    def analyze_liquidity_hunting(self, kline_data: List[Dict]) -> Dict:
        """
        流动性猎取策略
        识别主力扫单和流动性陷阱
        """
        if len(kline_data) < 15:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法分析流动性猎取'
            }
        
        recent_data = kline_data[-15:]
        current_candle = recent_data[-1]
        
        # 寻找近期高低点
        highs = [k['high'] for k in recent_data[:-1]]
        lows = [k['low'] for k in recent_data[:-1]]
        
        recent_high = max(highs[-10:])
        recent_low = min(lows[-10:])
        current_price = current_candle['close']
        
        # 检测流动性扫单
        liquidation_signal = None
        confidence = 0
        
        # 上扫流动性（fake breakout向上然后反转）
        if (current_candle['high'] > recent_high and 
            current_candle['close'] < recent_high * 0.998 and
            current_candle['high'] - current_candle['close'] > (current_candle['high'] - current_candle['low']) * 0.6):
            
            liquidation_signal = '做空'
            confidence = 75
            description = f'检测到上方流动性扫单，价格突破{recent_high:.2f}后快速回落，主力可能完成出货'
        
        # 下扫流动性（fake breakdown向下然后反转）
        elif (current_candle['low'] < recent_low and 
              current_candle['close'] > recent_low * 1.002 and
              current_candle['close'] - current_candle['low'] > (current_candle['high'] - current_candle['low']) * 0.6):
            
            liquidation_signal = '做多'
            confidence = 75
            description = f'检测到下方流动性扫单，价格跌破{recent_low:.2f}后快速反弹，主力可能完成吸筹'
        
        # 成交量确认
        volumes = [k['volume'] for k in recent_data]
        avg_volume = sum(volumes[:-1]) / (len(volumes) - 1)
        current_volume = current_candle['volume']
        
        if liquidation_signal and current_volume > avg_volume * 1.5:
            confidence += 10
            description += f'，成交量放大{current_volume/avg_volume:.1f}倍确认'
        
        if not liquidation_signal:
            # 检测常规流动性区域
            if current_price > recent_high * 0.995:
                liquidation_signal = '观望'
                confidence = 30
                description = f'价格接近近期高点{recent_high:.2f}，注意上方流动性扫单风险'
            elif current_price < recent_low * 1.005:
                liquidation_signal = '观望'
                confidence = 30
                description = f'价格接近近期低点{recent_low:.2f}，注意下方流动性扫单机会'
            else:
                liquidation_signal = '观望'
                confidence = 10
                description = f'价格在区间内运行，高点{recent_high:.2f}，低点{recent_low:.2f}'
        
        return {
            'signal': liquidation_signal or '观望',
            'confidence': confidence,
            'recent_high': recent_high,
            'recent_low': recent_low,
            'volume_ratio': current_volume / avg_volume if avg_volume > 0 else 1,
            'entry_price': current_price,
            'stop_loss': recent_high * 1.002 if liquidation_signal == '做空' else recent_low * 0.998,
            'take_profit': current_price * 0.985 if liquidation_signal == '做空' else current_price * 1.015,
            'description': description
        }
    
    def analyze_smart_money_concepts(self, kline_data: List[Dict]) -> Dict:
        """
        聪明钱概念分析策略 (SMC)
        基于机构交易行为分析
        """
        if len(kline_data) < 30:
            return {
                'signal': '数据不足',
                'confidence': 0,
                'description': '数据不足，无法进行聪明钱分析'
            }
        
        recent_data = kline_data[-30:]
        
        # 1. 结构突破分析 (Break of Structure - BOS)
        def find_swing_points(data, window=5):
            highs = []
            lows = []
            
            for i in range(window, len(data) - window):
                # 寻找摆动高点
                is_high = all(data[i]['high'] >= data[j]['high'] for j in range(i-window, i+window+1) if j != i)
                if is_high:
                    highs.append((i, data[i]['high']))
                
                # 寻找摆动低点
                is_low = all(data[i]['low'] <= data[j]['low'] for j in range(i-window, i+window+1) if j != i)
                if is_low:
                    lows.append((i, data[i]['low']))
            
            return highs, lows
        
        swing_highs, swing_lows = find_swing_points(recent_data)
        current_price = recent_data[-1]['close']
        
        # 2. 订单块分析 (Order Block - OB)
        order_blocks = []
        for i in range(len(recent_data) - 3):
            candle1 = recent_data[i]
            candle2 = recent_data[i + 1]
            candle3 = recent_data[i + 2]
            
            # 看涨订单块：强烈下跌后的第一根阳线
            if (candle1['close'] < candle1['open'] and  # 第一根阴线
                candle2['close'] < candle2['open'] and  # 第二根阴线  
                candle3['close'] > candle3['open'] and  # 第三根阳线
                candle3['close'] > candle2['high']):    # 突破前高
                
                order_blocks.append({
                    'type': 'bullish',
                    'index': i + 2,
                    'high': candle3['high'],
                    'low': candle3['low'],
                    'price': (candle3['high'] + candle3['low']) / 2
                })
            
            # 看跌订单块：强烈上涨后的第一根阴线
            elif (candle1['close'] > candle1['open'] and  # 第一根阳线
                  candle2['close'] > candle2['open'] and  # 第二根阳线
                  candle3['close'] < candle3['open'] and  # 第三根阴线
                  candle3['close'] < candle2['low']):     # 跌破前低
                
                order_blocks.append({
                    'type': 'bearish',
                    'index': i + 2,
                    'high': candle3['high'],
                    'low': candle3['low'],
                    'price': (candle3['high'] + candle3['low']) / 2
                })
        
        # 3. 公平价值缺口分析 (Fair Value Gap - FVG)
        fvgs = []
        for i in range(1, len(recent_data) - 1):
            candle1 = recent_data[i - 1]
            candle2 = recent_data[i]
            candle3 = recent_data[i + 1]
            
            # 看涨FVG
            if (candle1['high'] < candle3['low'] and
                candle2['close'] > candle2['open']):  # 中间是阳线
                fvgs.append({
                    'type': 'bullish',
                    'top': candle3['low'],
                    'bottom': candle1['high'],
                    'index': i
                })
            
            # 看跌FVG
            elif (candle1['low'] > candle3['high'] and
                  candle2['close'] < candle2['open']):  # 中间是阴线
                fvgs.append({
                    'type': 'bearish',
                    'top': candle1['low'],
                    'bottom': candle3['high'],
                    'index': i
                })
        
        # 综合分析
        signal = '观望'
        confidence = 0
        description = ''
        
        # 检查是否在订单块附近
        for ob in order_blocks[-3:]:  # 最近3个订单块
            if ob['low'] <= current_price <= ob['high']:
                if ob['type'] == 'bullish':
                    signal = '做多'
                    confidence = 65
                    description = f'价格在看涨订单块{ob["price"]:.2f}附近，机构可能支撑'
                elif ob['type'] == 'bearish':
                    signal = '做空'
                    confidence = 65
                    description = f'价格在看跌订单块{ob["price"]:.2f}附近，机构可能施压'
                break
        
        # 检查FVG回补
        for fvg in fvgs[-2:]:  # 最近2个FVG
            if fvg['bottom'] <= current_price <= fvg['top']:
                if fvg['type'] == 'bullish' and signal != '做空':
                    signal = '做多'
                    confidence = max(confidence, 60)
                    description += f'，价格在看涨FVG区域{fvg["bottom"]:.2f}-{fvg["top"]:.2f}'
                elif fvg['type'] == 'bearish' and signal != '做多':
                    signal = '做空'
                    confidence = max(confidence, 60)
                    description += f'，价格在看跌FVG区域{fvg["bottom"]:.2f}-{fvg["top"]:.2f}'
        
        # 结构突破确认
        if swing_highs and current_price > swing_highs[-1][1] * 1.002:
            if signal == '观望':
                signal = '做多'
                confidence = 55
            description += f'，突破结构高点{swing_highs[-1][1]:.2f}'
        elif swing_lows and current_price < swing_lows[-1][1] * 0.998:
            if signal == '观望':
                signal = '做空'
                confidence = 55
            description += f'，跌破结构低点{swing_lows[-1][1]:.2f}'
        
        if not description:
            description = 'SMC分析：等待结构突破或订单块反应'
        
        return {
            'signal': signal,
            'confidence': confidence,
            'order_blocks_count': len(order_blocks),
            'fvg_count': len(fvgs),
            'swing_high': swing_highs[-1][1] if swing_highs else 0,
            'swing_low': swing_lows[-1][1] if swing_lows else 0,
            'entry_price': current_price,
            'stop_loss': current_price * (0.992 if signal == '做多' else 1.008),
            'take_profit': current_price * (1.025 if signal == '做多' else 0.975),
            'description': description.strip('，')
        }
    
    def get_advanced_strategy_analysis(self, kline_data: List[Dict]) -> Dict:
        """
        综合先进策略分析
        整合所有先进合约交易策略
        """
        if len(kline_data) < 30:
            return {
                'overall_signal': '数据不足',
                'confidence': 0,
                'strategies': {},
                'description': '数据不足，无法进行先进策略分析'
            }
        
        # 分析所有先进策略
        vpt_analysis = self.analyze_volume_price_trend(kline_data)
        flow_analysis = self.analyze_order_flow_imbalance(kline_data)
        micro_analysis = self.analyze_market_microstructure(kline_data)
        liquidity_analysis = self.analyze_liquidity_hunting(kline_data)
        smc_analysis = self.analyze_smart_money_concepts(kline_data)
        
        strategies = {
            'volume_price_trend': vpt_analysis,
            'order_flow_imbalance': flow_analysis,
            'market_microstructure': micro_analysis,
            'liquidity_hunting': liquidity_analysis,
            'smart_money_concepts': smc_analysis
        }
        
        # 综合信号分析
        signals = []
        confidences = []
        weights = {
            'volume_price_trend': 1.0,
            'order_flow_imbalance': 1.2,
            'market_microstructure': 0.8,
            'liquidity_hunting': 1.5,
            'smart_money_concepts': 1.3
        }
        
        for strategy, result in strategies.items():
            if result.get('signal') not in ['观望', '数据不足']:
                signals.append(result['signal'])
                weighted_conf = result.get('confidence', 0) * weights.get(strategy, 1.0)
                confidences.append(weighted_conf)
        
        if not signals:
            overall_signal = '观望'
            overall_confidence = 0
        else:
            # 计算加权信号
            long_signals = signals.count('做多')
            short_signals = signals.count('做空')
            
            if long_signals > short_signals:
                overall_signal = '做多'
                base_confidence = sum(confidences) / len(confidences) if confidences else 0
                consensus_bonus = (long_signals - short_signals) * 5
                overall_confidence = min(90, base_confidence + consensus_bonus)
            elif short_signals > long_signals:
                overall_signal = '做空'
                base_confidence = sum(confidences) / len(confidences) if confidences else 0
                consensus_bonus = (short_signals - long_signals) * 5
                overall_confidence = min(90, base_confidence + consensus_bonus)
            else:
                overall_signal = '观望'
                overall_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        # 生成综合描述
        active_strategies = [k for k, v in strategies.items() if v.get('signal') not in ['观望', '数据不足']]
        
        if active_strategies:
            strategy_names = {
                'volume_price_trend': 'VPT',
                'order_flow_imbalance': '订单流',
                'market_microstructure': '微观结构',
                'liquidity_hunting': '流动性猎取',
                'smart_money_concepts': '聪明钱'
            }
            
            active_names = [strategy_names.get(s, s) for s in active_strategies]
            description = f"活跃策略: {', '.join(active_names)}。"
            
            if len(set(signals)) == 1:
                description += f"所有策略一致指向{signals[0]}，高概率机会。"
            elif abs(long_signals - short_signals) <= 1:
                description += "策略信号分歧，建议等待更明确信号。"
            else:
                dominant = '做多' if long_signals > short_signals else '做空'
                description += f"策略倾向{dominant}，但存在分歧。"
        else:
            description = "暂无明确的先进策略信号，建议继续观察市场动态。"
        
        return {
            'overall_signal': overall_signal,
            'confidence': round(overall_confidence, 1),
            'strategies': strategies,
            'active_strategies': active_strategies,
            'description': description,
            'signal_count': {
                'long': long_signals if signals else 0,
                'short': short_signals if signals else 0,
                'total': len(signals)
            },
            'strategy_weights': weights
        }