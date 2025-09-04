"""
详细调试转换过程
"""

print("🔬 详细调试转换过程...")

import polars as pl
import opendp.prelude as dp
dp.enable_features("contrib")

# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from expression_converter import DPExpressionConverter
from api import DPConfig

# 创建配置和转换器
config = DPConfig(epsilon=1.0, auto_bounds=True, auto_candidates=True)
converter = DPExpressionConverter(config)

# 测试mean表达式转换的每一步
print("\n🔍 逐步调试mean转换:")

expr = pl.col("age").mean()
print(f"1. 原始表达式: {expr}")

# 检查表达式分析
expr_type = converter._analyze_expression(expr)
print(f"2. 分析结果: {expr_type}")

# 检查转换规则
if expr_type in converter.conversion_rules:
    print(f"3. ✅ 找到转换规则: {expr_type}")
    
    # 准备上下文
    context = {"column_name": "age", "column_type": "Int64"}
    print(f"4. 上下文: {context}")
    
    try:
        # 直接调用转换方法
        converted = converter._convert_mean(expr, context)
        print(f"5. 转换结果: {converted}")
        print(f"6. 转换类型: {type(converted)}")
        
        # 检查是否包含.dp
        expr_str = str(converted)
        print(f"7. 表达式字符串: {expr_str}")
        
        if '.dp.' in expr_str:
            print("8. ✅ 成功包含.dp转换")
        else:
            print("8. ❌ 仍然缺少.dp转换")
            
    except Exception as e:
        print(f"5. ❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()
else:
    print(f"3. ❌ 未找到转换规则: {expr_type}")

# 测试简单的DP表达式构造
print("\n🧪 测试直接DP表达式构造:")
try:
    # 尝试直接构造正确的表达式
    direct_expr = pl.col("age").fill_null(0).dp.mean(bounds=(0, 120))
    print(f"直接构造成功: {direct_expr}")
    print(f"类型: {type(direct_expr)}")
    
    # 检查字符串表示
    direct_str = str(direct_expr)
    print(f"字符串: {direct_str}")
    
    if '.dp.' in direct_str:
        print("✅ 直接构造包含.dp")
    else:
        print("❌ 直接构造也缺少.dp？")
        
except Exception as e:
    print(f"❌ 直接构造失败: {e}")

print("\n💡 诊断结论:")
print("- 检查我们的转换器是否正确调用了.dp.mean()")
print("- 检查OpenDP的表达式是否有特殊的字符串表示")
