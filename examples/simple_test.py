"""
简单测试 - 验证基础模块导入
"""

print("🧪 开始测试模块导入...")

# 测试Polars
try:
    import polars as pl
    print("✅ Polars导入成功")
except ImportError:
    print("❌ Polars未安装")

# 测试OpenDP
try:
    import opendp.prelude as dp
    dp.enable_features("contrib")
    print("✅ OpenDP导入成功")
except ImportError:
    print("❌ OpenDP未安装")

# 测试我们的API模块
try:
    import sys
    import os
    # 添加父目录到Python路径
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, parent_dir)
    
    # 直接导入模块文件
    from api import DPConfig
    print("✅ API模块导入成功")
    
    # 测试配置创建
    config = DPConfig(epsilon=1.0)
    print(f"✅ 配置创建成功: epsilon={config.epsilon}")
    
except Exception as e:
    print(f"❌ API模块导入失败: {e}")

print("🎉 基础测试完成")
