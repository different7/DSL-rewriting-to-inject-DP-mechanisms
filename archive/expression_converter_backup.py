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
            'fill_null_categorical': self._handle_categorical_fill_null,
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
          # 检查特殊情况
        elif '.fill_null(' in expr_str and self._is_categorical_context(expr_str):
            return 'fill_null_categorical'
        
        return 'unknown'
    
    def _convert_median(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """
        转换median表达式
        
        根据OpenDP文档，median需要candidates参数
        """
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
                .fill_null(fill_value)                .dp.median(candidates))
    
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
        # count通常可以直接用dp.len()替代
        return dp.len()
    
    def _convert_len(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换len表达式"""
        return dp.len()
    
    def _convert_std(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换标准差表达式"""
        # 标准差可能需要特殊处理
        if self.config and self.config.show_warnings:
            warnings.warn("标准差计算可能需要特殊的DP处理，请验证结果")
        
        processed_expr = self._ensure_null_handling(expr)
        # 注意：OpenDP可能不直接支持std，可能需要通过variance计算
        return processed_expr.dp.variance().sqrt()
    
    def _convert_var(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换方差表达式"""
        processed_expr = self._ensure_null_handling(expr)
        return processed_expr.dp.variance()
    
    def _convert_min(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换min表达式"""
        # min/max可能需要特殊的候选值处理
        candidates = context.get('min_candidates')
        if candidates is None:
            raise ValueError("min操作需要candidates参数")
        
        processed_expr = self._ensure_null_handling(expr)
        return processed_expr.dp.min(candidates)
    
    def _convert_max(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换max表达式"""
        candidates = context.get('max_candidates')
        if candidates is None:
            raise ValueError("max操作需要candidates参数")
        
        processed_expr = self._ensure_null_handling(expr)
        return processed_expr.dp.max(candidates)
    
    def _convert_quantile(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """转换分位数表达式"""
        # 分位数需要候选值和分位数参数
        candidates = context.get('quantile_candidates')
        quantile = context.get('quantile', 0.5)  # 默认中位数
        
        if candidates is None:
            raise ValueError("quantile操作需要candidates参数")
        
        processed_expr = self._ensure_null_handling(expr)
        return processed_expr.dp.quantile(quantile, candidates)
    
    def _handle_categorical_fill_null(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """
        处理Categorical数据的fill_null问题
        
        根据OpenDP文档，Categorical数据不能使用fill_null，
        因为会触发data-dependent categorical remapping
        """
        column_name = self._extract_column_name(expr)
        
        suggestion = f"""
        检测到在Categorical列 '{column_name}' 上使用 fill_null。
        根据OpenDP文档，这会触发数据相关的分类重映射警告。
        解决方案：
        1. 转换为Enum: .cast(pl.Enum(['值1', '值2', ...]))
        2. 转换为String: .cast(pl.String)
        """
        
        if self.config and self.config.show_warnings:
            warnings.warn(suggestion)
        
        if self.config and self.config.auto_fix:
            # 自动转换为String (更安全的选择)
            return expr.cast(pl.String).fill_null("Unknown")
        else:
            raise ValueError(suggestion)
    
    def _ensure_null_handling(self, expr: pl.Expr) -> pl.Expr:
        """
        确保表达式正确处理null值
        
        根据OpenDP文档，大多数聚合操作都需要先处理null值
        """
        expr_str = str(expr)
        
        # 检查是否已经处理了null
        if '.fill_null(' in expr_str:
            return expr
        
        # 自动添加fill_null处理
        if self.config and self.config.auto_fix:
            if self.config.show_warnings:
                warnings.warn("自动添加 .fill_null(0) 处理")
            return expr.fill_null(0)
        
        return expr
    
    def _ensure_nan_handling(self, expr: pl.Expr) -> pl.Expr:
        """
        确保Float类型正确处理NaN值
        
        根据OpenDP文档，Float聚合需要同时处理null和NaN
        """
        expr_str = str(expr)
        
        # 如果是Float类型且没有处理NaN
        if self._is_float_context(expr_str) and '.fill_nan(' not in expr_str:
            if self.config and self.config.auto_fix:
                if self.config.show_warnings:
                    warnings.warn("自动添加 .fill_nan(0.0) 处理Float数据")
                return expr.fill_nan(0.0)
        
        return expr
    def _generate_median_candidates(self, context: Dict) -> List:
        """自动生成median候选值"""
        data_type = context.get('column_type', 'unknown')
        bounds = context.get('bounds')
        
        if bounds:
            # 如果有bounds信息，基于bounds生成
            low, high = bounds
            if isinstance(low, float) or isinstance(high, float):
                # 浮点数类型
                step = (high - low) / 20  # 生成约20个候选值
                return [low + i * step for i in range(21)]
            else:
                # 整数类型
                step = max(1, (high - low) // 20)
                return list(range(int(low), int(high) + 1, step))
        
        elif data_type in ['Int64', 'Int32', 'UInt32', 'UInt64']:
            # 整数类型的默认范围
            return list(range(0, 1000, 10))
        
        elif data_type in ['Float64', 'Float32']:
            # 浮点类型的默认范围
            return [float(x) for x in range(0, 100, 1)]
        
        else:
            # 通用默认范围
            return list(range(0, 100, 5))
    
    def _generate_default_bounds(self, context: Dict) -> tuple:
        """自动生成合理的bounds"""
        data_type = context.get('column_type', 'unknown')
        column_name = context.get('column_name', 'unknown')
        
        # 基于数据类型和列名推断合理的bounds
        if 'age' in column_name.lower():
            return (0, 120)  # 年龄通常在0-120范围
        elif 'income' in column_name.lower():
            return (0, 1000000)  # 收入范围
        elif 'score' in column_name.lower():
            return (0.0, 100.0)  # 分数通常0-100
        elif data_type in ['Int64', 'Int32', 'UInt32', 'UInt64']:
            return (0, 1000)  # 整数默认范围
        elif data_type in ['Float64', 'Float32']:
            return (0.0, 1000.0)  # 浮点数默认范围
        else:
            return (0, 100)  # 通用默认范围
    
    def _is_dp_expression(self, expr: pl.Expr) -> bool:
        """检查表达式是否已经是DP版本"""
        expr_str = str(expr)
        return '.dp.' in expr_str or hasattr(expr, '_dp_converted')
    
    def _is_categorical_context(self, expr_str: str) -> bool:
        """检查是否是Categorical上下文"""
        # 简化实现：基于列名或上下文推断
        return 'categorical' in expr_str.lower() or 'category' in expr_str.lower()
    
    def _is_float_context(self, expr_str: str) -> bool:
        """检查是否是Float上下文"""
        return 'float' in expr_str.lower() or 'score' in expr_str.lower()
    
    def _extract_column_name(self, expr: pl.Expr) -> str:
        """从表达式中提取列名"""
        expr_str = str(expr)
        # 简化的列名提取
        match = re.search(r'col\("([^"]+)"\)', expr_str)
        if match:
            return match.group(1)
        return "unknown_column"
    
    def _default_conversion(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """
        默认转换逻辑
        
        对于不需要特殊处理的表达式，进行基础的安全性检查
        """
        # 应用安全性检查
        for check in self.safety_checks:
            expr = check(expr, context)
        
        return expr
    
    def _check_null_handling(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查null值处理"""
        return self._ensure_null_handling(expr)
    
    def _check_nan_handling(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查NaN值处理"""
        return self._ensure_nan_handling(expr)
    
    def _check_categorical_safety(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查Categorical数据安全性"""
        expr_str = str(expr)
        if '.fill_null(' in expr_str and self._is_categorical_context(expr_str):
            return self._handle_categorical_fill_null(expr, context)
        return expr
    
    def _check_bounds_requirement(self, expr: pl.Expr, context: Dict) -> pl.Expr:
        """检查是否需要bounds"""
        # 某些操作可能需要bounds来控制敏感度
        return expr
    
    def _get_expr_key(self, expr: pl.Expr, context: Dict) -> str:
        """生成表达式的缓存键"""
        return f"{str(expr)}_{hash(str(sorted(context.items())))}"
    
    def get_conversion_stats(self) -> Dict:
        """获取转换统计信息"""
        return {
            "cache_size": len(self._conversion_cache),
            "supported_operations": list(self.conversion_rules.keys()),
            "safety_checks_count": len(self.safety_checks)
        }
