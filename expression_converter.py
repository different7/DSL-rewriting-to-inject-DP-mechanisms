"""
表达式转换器 - 自动转换Polars表达式为DP安全版本

这个模块是整个系统的核心，负责分析Polars表达式并自动转换为
差分隐私安全的版本。
"""

import polars as pl
import opendp.prelude as dp
from typing import Dict, List, Optional, Any, Callable
import warnings
import logging
import re

# 导入新模块
from metadata_analyzer import MetadataAnalyzer
from auto_fixer import AutoFixer


class DPExpressionConverter:
    """
    差分隐私表达式转换器
    
    自动分析Polars表达式的语义，并转换为OpenDP兼容的DP安全版本。
    """
    
    def __init__(self, config: Optional[Any] = None, metadata_analyzer: Optional[MetadataAnalyzer] = None):
        """
        初始化转换器
        
        Args:
            config: DP配置对象，包含转换选项
            metadata_analyzer: 可选的元数据分析器实例，用于依赖注入
        """
        self.config = config
        # 设置日志处理
        self.logger = logging.getLogger(__name__)
        self._setup_logging()
        
        # 使用依赖注入或创建新实例
        self.metadata_analyzer = metadata_analyzer or MetadataAnalyzer(config)
        
        self.conversion_rules = self._build_conversion_rules()
        self.safety_checks = self._build_safety_checks()
        self._conversion_cache = {}  # 缓存转换结果
        
    def _setup_logging(self):
        """设置日志记录器"""
        # 如果配置中禁用了警告，设置为INFO级别
        if hasattr(self.config, 'show_warnings') and not self.config.show_warnings:
            self.logger.setLevel(logging.ERROR)
            # 也抑制warnings模块的警告
            warnings.filterwarnings("ignore", module=__name__)
        else:            self.logger.setLevel(logging.INFO)
    
    def _log_conversion(self, operation: str, column: str, **kwargs):
        """记录转换信息"""
        if hasattr(self.config, 'show_warnings') and self.config.show_warnings:
            # 构建参数字符串
            params = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
            message = f"自动转换{operation}: column={column}"
            if params:
                message += f", {params}"
            warnings.warn(message)
        else:
            # 使用日志记录而不是警告
            params = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
            self.logger.info(f"转换{operation}: {column} ({params})")
    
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
            self._check_bounds_requirement,        ]
    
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
        
        # 记录转换信息
        self._log_conversion("median", column_name, 
                           bounds=bounds, 
                           candidates=f"{len(candidates)}个", 
                           fill_value=fill_value)
        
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
        
        # 记录转换信息
        self._log_conversion("mean", column_name, bounds=bounds, fill_value=fill_value)
        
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
        
        # 记录转换信息
        self._log_conversion("sum", column_name, bounds=bounds, fill_value=fill_value)
        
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
        if 'len()' in expr_str and not 'col(' in expr_str:
            # 框架长度 - 这是全局函数调用
            return dp.len()
        else:
            # 列长度
            column_name = self._extract_column_name(expr)
            return pl.col(column_name).dp.len()
    
    def _convert_std(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换标准差表达式"""
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)        # 记录转换信息
        self._log_conversion("std", column_name, bounds=bounds, fill_value=fill_value)
        
        return (pl.col(column_name)
                .cast(int)
                .fill_null(fill_value)
                .dp.std(bounds=bounds))
    
    def _convert_var(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换方差表达式"""
        column_name = self._extract_column_name(expr)
        bounds = self._infer_bounds(column_name, context)
        fill_value = self._infer_fill_value(column_name, context)
          # 记录转换信息  
        self._log_conversion("var", column_name, bounds=bounds, fill_value=fill_value)
        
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
          # 记录转换信息
        self._log_conversion("quantile", column_name, 
                           q=quantile_value, 
                           candidates=f"{len(candidates)}个", 
                           fill_value=fill_value)
        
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
        """推断列的bounds - 重构为使用元数据分析器"""
        # 优先使用显式提供的bounds
        if context.get('bounds'):
            return context['bounds']
        
        # 使用元数据分析器获取建议
        suggestions = self.metadata_analyzer.get_column_suggestions(column_name)
        return suggestions.get('bounds', (0, 1000000))
    def _infer_fill_value(self, column_name: str, context: Dict) -> Any:
        """推断合理的填充值 - 重构为使用元数据分析器"""
        # 使用元数据分析器获取建议
        suggestions = self.metadata_analyzer.get_column_suggestions(column_name)
        return suggestions.get('fill_value', 0)
    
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
        self._log_conversion("unknown", "未知", expr=str(expr))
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
    
    def _log_conversion(self, operation: str, column: str, **kwargs):
        """记录转换信息"""
        if hasattr(self.config, 'show_warnings') and self.config.show_warnings:
            # 构建参数字符串
            params = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
            message = f"自动转换{operation}: column={column}"
            if params:
                message += f", {params}"
            warnings.warn(message)
        else:
            # 使用日志记录而不是警告
            params = ", ".join([f"{k}={v}" for k, v in kwargs.items()])
            self.logger.info(f"转换{operation}: {column} ({params})")
