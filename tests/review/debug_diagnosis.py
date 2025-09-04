"""
诊断端到端测试问题
"""

print("🔍 诊断端到端测试问题...")

import polars as pl
import opendp.prelude as dp
dp.enable_features("contrib")

# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import DPConfig, enhanced_dp_context

# 创建简单测试数据
data = pl.DataFrame({
    "age": [25, 30, 35] * 10,
    "income": [30000, 45000, 55000] * 10
}).lazy()

print(f"✅ 测试数据: {data.collect().shape}")

# 创建配置
config = DPConfig(epsilon=1.0, delta=1e-7)
print("✅ 配置创建成功")

# 测试步骤1：创建DP上下文
print("\n🔬 步骤1：创建DP上下文")
try:
    dp_query = enhanced_dp_context(data, config)
    print("✅ DP上下文创建成功")
except Exception as e:
    print(f"❌ DP上下文创建失败: {e}")
    exit(1)

# 测试步骤2：最简单的查询
print("\n🔬 步骤2：测试最简单的查询")
try:
    result = dp_query.select(pl.len()).preview_privacy_cost()
    print("✅ len()查询预览成功")
    print(result)
except Exception as e:
    print(f"❌ len()查询预览失败: {e}")

# 测试步骤3：尝试执行查询
print("\n🔬 步骤3：尝试执行查询")
try:
    result = dp_query.select(pl.len()).collect()
    print("✅ len()查询执行成功")
    print(result)
except Exception as e:
    print(f"❌ len()查询执行失败: {e}")

# 测试步骤4：测试基础聚合
print("\n🔬 步骤4：测试基础聚合")
try:
    dp_query2 = enhanced_dp_context(data, config)  # 新的查询
    result = dp_query2.select(
        pl.col("age").mean()
    ).preview_privacy_cost()
    print("✅ mean()查询预览成功")
    print(result)
except Exception as e:
    print(f"❌ mean()查询预览失败: {e}")

print("\n🎯 诊断完成")
