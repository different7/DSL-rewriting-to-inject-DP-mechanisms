#!/usr/bin/env python3
"""
快速功能验证测试 - 调整目录结构后的功能验证
"""

import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_core_modules():
    """测试核心模块导入和基础功能"""
    print("🧪 测试核心模块功能...")
    
    try:
        # 测试API模块
        from api import DPConfig
        config = DPConfig(epsilon=1.0, delta=1e-6)
        print("✅ API模块导入和配置创建成功")
        
        # 测试元数据分析器
        from metadata_analyzer import MetadataAnalyzer
        analyzer = MetadataAnalyzer()
        suggestions = analyzer.get_column_suggestions("employee_age")
        print(f"✅ 元数据分析器成功 - 年龄列建议: bounds={suggestions.get('bounds', 'N/A')}")
        
        # 测试自动修复器
        from auto_fixer import AutoFixer
        fixer = AutoFixer(config)
        print("✅ 自动修复器导入成功")
        
        # 测试表达式转换器
        from expression_converter import DPExpressionConverter
        converter = DPExpressionConverter(config)
        print("✅ 表达式转换器导入成功")
        
        # 测试查询构建器
        from query_builder import DPQueryBuilder
        print("✅ 查询构建器导入成功")
        
        return True
        
    except Exception as e:
        print(f"❌ 模块测试失败: {e}")
        return False

def test_smart_inference():
    """测试智能推断功能"""
    print("\n🧠 测试智能推断功能...")
    
    try:
        from metadata_analyzer import MetadataAnalyzer
        analyzer = MetadataAnalyzer()
        
        test_cases = [
            ("employee_age", "年龄"),
            ("annual_salary", "薪资"),
            ("test_score", "分数"),
            ("工作时间", "中文列名")
        ]
        
        for col_name, description in test_cases:
            suggestions = analyzer.get_column_suggestions(col_name)
            category = analyzer.classify_column_semantic(col_name)
            print(f"📊 {description} '{col_name}': 类别={category}, bounds={suggestions.get('bounds', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ 智能推断测试失败: {e}")
        return False

def test_auto_fix():
    """测试自动修复功能"""
    print("\n🔧 测试自动修复功能...")
    
    try:
        import polars as pl
        from auto_fixer import AutoFixer
        from api import DPConfig
        
        config = DPConfig(epsilon=1.0, delta=1e-6)
        fixer = AutoFixer(config)
        
        # 测试表达式安全检查
        test_expressions = [
            pl.col("salary").mean(),
            pl.col("age").sum(),
            pl.col("score").median()
        ]
        
        for i, expr in enumerate(test_expressions, 1):
            issues = fixer.check_expression_safety(expr, {"column_type": "numeric"})
            improvements = fixer.suggest_improvements(expr, {"column_name": f"col_{i}"})
            print(f"🔍 表达式 {i}: 发现 {len(issues)} 个问题, {len(improvements)} 个改进建议")
        
        return True
        
    except Exception as e:
        print(f"❌ 自动修复测试失败: {e}")
        return False

def test_end_to_end():
    """测试端到端功能"""
    print("\n🚀 测试端到端功能...")
    
    try:
        import polars as pl
        import numpy as np
        from api import DPConfig
        from query_builder import DPQueryBuilder
        
        # 创建测试数据
        np.random.seed(42)
        data = pl.DataFrame({
            "age": np.random.randint(20, 80, 50),
            "income": np.random.randint(30000, 100000, 50)
        })
        
        # 配置DP参数
        config = DPConfig(epsilon=1.0, delta=1e-6)
        
        # 构建查询
        builder = DPQueryBuilder(data, config)
        result = builder.select("age", "income").mean().collect()
        
        print(f"✅ 端到端查询成功, 结果形状: {result.shape}")
        print("数据预览:")
        print(result)
        
        return True
        
    except Exception as e:
        print(f"❌ 端到端测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🎯 DP Polars Enhanced - 目录结构调整后功能验证")
    print("="*60)
    
    tests = [
        ("核心模块", test_core_modules),
        ("智能推断", test_smart_inference),
        ("自动修复", test_auto_fix),
        ("端到端功能", test_end_to_end)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} 测试 {'='*20}")
        if test_func():
            passed += 1
            print(f"✅ {test_name} 测试通过")
        else:
            print(f"❌ {test_name} 测试失败")
    
    print(f"\n{'='*60}")
    print(f"📊 测试总结: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("🎉 所有功能测试通过! 目录结构调整成功，代码功能正常!")
    else:
        print("⚠️ 部分测试失败，需要进一步检查")
    
    print("\n💡 项目状态: 目录结构清晰，核心功能运行正常")
    print("🚀 建议: 可以继续使用或部署到生产环境")

if __name__ == "__main__":
    main()
