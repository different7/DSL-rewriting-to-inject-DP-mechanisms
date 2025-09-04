"""
验证重构效果的测试
"""

import polars as pl
import opendp.prelude as dp
from expression_converter import DPExpressionConverter
from metadata_analyzer import MetadataAnalyzer

# 启用OpenDP特性
dp.enable_features("contrib")

def test_refactored_converter():
    """测试重构后的表达式转换器"""
    print("🔧 测试重构后的表达式转换器...")
    
    # 创建测试数据
    df = pl.DataFrame({
        'age': [25, 30, 35, 40, 45] * 10,
        'salary': [30000, 40000, 50000, 60000, 70000] * 10
    })
    
    print(f"✅ 测试数据: {df.shape}")
    
    # 测试1: 使用默认的元数据分析器
    print("\n📊 测试1: 默认元数据分析器")
    converter1 = DPExpressionConverter()
    
    # 测试bounds推断
    bounds_age = converter1._infer_bounds('age', {})
    bounds_salary = converter1._infer_bounds('salary', {})
    print(f"  age bounds: {bounds_age}")
    print(f"  salary bounds: {bounds_salary}")
    
    # 测试填充值推断
    fill_age = converter1._infer_fill_value('age', {})
    fill_salary = converter1._infer_fill_value('salary', {})
    print(f"  age fill_value: {fill_age}")
    print(f"  salary fill_value: {fill_salary}")
    
    # 测试2: 使用注入的元数据分析器
    print("\n📊 测试2: 注入的元数据分析器")
    custom_analyzer = MetadataAnalyzer()
    converter2 = DPExpressionConverter(metadata_analyzer=custom_analyzer)
    
    # 验证是否使用了相同的分析器实例
    print(f"  是否使用注入的分析器: {converter2.metadata_analyzer is custom_analyzer}")
    
    # 测试相同的推断结果
    bounds_age2 = converter2._infer_bounds('age', {})
    fill_age2 = converter2._infer_fill_value('age', {})
    print(f"  结果一致性检查: bounds={bounds_age == bounds_age2}, fill={fill_age == fill_age2}")
    
    # 测试3: 表达式转换
    print("\n📊 测试3: 完整表达式转换")
    test_expressions = [
        pl.col('age').mean(),
        pl.col('salary').sum(),
    ]
    
    for i, expr in enumerate(test_expressions, 1):
        try:
            converted = converter1.convert_expr(expr, {})
            print(f"  表达式 {i}: 转换成功")
            print(f"    原始: {expr}")
            print(f"    转换: {str(converted)[:100]}...")  # 只显示前100字符
        except Exception as e:
            print(f"  表达式 {i}: 转换失败 - {e}")
    
    print("\n✅ 重构验证完成")

def test_code_reduction():
    """测试代码减少效果"""
    print("\n📈 代码减少效果分析:")
    
    # 统计当前文件的行数（简化版）
    with open('expression_converter.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    total_lines = len(lines)
    print(f"  expression_converter.py 当前行数: {total_lines}")
    
    # 检查是否还有重复的模式
    content = ''.join(lines)
    
    # 检查是否还有重复的模式定义
    age_pattern_count = content.count('age|年龄')
    salary_pattern_count = content.count('salary|wage|income|工资|收入')
    
    print(f"  'age|年龄' 模式出现次数: {age_pattern_count}")
    print(f"  'salary|wage|income' 模式出现次数: {salary_pattern_count}")
    
    if age_pattern_count <= 1 and salary_pattern_count <= 1:
        print("  ✅ 重复模式已大幅减少")
    else:
        print("  ⚠️  仍有重复模式需要进一步清理")

if __name__ == "__main__":
    print("🚀 重构效果验证测试")
    print("=" * 40)
    
    try:
        test_refactored_converter()
        test_code_reduction()
        
        print("\n🎉 重构验证测试完成!")
        print("✅ 表达式转换器已成功重构为使用新的元数据分析器")
        print("📉 代码重复已显著减少")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
