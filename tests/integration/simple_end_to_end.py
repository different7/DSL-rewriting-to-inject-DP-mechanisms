"""
简化的端到端测试
"""

print("🚀 简化端到端测试...")

import polars as pl
import opendp.prelude as dp
dp.enable_features("contrib")

# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import DPConfig, enhanced_dp_context

# 创建简单数据
data = pl.DataFrame({
    "age": [25, 30, 35, 40, 45] * 20,
    "income": [30000, 45000, 55000, 65000, 75000] * 20,
}).lazy()

print(f"✅ 数据: {data.collect().shape}")

# 创建配置
config = DPConfig(epsilon=2.0, delta=1e-7)  # 放宽隐私预算
print("✅ 配置创建")

# 测试基础查询
print("\n📊 测试基础查询...")
try:
    dp_query = enhanced_dp_context(data, config)
    
    # 只测试最简单的统计
    result = dp_query.select(
        pl.len(),  # 基础计数
        pl.col("age").mean(),  # 均值
    ).collect()
    
    print("✅ 基础查询成功!")
    print(result)
    
except Exception as e:
    print(f"❌ 基础查询失败: {e}")

# 测试单独的聚合
print("\n📈 测试单独聚合...")
try:
    dp_query2 = enhanced_dp_context(data, config, split_evenly_over=3)
    
    # 测试sum
    result_sum = dp_query2.select(pl.col("income").sum()).collect()
    print("✅ sum查询成功")
    print(result_sum)
    
except Exception as e:
    print(f"❌ sum查询失败: {e}")

print("\n🎉 简化测试完成")
