"""
快速测试警告控制
"""

import polars as pl
import opendp.prelude as dp
import warnings
from api import DPConfig, enhanced_dp_context

# 确保启用contrib特性
dp.enable_features("contrib")

# 创建测试数据
df = pl.DataFrame({
    'age': [25, 30, 35, 40, 45] * 20,
    'income': [30000, 40000, 50000, 60000, 70000] * 20
}).lazy()

print(f"数据类型: {type(df)}")
print(f"是否为LazyFrame: {isinstance(df, pl.LazyFrame)}")

# 测试1: 显示警告
print("\n测试1: show_warnings=True")
config1 = DPConfig(epsilon=1.0, show_warnings=True)

with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    result1 = enhanced_dp_context(df, config1).select([
        pl.len(),
        pl.col('age').mean()
    ]).collect()
    print(f"结果: {result1.shape}")
    print(f"警告数量: {len(w)}")
    for warning in w[:3]:  # 只显示前3个
        print(f"  - {warning.message}")

# 测试2: 不显示警告  
print("\n测试2: show_warnings=False")
config2 = DPConfig(epsilon=1.0, show_warnings=False)

with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    result2 = enhanced_dp_context(df, config2).select([
        pl.len(),
        pl.col('age').mean()
    ]).collect()
    print(f"结果: {result2.shape}")
    print(f"警告数量: {len(w)}")
    for warning in w[:3]:  # 只显示前3个
        print(f"  - {warning.message}")

print("\n✅ 测试完成")
