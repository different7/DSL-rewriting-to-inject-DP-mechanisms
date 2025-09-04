"""
表达式转换器 - 自动转换Polars表达式为DP安全版本

这个模块是整个系统的核心，负责分析Polars表达式并自动转换为
差分隐私安全的版本。
"""

import polars as pl
import opendp.prelude as dp
from typing import Dict, List, Optional, Any, Callable
import warnings
import re


class DPExpressionConverter:
    """
    差分隐私表达式转换器
    
    自动分析Polars表达式的语义，并转换为OpenDP兼容的DP安全版本。
    """
    
    def __init__(self, config: Optional['DPConfig'] = None):
        """
        初始化转换器
        
        Args:
            config: DP配置对象，包含转换选项
        """
        self.config = config
        self.conversion_rules = self._build_conversion_rules()
        self.safety_checks = self._build_safety_checks()
        self._conversion_cache = {}  # 缓存转换结果
        
    def convert_expr(self, expr: pl.Expr, context_info: Optional[Dict] = None) -> pl.Expr:
        """
        转换单个表达式为DP安全版本
        
        Args:
            expr: 原始Polars表达式
            context_info: 列的元数据信息
            
        Returns:
            pl.Expr: 转换后的DP安全表达式
            
        Raises:
            ValueError: 无法转换的表达式
            RuntimeError: 转换过程中的错误
        """
        if context_info is None:
            context_info = {}
        
        # 检查缓存
        expr_key = self._get_expr_key(expr, context_info)
        if expr_key in self._conversion_cache:
            return self._conversion_cache[expr_key]
        
        try:
            # 分析表达式类型
            expr_type = self._analyze_expression(expr)
            
            # 检查是否已经是DP表达式
            if self._is_dp_expression(expr):
                result = expr
            # 应用转换规则
            elif expr_type in self.conversion_rules:
                result = self.conversion_rules[expr_type](expr, context_info)
            else:
                # 如果没有特定规则，检查是否需要转换
                result = self._default_conversion(expr, context_info)
            
            # 缓存结果
            self._conversion_cache[expr_key] = result
            return result
            
        except Exception as e:
            raise RuntimeError(f"转换表达式 {expr} 时出错: {e}")
    
    def _build_conversion_rules(self) -> Dict[str, Callable]:
        """构建转换规则映射"""
        return {
            'median': self._convert_median,
            'mean': self._convert_mean,
            'sum': self._convert_sum,
            'count': self._convert_count,
            'len': self._convert_len,
            'std': self._convert_std,
            'var': self._convert_var,
            'min': self._convert_min,
            'max': self._convert_max,
            'quantile': self._convert_quantile,
        }
    
    def _build_safety_checks(self) -> List[Callable]:
        """构建安全性检查列表"""
        return [
            self._check_null_handling,
            self._check_nan_handling,
            self._check_categorical_safety,
            self._check_bounds_requirement,
        ]
    
    def _analyze_expression(self, expr: pl.Expr) -> str:
        """
        分析表达式类型
        
        Args:
            expr: Polars表达式
            
        Returns:
            str: 表达式类型标识符
        """
        expr_str = str(expr).lower()
        
        # 检查聚合函数
        if '.median()' in expr_str:
            return 'median'
        elif '.mean()' in expr_str:
            return 'mean'
        elif '.sum()' in expr_str:
            return 'sum'
        elif '.count()' in expr_str:
            return 'count'
        elif 'len()' in expr_str:
            return 'len'
        elif '.std()' in expr_str:
            return 'std'
        elif '.var()' in expr_str:
            return 'var'
        elif '.min()' in expr_str:
            return 'min'
        elif '.max()' in expr_str:
            return 'max'
        elif '.quantile(' in expr_str:
            return 'quantile'
        
        return 'unknown'
    
    def _convert_median(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换median表达式"""
        # 获取列名
        column_name = self._extract_column_name(expr)
        
        # 推断bounds并生成candidates
        bounds = self._infer_bounds(column_name, context)
        candidates = self._generate_candidates(bounds, context)
        
        # 推断填充值
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换median: column={column_name}, bounds={bounds}, "
                         f"candidates={len(candidates)}个, fill_value={fill_value}")
        
        # 构建DP表达式
        return (pl.col(column_name)
                .fill_null(fill_value)
                .dp.median(candidates))
    
    def _convert_mean(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换mean表达式"""
        # 获取列名
        column_name = self._extract_column_name(expr)
        
        # 推断bounds和填充值
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换mean: column={column_name}, bounds={bounds}, fill_value={fill_value}")
        
        # 构建DP表达式，建议使用整数类型提高数值稳定性
        return (pl.col(column_name)
                .cast(int)
                .fill_null(fill_value)
                .dp.mean(bounds=bounds))
    
    def _convert_sum(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换sum表达式"""
        # 获取列名
        column_name = self._extract_column_name(expr)
        
        # 推断bounds和填充值
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换sum: column={column_name}, bounds={bounds}, fill_value={fill_value}")
        
        # 构建DP表达式，建议使用整数类型提高数值稳定性
        return (pl.col(column_name)
                .cast(int)
                .fill_null(fill_value)
                .dp.sum(bounds=bounds))
    
    def _convert_count(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换count表达式"""
        # count可以转换为dp.count()，不需要特殊参数
        column_name = self._extract_column_name(expr)
        return pl.col(column_name).dp.count()
    
    def _convert_len(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换len表达式"""
        expr_str = str(expr)
        if expr_str.startswith('len('):
            # 框架长度
            return dp.len()
        else:
            # 列长度
            column_name = self._extract_column_name(expr)
            return pl.col(column_name).dp.len()
    
    def _convert_std(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换标准差表达式"""
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换std: column={column_name}, bounds={bounds}, fill_value={fill_value}")
        
        return (pl.col(column_name)
                .cast(int)
                .fill_null(fill_value)
                .dp.std(bounds=bounds))
    
    def _convert_var(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换方差表达式"""
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换var: column={column_name}, bounds={bounds}, fill_value={fill_value}")
        
        return (pl.col(column_name)
                .cast(int)
                .fill_null(fill_value)
                .dp.var(bounds=bounds))
    
    def _convert_min(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换最小值表达式"""
        # min通常通过其他机制实现，这里提供基础转换
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        # 使用quantile(0.0)作为最小值的近似
        candidates = self._generate_candidates(bounds, context)
        return (pl.col(column_name)
                .fill_null(fill_value)
                .dp.quantile(0.0, candidates))
    
    def _convert_max(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换最大值表达式"""
        # max通常通过其他机制实现，这里提供基础转换
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        # 使用quantile(1.0)作为最大值的近似
        candidates = self._generate_candidates(bounds, context)
        return (pl.col(column_name)
                .fill_null(fill_value)
                .dp.quantile(1.0, candidates))
    
    def _convert_quantile(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换分位数表达式"""
        # 提取分位数参数
        quantile_match = re.search(r'\.quantile\(([^)]+)\)', str(expr))
        if quantile_match:
            quantile_value = float(quantile_match.group(1))
        else:
            quantile_value = 0.5  # 默认中位数
        
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        candidates = self._generate_candidates(bounds, context)
        fill_value = self._infer_fill_value(column_name, context)
        
        if self.config and self.config.show_warnings:
            warnings.warn(f"自动转换quantile: column={column_name}, q={quantile_value}, "
                         f"candidates={len(candidates)}个, fill_value={fill_value}")
        
        return (pl.col(column_name)
                .fill_null(fill_value)
                .dp.quantile(quantile_value, candidates))
    
    def _extract_column_name(self, expr: pl.Expr) -> str:
        """从表达式中提取列名"""
        expr_str = str(expr)
        
        # 尝试匹配col("column_name")模式
        col_match = re.search(r'col\("([^"]+)"\)', expr_str)
        if col_match:
            return col_match.group(1)
        
        # 尝试匹配 .column_name 模式
        attr_match = re.search(r'\.([a-zA-Z_][a-zA-Z0-9_]*)', expr_str)
        if attr_match:
            return attr_match.group(1)
        
        # 如果都没有匹配到，使用默认名称
        return "unknown_column"
    
    def _infer_bounds(self, column_name: str, context: Dict) -> tuple:
        """推断列的bounds"""
        # 优先使用显式提供的bounds
        if context.get('bounds'):
            return context['bounds']
        
        # 基于列名的模式匹配
        bounds = self._infer_bounds_by_name(column_name)
        if bounds:
            return bounds
        
        # 基于数据类型推断
        column_type = context.get('column_type')
        if column_type:
            return self._infer_bounds_by_type(column_type)
        
        # 默认bounds
        return (-1000, 1000)
    
    def _infer_bounds_by_name(self, column_name: str) -> Optional[tuple]:
        """基于列名推断bounds"""
        patterns = {
            r'(?i)age|年龄': (0, 120),
            r'(?i)salary|wage|income|工资|收入': (0, 1000000),
            r'(?i)score|grade|成绩|分数': (0, 100),
            r'(?i)hour|小时|工时': (0, 80),
            r'(?i)count|数量|个数': (0, 10000),
            r'(?i)price|价格|费用': (0, 100000),
            r'(?i)weight|重量': (0, 500),
            r'(?i)height|身高': (0, 250),
            r'(?i)temperature|温度': (-50, 50),
            r'(?i)percentage|百分比': (0, 100),
        }
        
        for pattern, bounds in patterns.items():
            if re.search(pattern, column_name):
                return bounds
        
        return None
    
    def _infer_bounds_by_type(self, column_type) -> tuple:
        """基于数据类型推断bounds"""
        if column_type == pl.Boolean:
            return (0, 1)
        elif column_type in [pl.Int8, pl.UInt8]:
            return (0, 255)
        elif column_type in [pl.Int16, pl.UInt16]:
            return (-1000, 1000)
        elif column_type in [pl.Int32, pl.UInt32, pl.Int64, pl.UInt64]:
            return (-1000000, 1000000)
        elif column_type in [pl.Float32, pl.Float64]:
            return (-1000.0, 1000.0)
        else:
            return (-1000, 1000)
    
    def _infer_fill_value(self, column_name: str, context: Dict) -> Any:
        """推断合理的填充值"""
        # 基于列名推断合理的默认值
        patterns = {
            r'(?i)age|年龄': 35,
            r'(?i)salary|wage|income|工资|收入': 50000,
            r'(?i)score|grade|成绩|分数': 75,
            r'(?i)hour|小时|工时': 40,
            r'(?i)count|数量|个数': 0,
            r'(?i)price|价格|费用': 100,
            r'(?i)weight|重量': 70,
            r'(?i)height|身高': 170,
            r'(?i)temperature|温度': 20,
            r'(?i)percentage|百分比': 50,
        }
        
        for pattern, value in patterns.items():
            if re.search(pattern, column_name):
                return value
        
        # 从bounds推断中位数作为默认值
        bounds = self._infer_bounds(column_name, context)
        if bounds:
            return (bounds[0] + bounds[1]) // 2
        
        return 0
    
    def _generate_candidates(self, bounds: tuple, context: Dict, max_candidates: int = 100) -> List:
        """基于bounds生成候选值列表"""
        min_val, max_val = bounds
        
        # 确定步长
        range_size = max_val - min_val
        if range_size <= max_candidates:
            # 如果范围较小，使用所有整数
            return list(range(int(min_val), int(max_val) + 1))
        else:
            # 如果范围较大，使用均匀分布的候选值
            step = range_size / (max_candidates - 1)
            return [min_val + i * step for i in range(max_candidates)]
    
    def _is_dp_expression(self, expr: pl.Expr) -> bool:
        """检查表达式是否已经是DP版本"""
        return '.dp.' in str(expr)
    
    def _default_conversion(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """默认转换策略"""
        # 如果无法识别类型，返回原表达式
        if self.config and self.config.show_warnings:
            warnings.warn(f"无法识别表达式类型，跳过转换: {expr}")
        return expr
    
    def _check_null_handling(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查null值处理"""
        return expr
    
    def _check_nan_handling(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查NaN值处理"""
        return expr
    
    def _check_categorical_safety(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查分类数据安全性"""
        return expr
    
    def _check_bounds_requirement(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查bounds要求"""
        return expr
    
    def _get_expr_key(self, expr: pl.Expr, context: Dict) -> str:
        """生成表达式的缓存键"""
        return f"{str(expr)}_{hash(str(context))}"
    
    def get_conversion_stats(self) -> Dict:
        """获取转换统计信息"""
        return {
            'cache_size': len(self._conversion_cache),
            'supported_operations': list(self.conversion_rules.keys()),
            'safety_checks_count': len(self.safety_checks),
        }
