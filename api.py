"""
OpenDP Polars Enhanced - 用户友好的API接口层

提供简化的差分隐私查询接口，自动处理OpenDP的复杂性。
"""

import polars as pl
import opendp.prelude as dp
from dataclasses import dataclass
from typing import Optional, Union, Dict, Any
import warnings

# 启用OpenDP的贡献特性
dp.enable_features("contrib")

# 导入查询构建器
from query_builder import EnhancedDPQueryBuilder


@dataclass
class DPConfig:
    """差分隐私配置类 - 简化参数设置"""
    
    # 核心隐私参数
    epsilon: float = 1.0
    delta: Optional[float] = None
    contributions: int = 1
    
    # 增强功能开关
    auto_fix: bool = True           # 自动修复常见问题
    auto_bounds: bool = True        # 自动推断数值边界
    auto_candidates: bool = True    # 自动生成median候选值
    
    # 噪声类型选择
    noise_type: str = "auto"        # "laplace", "gaussian", "auto"
      # 调试和优化
    show_warnings: bool = False     # 显示自动修复警告
    preview_mode: bool = False      # 预览模式，只显示隐私成本
    
    def __post_init__(self):
        """验证配置参数"""
        if self.epsilon <= 0:
            raise ValueError("epsilon必须大于0")
        
        if self.delta is not None and (self.delta <= 0 or self.delta >= 1):
            raise ValueError("delta必须在(0,1)范围内")
        
        if self.contributions <= 0:
            raise ValueError("contributions必须大于0")
        
        if self.noise_type not in ["auto", "laplace", "gaussian"]:
            raise ValueError("noise_type必须是 'auto', 'laplace', 或 'gaussian'")


def enhanced_dp_context(
    data: Union[pl.LazyFrame, str], 
    config: DPConfig, 
    split_evenly_over: int = 1,
    margins: Optional[list] = None
) -> EnhancedDPQueryBuilder:
    """
    创建增强的差分隐私查询构建器
    
    Args:
        data: Polars LazyFrame 或 CSV文件路径
        config: DP配置对象
        split_evenly_over: 将隐私预算平均分配给多少个查询
        margins: Margin描述符列表，用于优化噪声
    
    Returns:
        EnhancedDPQueryBuilder: 增强的查询构建器
    
    Example:
        ```python
        config = DPConfig(epsilon=1.0, delta=1e-7)
        dp_query = enhanced_dp_context(pl.scan_csv("data.csv"), config)
        
        result = dp_query.select(
            pl.col("income").median(),  # 自动转换为DP版本
            pl.col("age").mean(),
            pl.len()
        ).collect()
        ```
    """
      # 处理数据输入
    if isinstance(data, str):
        # 如果是文件路径，直接使用
        data_source = data
    elif isinstance(data, pl.LazyFrame):
        # 对于LazyFrame，先尝试直接使用，失败时转为CSV
        data_source = data
    else:
        raise ValueError("data必须是pl.LazyFrame或CSV文件路径")
    
    # 根据配置创建隐私损失
    if config.delta is None:
        # Pure-DP (使用Laplace噪声)
        privacy_loss = dp.loss_of(epsilon=config.epsilon)
    else:
        # Approximate-DP (使用Gaussian噪声)
        privacy_loss = dp.loss_of(epsilon=config.epsilon, delta=config.delta)    # 创建OpenDP上下文
    context_kwargs = {
        "data": data_source,
        "privacy_unit": dp.unit_of(contributions=config.contributions),
        "privacy_loss": privacy_loss,
        "split_evenly_over": split_evenly_over,
    }
    
    # 添加margins如果提供了，否则使用默认配置
    if margins is not None:
        context_kwargs["margins"] = margins
    else:
        # 为常见查询添加默认margin配置
        default_margins = [
            dp.polars.Margin(
                max_partition_length=1000000,  # 默认最大分区长度
                public_info=""  # 空字符串表示没有公开信息
            )
        ]
        context_kwargs["margins"] = default_margins

    try:
        context = dp.Context.compositor(**context_kwargs)
    except Exception as e:
        # 如果直接使用LazyFrame失败，尝试转换为CSV
        if isinstance(data_source, pl.LazyFrame):
            import tempfile
            import os
            
            print("⚠️ 直接使用LazyFrame失败，尝试CSV转换...")
            try:
                # 创建临时CSV文件
                temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
                temp_path = temp_file.name
                temp_file.close()
                
                # 写入CSV
                data_source.collect().write_csv(temp_path)
                  # 重新创建上下文
                context_kwargs["data"] = temp_path
                context = dp.Context.compositor(**context_kwargs)
                
                print(f"✅ CSV转换成功: {temp_path}")
                
            except Exception as e2:
                raise RuntimeError(f"创建OpenDP上下文失败（CSV方式也失败）: {e2}")
        else:
            raise RuntimeError(f"创建OpenDP上下文失败: {e}")
    
    return EnhancedDPQueryBuilder(context, config)


def quick_dp_query(
    data: Union[pl.LazyFrame, str],
    epsilon: float = 1.0,
    delta: Optional[float] = None,
    contributions: int = 1
) -> EnhancedDPQueryBuilder:
    """
    快速创建DP查询 - 使用默认配置的便捷函数
    
    Args:
        data: 数据源
        epsilon: 隐私预算
        delta: 近似DP参数（可选）
        contributions: 每个个体的最大贡献数
    
    Returns:
        EnhancedDPQueryBuilder: 查询构建器
    
    Example:
        ```python
        # 一行代码创建DP查询
        result = quick_dp_query("data.csv", epsilon=1.0).select(
            pl.col("age").mean()
        ).collect()
        ```
    """
    config = DPConfig(
        epsilon=epsilon,
        delta=delta,
        contributions=contributions,
        auto_fix=True,
        show_warnings=True
    )
    
    return enhanced_dp_context(data, config)


# 为了向后兼容，提供简化的别名
dp_query = quick_dp_query


def validate_dp_config(config: DPConfig) -> Dict[str, Any]:
    """
    验证并分析DP配置，返回分析结果
    
    Args:
        config: DP配置对象
    
    Returns:
        Dict: 配置分析结果
    """
    analysis = {
        "privacy_model": "Pure-DP" if config.delta is None else "Approximate-DP",
        "noise_distribution": "Laplace" if config.delta is None else "Gaussian",
        "privacy_strength": "Strong" if config.epsilon <= 1.0 else "Moderate" if config.epsilon <= 5.0 else "Weak",
        "recommendations": []
    }
    
    # 提供建议
    if config.epsilon > 10.0:
        analysis["recommendations"].append("epsilon值较大，隐私保护较弱，建议降低到1.0-5.0范围")
    
    if config.delta is not None and config.delta > 1e-5:
        analysis["recommendations"].append("delta值较大，建议设置为1e-7或更小")
    
    if config.contributions > 10:
        analysis["recommendations"].append("contributions值较大，可能需要更多噪声，确认每个个体确实有这么多贡献")
    
    return analysis


if __name__ == "__main__":
    # 简单的使用示例和测试
    print("DP Polars Enhanced - API模块")
    
    # 测试配置创建
    config = DPConfig(epsilon=1.0, delta=1e-7)
    analysis = validate_dp_config(config)
    
    print(f"隐私模型: {analysis['privacy_model']}")
    print(f"噪声分布: {analysis['noise_distribution']}")
    print(f"隐私强度: {analysis['privacy_strength']}")
    
    if analysis['recommendations']:
        print("建议:")
        for rec in analysis['recommendations']:
            print(f"  - {rec}")
