"""
查询构建器 - 模拟Polars链式API的核心组件

这个模块提供EnhancedDPQueryBuilder类，它模拟Polars的LazyFrame API，
但自动处理差分隐私转换和优化。
"""

import polars as pl
import opendp.prelude as dp
from typing import List, Tuple, Any, Optional, Dict, TYPE_CHECKING
import warnings
from dataclasses import dataclass

if TYPE_CHECKING:
    from api import DPConfig


@dataclass 
class QueryOperation:
    """查询操作的内部表示"""
    op_type: str  # "select", "group_by", "agg", "filter", etc.
    args: List[Any]
    kwargs: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.kwargs is None:
            self.kwargs = {}


class EnhancedDPQueryBuilder:
    """
    增强的DP查询构建器
    
    提供类似Polars LazyFrame的链式API，但自动处理差分隐私转换。
    """
    
    def __init__(self, context: dp.Context, config: 'DPConfig'):
        """
        初始化查询构建器
        
        Args:
            context: OpenDP上下文
            config: DP配置对象
        """
        self.context = context
        self.config = config
        self._operations: List[QueryOperation] = []
        self._auto_fixes: List[str] = []
        self._conversion_stats = {
            "expressions_converted": 0,
            "auto_fixes_applied": 0,
            "warnings_generated": 0
        }
    
    def select(self, *exprs) -> 'EnhancedDPQueryBuilder':
        """
        选择列，自动转换表达式为DP安全版本
        
        Args:
            *exprs: Polars表达式列表
            
        Returns:
            self: 支持链式调用
            
        Example:
            ```python
            query.select(
                pl.col("income").median(),  # 自动转换为.dp.median()
                pl.col("age").mean(),       # 自动转换为.dp.mean()
                pl.len()                    # 自动转换为dp.len()
            )
            ```
        """
        converted_exprs = []
        
        for expr in exprs:
            try:
                converted = self._convert_expression(expr)
                converted_exprs.append(converted)
                self._conversion_stats["expressions_converted"] += 1
                
            except Exception as e:
                if self.config.auto_fix:
                    # 尝试自动修复
                    fixed_expr = self._attempt_auto_fix(expr, e)
                    if fixed_expr is not None:
                        converted_exprs.append(fixed_expr)
                        self._conversion_stats["auto_fixes_applied"] += 1
                        continue
                
                # 如果无法自动修复，重新抛出错误
                raise e
        
        # 记录操作
        self._operations.append(QueryOperation("select", converted_exprs))
        return self
    
    def group_by(self, *by) -> 'EnhancedDPQueryBuilder':
        """
        分组操作，自动处理Categorical数据问题
        
        Args:
            *by: 分组列名或表达式
            
        Returns:
            self: 支持链式调用
        """
        safe_by = []
        
        for col in by:
            # 检查并处理Categorical问题
            processed_col = self._handle_groupby_column(col)
            safe_by.append(processed_col)
        
        self._operations.append(QueryOperation("group_by", safe_by))
        return self
    
    def agg(self, *aggs) -> 'EnhancedDPQueryBuilder':
        """
        聚合操作，重用select的转换逻辑
        
        Args:
            *aggs: 聚合表达式列表
            
        Returns:
            self: 支持链式调用
        """
        # 聚合操作本质上就是select，所以重用转换逻辑
        converted_aggs = []
        
        for agg in aggs:
            converted = self._convert_expression(agg)
            converted_aggs.append(converted)
        
        self._operations.append(QueryOperation("agg", converted_aggs))
        return self
    
    def filter(self, predicate) -> 'EnhancedDPQueryBuilder':
        """
        过滤操作
        
        Args:
            predicate: 过滤条件表达式
            
        Returns:
            self: 支持链式调用
        """
        # TODO: 过滤操作可能影响DP保证，需要仔细处理
        if self.config.show_warnings:
            warnings.warn(
                "过滤操作可能影响差分隐私保证，请确保过滤条件不依赖于敏感数据",
                UserWarning
            )
        
        self._operations.append(QueryOperation("filter", [predicate]))
        return self
    
    def collect(self) -> pl.DataFrame:
        """
        执行查询并返回结果
        
        Returns:
            pl.DataFrame: 查询结果
        """
        if self.config.preview_mode:
            # 预览模式：只显示隐私成本，不执行查询
            return self.preview_privacy_cost()
        
        # 构建OpenDP查询
        query = self._build_opendp_query()
        
        # 显示统计信息
        if self.config.show_warnings and self._auto_fixes:
            print("🔧 自动修复应用:")
            for fix in self._auto_fixes:
                print(f"  - {fix}")
        
        # 显示转换统计
        if self.config.show_warnings:
            stats = self._conversion_stats
            if stats["expressions_converted"] > 0:
                print(f"📊 转换统计: {stats['expressions_converted']}个表达式已转换, "
                      f"{stats['auto_fixes_applied']}个自动修复")
        
        try:
            # 自动release并collect
            result = query.release().collect()
            return result
            
        except Exception as e:
            # 提供更友好的错误信息
            error_msg = f"执行DP查询时出错: {e}"
            
            # 检查常见错误模式并提供建议
            if "median" in str(e).lower():
                error_msg += "\n💡 建议: median操作需要candidates参数，请检查数据范围"
            elif "categorical" in str(e).lower():
                error_msg += "\n💡 建议: Categorical数据可能需要转换为Enum类型"
            elif "null" in str(e).lower():
                error_msg += "\n💡 建议: 请确保使用.fill_null()处理空值"
            
            raise RuntimeError(error_msg)
    
    def preview_privacy_cost(self) -> pl.DataFrame:
        """
        预览隐私成本，不实际执行查询
        
        Returns:
            pl.DataFrame: 隐私成本摘要
        """
        query = self._build_opendp_query()
        return query.summarize()
    
    def _build_opendp_query(self):
        """构建OpenDP查询对象"""
        query = self.context.query()
        
        # 按顺序应用所有操作
        for operation in self._operations:
            if operation.op_type == "select":
                query = query.select(*operation.args)
            elif operation.op_type == "group_by":
                query = query.group_by(*operation.args)
            elif operation.op_type == "agg":
                query = query.agg(*operation.args)
            elif operation.op_type == "filter":
                query = query.filter(*operation.args)
            else:
                warnings.warn(f"未知的操作类型: {operation.op_type}")
        
        return query
    
    def _convert_expression(self, expr) -> Any:
        """
        转换单个表达式为DP安全版本
        
        这是一个简化的转换器，后续会被独立的expression_converter模块替代
        """        # 直接导入避免循环依赖
        try:
            from expression_converter import DPExpressionConverter
            converter = DPExpressionConverter(self.config)
            return converter.convert_expr(expr, self._get_column_metadata(expr))
        except ImportError:
            # 如果转换器模块还不存在，使用简化版本
            return self._simple_convert_expression(expr)
    
    def _simple_convert_expression(self, expr) -> Any:
        """简化的表达式转换（临时实现）"""
        expr_str = str(expr)
        
        # 处理最常见的转换
        if '.median()' in expr_str:
            if self.config.auto_candidates:
                # 自动生成candidates
                candidates = list(range(0, 1000, 10))
                if self.config.show_warnings:
                    self._auto_fixes.append(f"为median自动生成candidates: {candidates[:5]}...")
                return expr.fill_null(0).dp.median(candidates)
            else:
                raise ValueError("median操作需要candidates参数")
        
        elif '.mean()' in expr_str:
            return expr.fill_null(0).dp.mean()
        
        elif '.sum()' in expr_str:
            return expr.fill_null(0).dp.sum()
        
        elif 'len()' in expr_str or '.count()' in expr_str:
            return dp.len()
        
        else:
            # 如果不需要转换，直接返回原表达式
            return expr
    
    def _handle_groupby_column(self, col):
        """处理group_by列的Categorical问题"""
        # 这里应该检查列的类型并提供适当的建议
        # 简化实现：直接返回列名
        if self.config.show_warnings:
            self._auto_fixes.append(f"检查group_by列 '{col}' 的类型，确保不是data-dependent的Categorical")
        
        return col
    
    def _attempt_auto_fix(self, expr, error):
        """尝试自动修复表达式错误"""
        if "median" in str(error).lower() and self.config.auto_candidates:
            # 如果是median错误，尝试添加默认candidates
            candidates = list(range(0, 100, 10))
            self._auto_fixes.append(f"为median操作自动添加candidates: {candidates}")
            return expr.fill_null(0).dp.median(candidates)
        
        return None
    
    def _get_column_metadata(self, expr) -> Dict:
        """获取列的元数据信息"""
        # 从表达式中提取列名
        expr_str = str(expr)
        
        # 简化的列名提取
        import re
        match = re.search(r'col\("([^"]+)"\)', expr_str)
        if match:
            column_name = match.group(1)
        else:
            column_name = "unknown"
        
        # 基于列名推断基本信息
        metadata = {
            "column_name": column_name,
            "column_type": self._infer_column_type(column_name),
        }
        
        # 添加bounds信息
        bounds = self._infer_bounds(column_name)
        if bounds:
            metadata["bounds"] = bounds
            
        return metadata
    
    def _infer_column_type(self, column_name: str) -> str:
        """基于列名推断数据类型"""
        column_lower = column_name.lower()
        
        if 'age' in column_lower:
            return 'Int64'
        elif 'income' in column_lower or 'salary' in column_lower:
            return 'Int64'
        elif 'score' in column_lower or 'rating' in column_lower:
            return 'Float64'
        elif 'year' in column_lower or 'count' in column_lower:
            return 'Int64'
        else:
            return 'Int64'  # 默认类型
    
    def _infer_bounds(self, column_name: str) -> Optional[tuple]:
        """基于列名推断合理的bounds"""
        column_lower = column_name.lower()
        
        if 'age' in column_lower:
            return (0, 120)
        elif 'income' in column_lower:
            return (0, 1000000)
        elif 'score' in column_lower:
            return (0.0, 100.0)
        elif 'education' in column_lower and 'year' in column_lower:
            return (0, 25)
        else:
            return None
    
    def get_stats(self) -> Dict:
        """获取查询构建统计信息"""
        return {
            "operations_count": len(self._operations),
            "auto_fixes_count": len(self._auto_fixes),
            "conversion_stats": self._conversion_stats.copy(),
            "operations": [op.op_type for op in self._operations]
        }
