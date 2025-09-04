#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
展示DP Polars Enhanced的简单性
通过DP Polars Enhanced在Polars中使用差分隐私有多简单
"""

import polars as pl
import sys
import os

# 添加父目录到路径以导入我们的包
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api import quick_dp_query, DPConfig

def demo_simplicity():
    """演示DP Polars Enhanced的简单性"""
    print("=" * 80)
    print("通过DP Polars Enhanced在Polars中使用差分隐私有多简单？")
    print("How Simple is it to Use DP in Polars with DP Polars Enhanced?")
    print("=" * 80)
    
    # 1. 创建示例数据
    print("\n1. 创建示例数据 (Sample Data)")
    df = pl.DataFrame({
        "age": [25, 30, 35, 40, 45, 50, 55, 60],
        "income": [50000, 60000, 70000, 80000, 90000, 100000, 110000, 120000],
        "score": [85, 90, 88, 92, 87, 95, 89, 94]
    })
    print("原始数据:")
    print(df)
    
    # 2. 传统OpenDP方式的复杂性
    print("\n" + "="*70)
    print("传统OpenDP方式 (Traditional OpenDP Way)")
    print("="*70)
    print("需要理解的概念:")
    print("- OpenDP的measurement和transformation链")
    print("- 手动计算敏感度 (sensitivity)")
    print("- 复杂的类型转换和边界设置")
    print("- 手动处理噪声分布选择")
    print("- 隐私预算的精确管理")
    print("- 错误处理和调试")
    print("\n代码复杂度: 20-50行代码，需要专业知识")
    
    # 3. DP Polars Enhanced - 简单到极致！
    print("\n" + "="*70)
    print("DP Polars Enhanced方式 - 简单到只需2行代码！")
    print("="*70)
    
    print("\n最简单的DP查询:")
    print("```python")
    print("# 第1行: 创建DP查询器")
    print("dp_query = quick_dp_query(df, epsilon=1.0)")
    print("")
    print("# 第2行: 执行查询（自动DP处理）")
    print("result = dp_query.select(pl.col('age').mean()).collect()")
    print("```")
    
    print("\n✨ 就这么简单！只需要2行代码！")
    
    # 4. 实际演示
    print("\n" + "="*50)
    print("🚀 实际演示 (Live Demo)")
    print("="*50)
    
    try:
        print("\n第1步: 创建DP查询器...")
        dp_query = quick_dp_query(df, epsilon=1.0)
        print("✅ 成功！自动完成所有复杂配置")
        
        print("\n第2步: 执行DP查询...")
        
        # 平均年龄
        result_age = dp_query.select(pl.col('age').mean()).collect()
        dp_mean_age = result_age[0, 0]
        
        # 收入总和
        result_income = quick_dp_query(df, epsilon=1.0).select(pl.col('income').sum()).collect()
        dp_sum_income = result_income[0, 0]
        
        # 记录数量
        result_count = quick_dp_query(df, epsilon=1.0).select(pl.len()).collect()
        dp_count = result_count[0, 0]
        
        print("✅ 查询成功完成！")
        print(f"\n📊 结果:")
        print(f"   DP平均年龄: {dp_mean_age:.2f}")
        print(f"   DP收入总和: {dp_sum_income:.2f}")
        print(f"   DP记录数量: {dp_count:.0f}")
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        print("这通常意味着需要安装OpenDP或调整环境配置")
    
    # 5. 批量查询同样简单
    print("\n" + "="*50)
    print("🔥 批量查询同样简单")
    print("="*50)
    
    print("批量查询代码:")
    print("```python")
    print("dp_multi = quick_dp_query(df, epsilon=2.0)")
    print("result = dp_multi.select([")
    print("    pl.col('age').mean(),")
    print("    pl.col('income').sum(),") 
    print("    pl.col('score').max()")
    print("]).collect()")
    print("```")
    
    try:
        print("\n执行批量查询...")
        dp_multi = quick_dp_query(df, epsilon=2.0)
        results = dp_multi.select([
            pl.col('age').mean(),
            pl.col('income').sum(),
            pl.col('score').max()
        ]).collect()
        
        print("✅ 批量查询成功！")
        print(f"\n📊 批量结果:")
        query_names = ["平均年龄", "收入总和", "最高分数"]
        for i, name in enumerate(query_names):
            print(f"   {name}: {results[0, i]:.2f}")
            
    except Exception as e:
        print(f"❌ 批量查询错误: {e}")
    
    # 6. 总结优势
    print("\n" + "="*80)
    print("🎯 DP Polars Enhanced 让DP变得多简单？")
    print("="*80)
    
    comparison = [
        ("代码行数", "传统OpenDP: 20-50行", "DP Polars Enhanced: 2-3行", "减少90%+"),
        ("学习成本", "需要深入理解DP理论", "使用熟悉的Polars语法", "零额外学习"),
        ("配置复杂度", "手动设置10+参数", "只需设置epsilon", "一键配置"),
        ("错误处理", "需要专业调试技能", "自动修复常见问题", "智能处理"),
        ("查询类型", "需要分别实现每种查询", "支持所有Polars表达式", "无限可能"),
    ]
    
    print(f"{'对比项':<12} {'传统方式':<20} {'DP Enhanced':<20} {'改进':<12}")
    print("-" * 80)
    for item, traditional, enhanced, improvement in comparison:
        print(f"{item:<12} {traditional:<20} {enhanced:<20} {improvement:<12}")
    
    print(f"\n🎉 核心价值:")
    print("   • 从专家级工具 → 普通开发者友好")
    print("   • 从复杂配置 → 一键完成")
    print("   • 从学习曲线陡峭 → 零门槛使用")
    print("   • 从易出错 → 自动优化")
    
    print(f"\n🚀 结论: DP Polars Enhanced实现了差分隐私的民主化！")
    print("   任何熟悉Polars的开发者都能在2分钟内开始使用差分隐私！")

if __name__ == "__main__":
    demo_simplicity()
