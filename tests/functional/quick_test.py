"""
快速测试最新的表达式转换器改进
"""

print("🧪 快速测试最新改进...")

import polars as pl
import opendp.prelude as dp
dp.enable_features("contrib")

# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import DPConfig, enhanced_dp_context
from expression_converter import DPExpressionConverter

# 创建测试数据
data = pl.DataFrame({
    "age": [25, 30, 35, 40, 45] * 20,
    "income": [30000, 45000, 55000, 65000, 75000] * 20,
    "score": [75.5, 85.2, 90.1, 82.7, 88.3] * 20,
}).lazy()

print(f"✅ 测试数据创建成功: {data.collect().shape}")

# 创建配置
config = DPConfig(
    epsilon=1.0,
    delta=1e-7,
    auto_bounds=True,
    auto_candidates=True,
    show_warnings=True
)

print("✅ 配置创建成功")

# 测试转换器
converter = DPExpressionConverter(config)

print("\n📊 测试各种表达式转换:")

test_expressions = [
    ("age.mean()", pl.col("age").mean()),
    ("income.sum()", pl.col("income").sum()),
    ("score.median()", pl.col("score").median()),
    ("len()", pl.len()),
]

for desc, expr in test_expressions:
    try:
        converted = converter.convert_expr(expr)
        print(f"✅ {desc} -> 转换成功")
        # 检查转换结果是否包含DP
        if '.dp.' in str(converted) or 'D:\\Anaconda' in str(converted):
            print(f"   ✓ 包含DP转换")
        else:
            print(f"   ⚠️ 可能缺少DP转换")
    except Exception as e:
        print(f"❌ {desc} -> 转换失败: {e}")

print(f"\n📈 转换统计: {converter.get_conversion_stats()}")

# 尝试创建一个简单的DP查询
print("\n🚀 测试DP查询创建:")
try:
    dp_query = enhanced_dp_context(data, config)
    print("✅ DP查询构建器创建成功")
    
    # 尝试预览隐私成本
    try:
        # 先只测试最简单的查询
        preview = dp_query.select(pl.len()).preview_privacy_cost()
        print("✅ 隐私成本预览成功")
        print(preview)
    except Exception as e:
        print(f"⚠️ 隐私成本预览失败: {e}")
        
except Exception as e:
    print(f"❌ DP查询构建器创建失败: {e}")

print("\n🎉 快速测试完成")
