"""
测试表达式转换器的功能
"""

print("🧪 测试表达式转换器...")

# 导入依赖
try:
    import polars as pl
    import opendp.prelude as dp
    dp.enable_features("contrib")
    print("✅ 基础依赖导入成功")
except ImportError as e:
    print(f"❌ 依赖导入失败: {e}")
    exit(1)

# 导入我们的模块
try:
# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from api import DPConfig
    from expression_converter import DPExpressionConverter
    print("✅ 模块导入成功")
except ImportError as e:
    print(f"❌ 模块导入失败: {e}")
    exit(1)

# 创建测试配置
config = DPConfig(
    epsilon=1.0,
    delta=1e-7,
    auto_fix=True,
    auto_candidates=True,
    show_warnings=True
)

# 创建转换器
converter = DPExpressionConverter(config)
print("✅ 转换器创建成功")

# 测试基础表达式转换
test_expressions = [
    ("pl.len()", pl.len()),
    ("pl.col('age').mean()", pl.col("age").mean()),
    ("pl.col('income').sum()", pl.col("income").sum()),
]

print("\n📊 测试表达式转换:")
for desc, expr in test_expressions:
    try:
        converted = converter.convert_expr(expr)
        print(f"✅ {desc} -> 转换成功")
        print(f"   原始: {expr}")
        print(f"   转换: {converted}")
    except Exception as e:
        print(f"❌ {desc} -> 转换失败: {e}")

# 测试median转换（需要candidates）
print("\n🎯 测试median转换:")
try:
    median_expr = pl.col("income").median()
    context = {"median_candidates": list(range(0, 100000, 1000))}
    converted = converter.convert_expr(median_expr, context)
    print("✅ median转换成功")
    print(f"   转换结果: {converted}")
except Exception as e:
    print(f"❌ median转换失败: {e}")

# 测试自动candidates生成
print("\n🤖 测试自动candidates生成:")
try:
    median_expr = pl.col("score").median()
    context = {"column_type": "Float64", "bounds": (0.0, 100.0)}
    converted = converter.convert_expr(median_expr, context)
    print("✅ 自动candidates生成成功")
except Exception as e:
    print(f"❌ 自动candidates生成失败: {e}")

# 显示转换统计
stats = converter.get_conversion_stats()
print(f"\n📈 转换统计:")
print(f"   缓存大小: {stats['cache_size']}")
print(f"   支持的操作: {len(stats['supported_operations'])}")
print(f"   安全检查数量: {stats['safety_checks_count']}")

print("\n🎉 表达式转换器测试完成")
