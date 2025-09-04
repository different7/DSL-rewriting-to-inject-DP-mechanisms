"""
测试新增的metadata_analyzer和auto_fixer模块
"""

import polars as pl
import opendp.prelude as dp
from metadata_analyzer import MetadataAnalyzer, ColumnType, SemanticCategory
from auto_fixer import AutoFixer, FixType

# 启用OpenDP特性
dp.enable_features("contrib")

def test_metadata_analyzer():
    """测试元数据分析器"""
    print("🔍 测试元数据分析器...")
    
    # 创建测试数据
    df = pl.DataFrame({
        'age': [25, 30, 35, 40, 45, None] * 20,
        'income': [30000, 40000, 50000, 60000, 70000, None] * 20,
        'score': [85, 90, 78, 92, 88, None] * 20,
        'rating': [4, 5, 3, 4, 5, None] * 20,
        'name': ['Alice', 'Bob', 'Charlie', 'David', 'Eve', None] * 20
    })
    
    analyzer = MetadataAnalyzer()
    
    print(f"✅ 测试数据: {df.shape}")
    
    # 分析整个DataFrame
    metadata = analyzer.analyze_dataframe(df)
    
    print(f"\n📊 分析结果:")
    for column, meta in metadata.items():
        print(f"  📈 {column}:")
        print(f"     类型: {meta.column_type.value}")
        print(f"     语义: {meta.semantic_category.value} (置信度: {meta.semantic_confidence:.2f})")
        if meta.suggested_bounds:
            print(f"     建议边界: {meta.suggested_bounds}")
        if meta.suggested_fill_value is not None:
            print(f"     建议填充值: {meta.suggested_fill_value}")
        print(f"     null比例: {meta.null_percentage:.2%}")
        print()
    
    # 测试快速建议功能
    print("🎯 快速建议测试:")
    for column in ['age', 'income', 'unknown_column']:
        suggestions = analyzer.get_column_suggestions(column)
        print(f"  {column}: {suggestions}")
    
    print("✅ 元数据分析器测试完成\n")
    return metadata

def test_auto_fixer():
    """测试自动修复器"""
    print("🔧 测试自动修复器...")
    
    # 创建测试数据
    df = pl.DataFrame({
        'age': [25, 30, 35, 40, 45] * 20,
        'income': [30000, 40000, 50000, 60000, 70000] * 20
    })
    
    analyzer = MetadataAnalyzer()
    metadata = analyzer.analyze_dataframe(df)
    
    fixer = AutoFixer(metadata_analyzer=analyzer)
    
    print(f"✅ 测试数据: {df.shape}")
    
    # 测试表达式安全性检查
    test_expressions = [
        pl.col('age').mean(),  # 缺少null处理
        pl.col('income').sum(),  # 缺少类型转换
        pl.col('age').median(),  # 缺少candidates
    ]
    
    print("\n🔍 安全性检查:")
    for i, expr in enumerate(test_expressions, 1):
        issues = fixer.check_expression_safety(expr, metadata)
        print(f"  表达式 {i} ({expr}): {len(issues)} 个问题")
        for issue in issues:
            print(f"    ⚠️  {issue}")
    
    # 测试修复建议
    print("\n💡 改进建议:")
    for i, expr in enumerate(test_expressions, 1):
        suggestions = fixer.suggest_improvements(expr, metadata)
        print(f"  表达式 {i}: {len(suggestions)} 个建议")
        for suggestion in suggestions:
            print(f"    💡 {suggestion}")
    
    # 测试自动修复（模拟）
    print("\n🛠️  自动修复测试:")
    for i, expr in enumerate(test_expressions, 1):
        try:
            fixed_expr, fixes = fixer.analyze_and_fix_expression(expr, metadata)
            print(f"  表达式 {i}: 应用了 {len(fixes)} 个修复")
            for fix in fixes:
                print(f"    🔧 {fix.fix_type.value}: {fix.description}")
        except Exception as e:
            print(f"  表达式 {i}: 修复时出错: {e}")
    
    # 获取修复统计
    summary = fixer.get_fix_summary()
    print(f"\n📈 修复统计: {summary}")
    
    print("✅ 自动修复器测试完成\n")

def test_integration():
    """测试集成功能"""
    print("🔗 测试模块集成...")
    
    # 创建测试数据
    df = pl.DataFrame({
        'employee_age': [25, 30, 35, 40, 45] * 10,
        'annual_salary': [30000, 40000, 50000, 60000, 70000] * 10,
        'performance_score': [85, 90, 78, 92, 88] * 10
    })
    
    # 创建分析器和修复器
    analyzer = MetadataAnalyzer()
    fixer = AutoFixer(metadata_analyzer=analyzer)
    
    print(f"✅ 测试数据: {df.shape}")
    
    # 分析元数据
    metadata = analyzer.analyze_dataframe(df)
    
    print("\n🎯 智能识别结果:")
    for column, meta in metadata.items():
        print(f"  {column}: {meta.semantic_category.value} "
              f"(置信度: {meta.semantic_confidence:.2f})")
        if meta.suggested_bounds:
            print(f"    建议边界: {meta.suggested_bounds}")
    
    # 创建有问题的表达式
    problematic_exprs = [
        pl.col('employee_age').mean(),
        pl.col('annual_salary').sum(),
        pl.col('performance_score').median()
    ]
    
    print("\n🔧 智能修复演示:")
    for i, expr in enumerate(problematic_exprs, 1):
        print(f"\n  表达式 {i}: {expr}")
        
        # 安全性检查
        issues = fixer.check_expression_safety(expr, metadata)
        print(f"    发现问题: {len(issues)}")
        
        # 自动修复
        try:
            fixed_expr, fixes = fixer.analyze_and_fix_expression(expr, metadata)
            print(f"    应用修复: {len(fixes)}")
            for fix in fixes:
                print(f"      - {fix.description}")
        except Exception as e:
            print(f"    修复失败: {e}")
    
    print("\n✅ 集成测试完成")

def main():
    """主测试函数"""
    print("🚀 DP Polars Enhanced - 新模块测试")
    print("=" * 50)
    
    try:
        # 测试元数据分析器
        metadata = test_metadata_analyzer()
        
        # 测试自动修复器
        test_auto_fixer()
        
        # 测试集成功能
        test_integration()
        
        print("\n🎉 所有测试完成!")
        print("📦 新模块 metadata_analyzer 和 auto_fixer 已成功集成")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
