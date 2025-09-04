"""
DP Polars Enhanced - 增强的差分隐私Polars集成

这个包提供了更友好的OpenDP-Polars集成接口，自动处理常见的DP问题。

主要功能：
- 自动表达式转换（median, mean, sum等）
- 智能错误检测和修复
- 简化的API接口
- 更好的用户体验

使用示例：
    ```python
    import dp_polars_enhanced as dpe
    
    # 快速开始
    result = dpe.quick_dp_query("data.csv", epsilon=1.0).select(
        pl.col("income").median(),
        pl.col("age").mean()
    ).collect()
    
    # 或者使用配置对象
    config = dpe.DPConfig(epsilon=1.0, delta=1e-7)
    dp_query = dpe.enhanced_dp_context(data, config)
    ```
"""

from .api import (
    DPConfig,
    enhanced_dp_context,
    quick_dp_query,
    dp_query,  # 别名
    validate_dp_config
)

from .metadata_analyzer import (
    MetadataAnalyzer,
    ColumnMetadata,
    ColumnType,
    SemanticCategory
)

from .auto_fixer import (
    AutoFixer,
    FixResult,
    FixType
)

# 版本信息
__version__ = "0.1.0"
__author__ = "DP Polars Enhanced Team"

# 主要导出
__all__ = [
    "DPConfig",
    "enhanced_dp_context", 
    "quick_dp_query",
    "dp_query",
    "validate_dp_config",
    "__version__"
]

# 延迟导入其他模块，避免循环依赖
def __getattr__(name: str):
    """延迟导入支持"""
    if name == "EnhancedDPQueryBuilder":
        from .query_builder import EnhancedDPQueryBuilder
        return EnhancedDPQueryBuilder
    
    elif name == "DPExpressionConverter":
        from .expression_converter import DPExpressionConverter
        return DPExpressionConverter
    
    elif name == "MetadataAnalyzer":
        from .metadata_analyzer import MetadataAnalyzer
        return MetadataAnalyzer
    
    elif name == "AutoFixer":
        from .auto_fixer import AutoFixer
        return AutoFixer
    
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


def enable_opendp_features():
    """启用OpenDP的contrib特性"""
    try:
        import opendp.prelude as dp
        dp.enable_features("contrib")
        print("✅ OpenDP contrib特性已启用")
    except ImportError:
        print("❌ OpenDP未安装，请先安装: pip install opendp")
    except Exception as e:
        print(f"⚠️  启用OpenDP特性时出错: {e}")


# 自动启用OpenDP特性（如果可用）
try:
    enable_opendp_features()
except:
    pass  # 静默失败，让用户手动处理
