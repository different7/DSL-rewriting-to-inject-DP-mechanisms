"""
独立的API测试 - 直接在dp_polars_enhanced目录中运行
"""

print("🧪 测试独立API...")

# 测试基础依赖
try:
    import polars as pl
    import opendp.prelude as dp
    dp.enable_features("contrib")
    print("✅ 基础依赖 (Polars + OpenDP) 成功")
except ImportError as e:
    print(f"❌ 基础依赖失败: {e}")
    exit(1)

# 导入API模块 (从父目录)
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from api import DPConfig, enhanced_dp_context, validate_dp_config
    print("✅ API模块导入成功")
except ImportError as e:
    print(f"❌ API模块导入失败: {e}")
    exit(1)

# 测试配置创建
try:
    config = DPConfig(epsilon=1.0, delta=1e-7)
    print(f"✅ 配置创建成功: epsilon={config.epsilon}, delta={config.delta}")
    
    # 测试配置验证
    analysis = validate_dp_config(config)
    print(f"✅ 配置分析成功: {analysis['privacy_model']}, {analysis['noise_distribution']}")
    
except Exception as e:
    print(f"❌ 配置测试失败: {e}")

# 测试数据创建
try:
    data = pl.DataFrame({
        "age": [25, 30, 35] * 10,
        "income": [30000, 45000, 55000] * 10
    }).lazy()
    print("✅ 测试数据创建成功")
except Exception as e:
    print(f"❌ 数据创建失败: {e}")

print("🎉 独立API测试完成")
