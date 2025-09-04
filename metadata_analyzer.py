"""
元数据分析器 - 智能分析数据结构和列特征

这个模块负责：
1. 分析DataFrame的列类型、分布和特征
2. 推断列的语义含义（年龄、收入、分数等）
3. 为DP操作提供智能的参数建议
4. 检测数据质量问题
"""

import polars as pl
from typing import Dict, List, Optional, Tuple, Any, Union
import re
import logging
from dataclasses import dataclass
from enum import Enum


class ColumnType(Enum):
    """列类型枚举"""
    NUMERIC_CONTINUOUS = "numeric_continuous"
    NUMERIC_DISCRETE = "numeric_discrete"
    CATEGORICAL = "categorical"
    BOOLEAN = "boolean"
    TEXT = "text"
    DATETIME = "datetime"
    UNKNOWN = "unknown"


class SemanticCategory(Enum):
    """语义类别枚举"""
    AGE = "age"
    INCOME = "income"
    SCORE = "score"
    COUNT = "count"
    PERCENTAGE = "percentage"
    IDENTIFIER = "identifier"
    RATING = "rating"
    PRICE = "price"
    QUANTITY = "quantity"
    DURATION = "duration"
    UNKNOWN = "unknown"


@dataclass
class ColumnMetadata:
    """列元数据"""
    name: str
    data_type: pl.DataType
    column_type: ColumnType
    semantic_category: SemanticCategory
    
    # 数值统计
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean_value: Optional[float] = None
    median_value: Optional[float] = None
    std_value: Optional[float] = None
    
    # 数据质量
    null_count: int = 0
    null_percentage: float = 0.0
    unique_count: Optional[int] = None
    cardinality_ratio: Optional[float] = None
    
    # DP相关建议
    suggested_bounds: Optional[Tuple[float, float]] = None
    suggested_fill_value: Optional[Union[float, str]] = None
    suggested_candidates: Optional[List] = None
    
    # 置信度
    semantic_confidence: float = 0.0
    bounds_confidence: float = 0.0


