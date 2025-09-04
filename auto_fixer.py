"""
自动修复器 - 智能修复DP查询中的常见问题

这个模块负责：
1. 检测DP查询中的常见问题
2. 自动修复数据类型不匹配
3. 处理null值和NaN值
4. 优化查询性能
5. 提供修复建议和警告
"""

import polars as pl
import opendp.prelude as dp
from typing import Dict, List, Optional, Tuple, Any, Union
import warnings
import logging
from dataclasses import dataclass
from enum import Enum

from metadata_analyzer import MetadataAnalyzer, ColumnMetadata, ColumnType, SemanticCategory


class FixType(Enum):
    """修复类型枚举"""
    TYPE_CONVERSION = "type_conversion"
    NULL_HANDLING = "null_handling"
    NAN_HANDLING = "nan_handling"
    BOUNDS_ADJUSTMENT = "bounds_adjustment"
    CANDIDATES_GENERATION = "candidates_generation"
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    SAFETY_CHECK = "safety_check"


@dataclass
class FixResult:
    """修复结果"""
    fix_type: FixType
    original_expr: pl.Expr
    fixed_expr: pl.Expr
    description: str
    confidence: float
    applied: bool = False


class AutoFixer:
    """
    自动修复器 - 智能修复DP查询问题
    """
    
    def __init__(self, config: Optional[Any] = None, metadata_analyzer: Optional[MetadataAnalyzer] = None):
        """
        初始化自动修复器
        
        Args:
            config: DP配置对象
            metadata_analyzer: 元数据分析器实例
        """
        self.config = config
        self.metadata_analyzer = metadata_analyzer or MetadataAnalyzer(config)
        self.logger = logging.getLogger(__name__)
        
        # 修复规则库
        self.fix_rules = self._build_fix_rules()
        
        # 修复统计
        self.fixes_applied = []
        self.fixes_suggested = []
    
    def analyze_and_fix_expression(self, expr: pl.Expr, context_metadata: Optional[Dict[str, ColumnMetadata]] = None) -> Tuple[pl.Expr, List[FixResult]]:
        """
        分析并修复表达式
        
        Args:
            expr: 原始表达式
            context_metadata: 上下文元数据
            
        Returns:
            Tuple[pl.Expr, List[FixResult]]: 修复后的表达式和修复结果列表
        """
        fixes_applied = []
        current_expr = expr
        
        # 获取表达式涉及的列
        columns = self._extract_columns_from_expr(expr)
        
        # 为每个列检查和修复问题
        for column in columns:
            column_metadata = None
            if context_metadata and column in context_metadata:
                column_metadata = context_metadata[column]
            
            # 应用修复规则
            for rule in self.fix_rules:
                fix_result = rule(current_expr, column, column_metadata)
                if fix_result and self._should_apply_fix(fix_result):
                    current_expr = fix_result.fixed_expr
                    fix_result.applied = True
                    fixes_applied.append(fix_result)
                    
                    if self.config and hasattr(self.config, 'show_warnings') and self.config.show_warnings:
                        warnings.warn(f"自动修复: {fix_result.description}")
                    
                    self.logger.info(f"应用修复: {fix_result.description}")
        
        # 全局表达式优化
        optimized_expr, optimization_fixes = self._optimize_expression(current_expr)
        fixes_applied.extend(optimization_fixes)
        
        self.fixes_applied.extend(fixes_applied)
        return optimized_expr, fixes_applied
    
    def check_expression_safety(self, expr: pl.Expr, context_metadata: Optional[Dict[str, ColumnMetadata]] = None) -> List[str]:
        """
        检查表达式的安全性问题
        
        Args:
            expr: 要检查的表达式
            context_metadata: 上下文元数据
            
        Returns:
            List[str]: 发现的问题列表
        """
        issues = []
        expr_str = str(expr).lower()
        
        # 检查null值处理
        if '.mean()' in expr_str or '.sum()' in expr_str or '.std()' in expr_str:
            if '.fill_null(' not in expr_str:
                issues.append("聚合操作缺少null值处理，可能导致不一致的结果")
        
        # 检查数据类型
        if '.mean()' in expr_str or '.sum()' in expr_str:
            if '.cast(' not in expr_str:
                issues.append("数值操作建议显式转换数据类型以提高数值稳定性")
        
        # 检查边界设置
        if '.dp.mean(' in expr_str or '.dp.sum(' in expr_str:
            if 'bounds=' not in expr_str:
                issues.append("DP操作缺少bounds参数，可能导致隐私预算浪费")
        
        # 检查median候选值
        if '.dp.median(' in expr_str:
            if 'candidates' not in expr_str:
                issues.append("DP median操作缺少candidates参数")
        
        return issues
    
    def suggest_improvements(self, expr: pl.Expr, context_metadata: Optional[Dict[str, ColumnMetadata]] = None) -> List[str]:
        """
        提供表达式改进建议
        
        Args:
            expr: 要分析的表达式
            context_metadata: 上下文元数据
            
        Returns:
            List[str]: 改进建议列表
        """
        suggestions = []
        expr_str = str(expr).lower()
        
        # 性能优化建议
        if '.cast(' in expr_str and '.fill_null(' in expr_str:
            suggestions.append("考虑先处理null值再进行类型转换以提高性能")
        
        # 精度优化建议
        if '.cast(float64)' in expr_str:
            suggestions.append("对于DP操作，Int64通常比Float64提供更好的数值稳定性")
        
        # 隐私预算优化建议
        if context_metadata:
            columns = self._extract_columns_from_expr(expr)
            for column in columns:
                if column in context_metadata:
                    metadata = context_metadata[column]
                    if metadata.semantic_category != SemanticCategory.UNKNOWN:
                        suggestions.append(f"列 {column} 被识别为 {metadata.semantic_category.value}，建议使用专门的bounds设置")
        
        return suggestions
    
    def _extract_columns_from_expr(self, expr: pl.Expr) -> List[str]:
        """从表达式中提取列名"""
        expr_str = str(expr)
        columns = []
        
        # 匹配 col("column_name") 模式
        import re
        matches = re.findall(r'col\("([^"]+)"\)', expr_str)
        columns.extend(matches)
        
        return list(set(columns))  # 去重
    
    def _build_fix_rules(self) -> List[callable]:
        """构建修复规则库"""
        return [
            self._fix_type_conversion,
            self._fix_null_handling,
            self._fix_nan_handling,
            self._fix_bounds_requirement,
            self._fix_candidates_requirement,
            self._fix_performance_issues
        ]
    
    def _fix_type_conversion(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复数据类型转换问题"""
        expr_str = str(expr)
        
        # 检查是否需要类型转换
        if '.mean()' in expr_str or '.sum()' in expr_str or '.std()' in expr_str:
            if '.cast(' not in expr_str and column in expr_str:
                # 基于元数据选择合适的类型
                target_type = pl.Int64  # 默认使用Int64提高数值稳定性
                
                if metadata:
                    if metadata.column_type == ColumnType.NUMERIC_CONTINUOUS:
                        target_type = pl.Float64
                    elif metadata.column_type == ColumnType.NUMERIC_DISCRETE:
                        target_type = pl.Int64
                
                # 创建修复后的表达式
                fixed_expr = self._add_type_conversion(expr, column, target_type)
                
                return FixResult(
                    fix_type=FixType.TYPE_CONVERSION,
                    original_expr=expr,
                    fixed_expr=fixed_expr,
                    description=f"为列 {column} 添加类型转换到 {target_type}",
                    confidence=0.8
                )
        
        return None
    
    def _fix_null_handling(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复null值处理问题"""
        expr_str = str(expr)
        
        # 检查聚合操作是否处理了null值
        if ('.mean()' in expr_str or '.sum()' in expr_str or '.median()' in expr_str) and column in expr_str:
            if '.fill_null(' not in expr_str:
                # 确定填充值
                fill_value = 0  # 默认值
                
                if metadata and metadata.suggested_fill_value is not None:
                    fill_value = metadata.suggested_fill_value
                elif metadata:
                    # 基于语义类别选择填充值
                    if metadata.semantic_category == SemanticCategory.AGE:
                        fill_value = 35
                    elif metadata.semantic_category == SemanticCategory.INCOME:
                        fill_value = 50000
                    elif metadata.semantic_category == SemanticCategory.SCORE:
                        fill_value = 75
                    elif metadata.mean_value is not None:
                        fill_value = metadata.mean_value
                
                # 创建修复后的表达式
                fixed_expr = self._add_null_handling(expr, column, fill_value)
                
                return FixResult(
                    fix_type=FixType.NULL_HANDLING,
                    original_expr=expr,
                    fixed_expr=fixed_expr,
                    description=f"为列 {column} 添加null值处理，填充值: {fill_value}",
                    confidence=0.9
                )
        
        return None
    
    def _fix_nan_handling(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复NaN值处理问题"""
        expr_str = str(expr)
        
        # 检查是否需要NaN处理
        if metadata and metadata.column_type in [ColumnType.NUMERIC_CONTINUOUS, ColumnType.NUMERIC_DISCRETE]:
            if '.fill_nan(' not in expr_str and column in expr_str:
                # 对于浮点数列，添加NaN处理
                if metadata.data_type in [pl.Float32, pl.Float64]:
                    fill_value = metadata.suggested_fill_value or metadata.mean_value or 0
                    
                    fixed_expr = self._add_nan_handling(expr, column, fill_value)
                    
                    return FixResult(
                        fix_type=FixType.NAN_HANDLING,
                        original_expr=expr,
                        fixed_expr=fixed_expr,
                        description=f"为列 {column} 添加NaN值处理",
                        confidence=0.7
                    )
        
        return None
    
    def _fix_bounds_requirement(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复bounds参数缺失问题"""
        expr_str = str(expr)
        
        # 检查DP操作是否缺少bounds
        if ('.dp.mean(' in expr_str or '.dp.sum(' in expr_str) and 'bounds=' not in expr_str:
            bounds = (0, 1000000)  # 默认bounds
            
            if metadata and metadata.suggested_bounds:
                bounds = metadata.suggested_bounds
            elif metadata:
                # 基于语义类别设置bounds
                if metadata.semantic_category == SemanticCategory.AGE:
                    bounds = (0, 120)
                elif metadata.semantic_category == SemanticCategory.PERCENTAGE:
                    bounds = (0, 100)
                elif metadata.semantic_category == SemanticCategory.INCOME:
                    bounds = (0, 1000000)
            
            fixed_expr = self._add_bounds_parameter(expr, bounds)
            
            return FixResult(
                fix_type=FixType.BOUNDS_ADJUSTMENT,
                original_expr=expr,
                fixed_expr=fixed_expr,
                description=f"为DP操作添加bounds参数: {bounds}",
                confidence=0.8
            )
        
        return None
    
    def _fix_candidates_requirement(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复candidates参数缺失问题"""
        expr_str = str(expr)
        
        # 检查median操作是否缺少candidates
        if '.dp.median(' in expr_str and not any(x in expr_str for x in ['candidates', 'Series']):
            candidates = list(range(0, 101))  # 默认candidates
            
            if metadata and metadata.suggested_candidates:
                candidates = metadata.suggested_candidates
            elif metadata and metadata.suggested_bounds:
                # 基于bounds生成candidates
                min_val, max_val = metadata.suggested_bounds
                range_size = max_val - min_val
                
                if range_size <= 100:
                    candidates = list(range(int(min_val), int(max_val) + 1))
                else:
                    step = range_size / 99
                    candidates = [min_val + i * step for i in range(100)]
            
            fixed_expr = self._add_candidates_parameter(expr, candidates)
            
            return FixResult(
                fix_type=FixType.CANDIDATES_GENERATION,
                original_expr=expr,
                fixed_expr=fixed_expr,
                description=f"为median操作添加candidates参数 ({len(candidates)}个候选值)",
                confidence=0.7
            )
        
        return None
    
    def _fix_performance_issues(self, expr: pl.Expr, column: str, metadata: Optional[ColumnMetadata]) -> Optional[FixResult]:
        """修复性能问题"""
        expr_str = str(expr)
        
        # 检查操作顺序优化
        if '.cast(' in expr_str and '.fill_null(' in expr_str:
            # 建议先填充null再转换类型
            if expr_str.find('.cast(') < expr_str.find('.fill_null('):
                # 这里只是示例，实际实现需要更复杂的表达式重写
                return FixResult(
                    fix_type=FixType.PERFORMANCE_OPTIMIZATION,
                    original_expr=expr,
                    fixed_expr=expr,  # 暂时不修改
                    description=f"建议优化列 {column} 的操作顺序：先fill_null再cast",
                    confidence=0.5
                )
        
        return None
    
    def _add_type_conversion(self, expr: pl.Expr, column: str, target_type: pl.DataType) -> pl.Expr:
        """为表达式添加类型转换"""
        # 这是一个简化实现，实际可能需要更复杂的表达式重写
        expr_str = str(expr)
        if f'col("{column}")' in expr_str:
            # 创建新的表达式，在列引用后添加cast
            return pl.col(column).cast(target_type)
        return expr
    
    def _add_null_handling(self, expr: pl.Expr, column: str, fill_value: Any) -> pl.Expr:
        """为表达式添加null值处理"""
        expr_str = str(expr)
        if f'col("{column}")' in expr_str:
            # 创建新的表达式，在列引用后添加fill_null
            return pl.col(column).fill_null(fill_value)
        return expr
    
    def _add_nan_handling(self, expr: pl.Expr, column: str, fill_value: Any) -> pl.Expr:
        """为表达式添加NaN值处理"""
        expr_str = str(expr)
        if f'col("{column}")' in expr_str:
            # 创建新的表达式，在列引用后添加fill_nan
            return pl.col(column).fill_nan(fill_value)
        return expr
    
    def _add_bounds_parameter(self, expr: pl.Expr, bounds: Tuple[float, float]) -> pl.Expr:
        """为DP操作添加bounds参数"""
        # 这需要更复杂的表达式重写逻辑
        # 这里只是占位符实现
        return expr
    
    def _add_candidates_parameter(self, expr: pl.Expr, candidates: List) -> pl.Expr:
        """为median操作添加candidates参数"""
        # 这需要更复杂的表达式重写逻辑
        # 这里只是占位符实现
        return expr
    
    def _optimize_expression(self, expr: pl.Expr) -> Tuple[pl.Expr, List[FixResult]]:
        """优化表达式"""
        optimizations = []
        
        # 这里可以添加各种表达式优化逻辑
        # 例如：常量折叠、操作重排序等
        
        return expr, optimizations
    
    def _should_apply_fix(self, fix_result: FixResult) -> bool:
        """判断是否应该应用修复"""
        if not self.config:
            return True
        
        # 基于配置和置信度决定是否应用修复
        auto_fix = getattr(self.config, 'auto_fix', True)
        confidence_threshold = getattr(self.config, 'fix_confidence_threshold', 0.5)
        
        return auto_fix and fix_result.confidence >= confidence_threshold
    
    def get_fix_summary(self) -> Dict[str, Any]:
        """获取修复统计摘要"""
        fix_counts = {}
        for fix in self.fixes_applied:
            fix_type = fix.fix_type.value
            fix_counts[fix_type] = fix_counts.get(fix_type, 0) + 1
        
        return {
            "total_fixes": len(self.fixes_applied),
            "fix_counts": fix_counts,
            "average_confidence": sum(f.confidence for f in self.fixes_applied) / len(self.fixes_applied) if self.fixes_applied else 0
        }
    
    def reset_statistics(self):
        """重置统计信息"""
        self.fixes_applied = []
        self.fixes_suggested = []