class MetadataAnalyzer:
    """
    元数据分析器 - 智能分析数据特征
    """
    
    def __init__(self, config: Optional[Any] = None):
        """
        初始化分析器
        
        Args:
            config: DP配置对象
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 语义模式库
        self.semantic_patterns = self._build_semantic_patterns()
        
        # 边界规则库
        self.bounds_rules = self._build_bounds_rules()
        
    def analyze_dataframe(self, df: Union[pl.DataFrame, pl.LazyFrame]) -> Dict[str, ColumnMetadata]:
        """
        分析整个DataFrame的元数据
        
        Args:
            df: 要分析的DataFrame
            
        Returns:
            Dict[str, ColumnMetadata]: 列名到元数据的映射
        """
        # 如果是LazyFrame，收集样本进行分析
        if isinstance(df, pl.LazyFrame):
            sample_df = df.limit(10000).collect()
        else:
            sample_df = df
            
        metadata = {}
        
        for column in sample_df.columns:
            self.logger.info(f"分析列: {column}")
            metadata[column] = self.analyze_column(sample_df, column)
            
        return metadata
    
    def analyze_column(self, df: pl.DataFrame, column_name: str) -> ColumnMetadata:
        """
        分析单个列的元数据
        
        Args:
            df: DataFrame
            column_name: 列名
            
        Returns:
            ColumnMetadata: 列的元数据
        """
        col_data = df.select(column_name)
        data_type = col_data.dtypes[0]
        
        # 基础统计
        null_count = col_data.null_count().item(0, 0)
        total_count = len(df)
        null_percentage = null_count / total_count if total_count > 0 else 0
        
        # 确定列类型
        column_type = self._determine_column_type(col_data, column_name)
        
        # 语义分析
        semantic_category, semantic_confidence = self._analyze_semantics(column_name, col_data, column_type)
        
        # 创建基础元数据
        metadata = ColumnMetadata(
            name=column_name,
            data_type=data_type,
            column_type=column_type,
            semantic_category=semantic_category,
            null_count=null_count,
            null_percentage=null_percentage,
            semantic_confidence=semantic_confidence
        )
        
        # 数值列的额外分析
        if column_type in [ColumnType.NUMERIC_CONTINUOUS, ColumnType.NUMERIC_DISCRETE]:
            self._analyze_numeric_column(col_data, metadata)
            
        # 分类列的额外分析
        elif column_type == ColumnType.CATEGORICAL:
            self._analyze_categorical_column(col_data, metadata)
            
        # 生成DP建议
        self._generate_dp_suggestions(metadata)
        
        return metadata
    
    def _determine_column_type(self, col_data: pl.DataFrame, column_name: str) -> ColumnType:
        """确定列的类型"""
        data_type = col_data.dtypes[0]
        
        # 基于数据类型的初步判断
        if data_type in [pl.Int8, pl.Int16, pl.Int32, pl.Int64, pl.UInt8, pl.UInt16, pl.UInt32, pl.UInt64]:
            return ColumnType.NUMERIC_DISCRETE
        elif data_type in [pl.Float32, pl.Float64]:
            return ColumnType.NUMERIC_CONTINUOUS
        elif data_type == pl.Boolean:
            return ColumnType.BOOLEAN
        elif data_type in [pl.Utf8, pl.Categorical]:
            # 检查是否为数值型字符串
            try:
                non_null_data = col_data.drop_nulls()
                if len(non_null_data) > 0:
                    # 尝试转换为数值
                    numeric_converted = non_null_data.with_columns(
                        pl.col(col_data.columns[0]).cast(pl.Float64, strict=False)
                    )
                    if numeric_converted.null_count().item(0, 0) == 0:
                        return ColumnType.NUMERIC_CONTINUOUS
            except:
                pass
            return ColumnType.CATEGORICAL
        elif data_type in [pl.Date, pl.Datetime, pl.Time]:
            return ColumnType.DATETIME
        else:
            return ColumnType.UNKNOWN
    
    def _analyze_semantics(self, column_name: str, col_data: pl.DataFrame, column_type: ColumnType) -> Tuple[SemanticCategory, float]:
        """分析列的语义含义"""
        column_lower = column_name.lower()
        
        # 基于列名的模式匹配
        for category, patterns in self.semantic_patterns.items():
            for pattern in patterns:
                if re.search(pattern, column_lower):
                    confidence = 0.8  # 基于列名的高置信度
                    
                    # 基于数据内容验证
                    if self._validate_semantic_category(col_data, category, column_type):
                        confidence = 0.9
                    else:
                        confidence = 0.5  # 降低置信度
                    
                    return category, confidence
        
        # 基于数据分布的推断
        if column_type in [ColumnType.NUMERIC_CONTINUOUS, ColumnType.NUMERIC_DISCRETE]:
            category, confidence = self._infer_from_distribution(col_data)
            if category != SemanticCategory.UNKNOWN:
                return category, confidence
        
        return SemanticCategory.UNKNOWN, 0.0
    
    def _validate_semantic_category(self, col_data: pl.DataFrame, category: SemanticCategory, column_type: ColumnType) -> bool:
        """验证语义类别是否与数据匹配"""
        if column_type not in [ColumnType.NUMERIC_CONTINUOUS, ColumnType.NUMERIC_DISCRETE]:
            return False
            
        try:
            stats = col_data.select([
                pl.col(col_data.columns[0]).min().alias("min"),
                pl.col(col_data.columns[0]).max().alias("max"),
                pl.col(col_data.columns[0]).mean().alias("mean")
            ]).row(0)
            
            min_val, max_val, mean_val = stats
            
            if category == SemanticCategory.AGE:
                return 0 <= min_val <= 120 and 0 <= max_val <= 120
            elif category == SemanticCategory.PERCENTAGE:
                return 0 <= min_val <= 100 and 0 <= max_val <= 100
            elif category == SemanticCategory.SCORE:
                return 0 <= min_val <= 100 and 0 <= max_val <= 100
            elif category == SemanticCategory.RATING:
                return 1 <= min_val <= 10 and 1 <= max_val <= 10
            elif category == SemanticCategory.COUNT:
                return min_val >= 0 and column_type == ColumnType.NUMERIC_DISCRETE
            elif category == SemanticCategory.INCOME:
                return min_val >= 0 and max_val > 1000  # 假设收入至少大于1000
            elif category == SemanticCategory.PRICE:
                return min_val >= 0
                
        except Exception:
            return False
            
        return True
    
    def _infer_from_distribution(self, col_data: pl.DataFrame) -> Tuple[SemanticCategory, float]:
        """基于数据分布推断语义类别"""
        try:
            stats = col_data.select([
                pl.col(col_data.columns[0]).min().alias("min"),
                pl.col(col_data.columns[0]).max().alias("max"),
                pl.col(col_data.columns[0]).mean().alias("mean")
            ]).row(0)
            
            min_val, max_val, mean_val = stats
            
            # 年龄特征
            if 0 <= min_val <= 120 and 0 <= max_val <= 120 and 15 <= mean_val <= 65:
                return SemanticCategory.AGE, 0.6
            
            # 百分比特征
            if 0 <= min_val <= 100 and 0 <= max_val <= 100:
                return SemanticCategory.PERCENTAGE, 0.4
            
            # 评分特征
            if 1 <= min_val <= 5 and 1 <= max_val <= 5:
                return SemanticCategory.RATING, 0.5
            
        except Exception:
            pass
            
        return SemanticCategory.UNKNOWN, 0.0
    
    def _analyze_numeric_column(self, col_data: pl.DataFrame, metadata: ColumnMetadata):
        """分析数值列的统计信息"""
        try:
            stats = col_data.select([
                pl.col(col_data.columns[0]).min().alias("min"),
                pl.col(col_data.columns[0]).max().alias("max"),
                pl.col(col_data.columns[0]).mean().alias("mean"),
                pl.col(col_data.columns[0]).median().alias("median"),
                pl.col(col_data.columns[0]).std().alias("std"),
                pl.col(col_data.columns[0]).n_unique().alias("unique")
            ]).row(0)
            
            metadata.min_value = stats[0]
            metadata.max_value = stats[1]
            metadata.mean_value = stats[2]
            metadata.median_value = stats[3]
            metadata.std_value = stats[4]
            metadata.unique_count = stats[5]
            
            # 计算基数比率
            total_count = len(col_data) - metadata.null_count
            if total_count > 0:
                metadata.cardinality_ratio = metadata.unique_count / total_count
                
        except Exception as e:
            self.logger.warning(f"分析数值列 {metadata.name} 时出错: {e}")
    
    def _analyze_categorical_column(self, col_data: pl.DataFrame, metadata: ColumnMetadata):
        """分析分类列的信息"""
        try:
            unique_count = col_data.select(pl.col(col_data.columns[0]).n_unique()).item(0, 0)
            metadata.unique_count = unique_count
            
            # 计算基数比率
            total_count = len(col_data) - metadata.null_count
            if total_count > 0:
                metadata.cardinality_ratio = unique_count / total_count
                
        except Exception as e:
            self.logger.warning(f"分析分类列 {metadata.name} 时出错: {e}")
    
    def _generate_dp_suggestions(self, metadata: ColumnMetadata):
        """为DP操作生成建议"""
        # 生成边界建议
        if metadata.semantic_category in self.bounds_rules:
            rule = self.bounds_rules[metadata.semantic_category]
            metadata.suggested_bounds = rule["bounds"]
            metadata.suggested_fill_value = rule["fill_value"]
            metadata.bounds_confidence = rule["confidence"]
        elif metadata.column_type in [ColumnType.NUMERIC_CONTINUOUS, ColumnType.NUMERIC_DISCRETE]:
            # 基于数据分布生成边界
            if metadata.min_value is not None and metadata.max_value is not None:
                # 添加一些边界扩展以处理异常值
                range_size = metadata.max_value - metadata.min_value
                padding = range_size * 0.1
                
                suggested_min = max(0, metadata.min_value - padding)
                suggested_max = metadata.max_value + padding
                
                metadata.suggested_bounds = (suggested_min, suggested_max)
                metadata.suggested_fill_value = metadata.median_value or metadata.mean_value
                metadata.bounds_confidence = 0.6
        
        # 生成candidates建议（用于median）
        if metadata.suggested_bounds and metadata.column_type == ColumnType.NUMERIC_DISCRETE:
            min_val, max_val = metadata.suggested_bounds
            range_size = max_val - min_val
            
            if range_size <= 100:
                # 小范围：使用所有整数
                metadata.suggested_candidates = list(range(int(min_val), int(max_val) + 1))
            else:
                # 大范围：使用均匀分布的候选值
                step = range_size / 99
                metadata.suggested_candidates = [min_val + i * step for i in range(100)]
    
    def _build_semantic_patterns(self) -> Dict[SemanticCategory, List[str]]:
        """构建语义模式库"""
        return {
            SemanticCategory.AGE: [
                r'\bage\b', r'\byears?\b', r'\byrs?\b', r'年龄', r'岁'
            ],
            SemanticCategory.INCOME: [
                r'\bincome\b', r'\bsalary\b', r'\bwage\b', r'\bearning\b', 
                r'收入', r'薪水', r'工资', r'薪资'
            ],
            SemanticCategory.SCORE: [
                r'\bscore\b', r'\bpoint\b', r'\bgrade\b', r'分数', r'得分', r'成绩'
            ],
            SemanticCategory.COUNT: [
                r'\bcount\b', r'\bnumber\b', r'\bnum\b', r'\bquantity\b', 
                r'数量', r'个数', r'计数'
            ],
            SemanticCategory.PERCENTAGE: [
                r'\bpercent\b', r'\bpct\b', r'\brate\b', r'\bratio\b', 
                r'百分比', r'比率', r'比例'
            ],
            SemanticCategory.RATING: [
                r'\brating\b', r'\brank\b', r'\bstar\b', r'评分', r'评级', r'星级'
            ],
            SemanticCategory.PRICE: [
                r'\bprice\b', r'\bcost\b', r'\bamount\b', r'\bfee\b', 
                r'价格', r'费用', r'金额'
            ],
            SemanticCategory.DURATION: [
                r'\btime\b', r'\bduration\b', r'\bhour\b', r'\bminute\b', 
                r'时间', r'持续时间', r'工时'
            ]
        }
    
    def _build_bounds_rules(self) -> Dict[SemanticCategory, Dict[str, Any]]:
        """构建边界规则库"""
        return {
            SemanticCategory.AGE: {
                "bounds": (0, 120),
                "fill_value": 35,
                "confidence": 0.9
            },
            SemanticCategory.PERCENTAGE: {
                "bounds": (0, 100),
                "fill_value": 50,
                "confidence": 0.9
            },
            SemanticCategory.SCORE: {
                "bounds": (0, 100),
                "fill_value": 75,
                "confidence": 0.8
            },
            SemanticCategory.RATING: {
                "bounds": (1, 5),
                "fill_value": 3,
                "confidence": 0.8
            },
            SemanticCategory.COUNT: {
                "bounds": (0, 1000000),
                "fill_value": 0,
                "confidence": 0.6
            },
            SemanticCategory.INCOME: {
                "bounds": (0, 1000000),
                "fill_value": 50000,
                "confidence": 0.7
            },
            SemanticCategory.PRICE: {
                "bounds": (0, 100000),
                "fill_value": 100,
                "confidence": 0.6
            },
            SemanticCategory.DURATION: {
                "bounds": (0, 80),
                "fill_value": 40,
                "confidence": 0.7
            }
        }
    
    def get_column_suggestions(self, column_name: str, metadata: Optional[ColumnMetadata] = None) -> Dict[str, Any]:
        """
        获取列的DP操作建议
        
        Args:
            column_name: 列名
            metadata: 可选的预计算元数据
            
        Returns:
            Dict: 包含bounds、fill_value、candidates等建议
        """
        if metadata is None:
            # 基于列名的快速推断
            column_lower = column_name.lower()
            
            for category, patterns in self.semantic_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, column_lower):
                        if category in self.bounds_rules:
                            rule = self.bounds_rules[category]
                            return {
                                "bounds": rule["bounds"],
                                "fill_value": rule["fill_value"],
                                "semantic_category": category.value,
                                "confidence": rule["confidence"]
                            }
        else:
            # 使用预计算的元数据
            return {
                "bounds": metadata.suggested_bounds,
                "fill_value": metadata.suggested_fill_value,
                "candidates": metadata.suggested_candidates,
                "semantic_category": metadata.semantic_category.value,
                "confidence": metadata.bounds_confidence
            }
        
        # 默认建议
        return {
            "bounds": (0, 1000000),
            "fill_value": 0,
            "semantic_category": "unknown",
            "confidence": 0.1
        }
