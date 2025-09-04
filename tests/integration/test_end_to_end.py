"""
端到端测试 - 完整的DP查询流程

这个测试展示了从数据加载到DP查询执行的完整流程
"""

print("🚀 端到端DP查询测试")
print("=" * 50)

# 导入依赖
try:
    import polars as pl
    import opendp.prelude as dp
    dp.enable_features("contrib")
    print("✅ OpenDP + Polars 导入成功")
except ImportError as e:
    print(f"❌ 依赖导入失败: {e}")
    exit(1)

# 导入我们的API
try:
# 添加父目录到路径以便导入主模块
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from api import DPConfig, enhanced_dp_context, validate_dp_config
    print("✅ DP Polars Enhanced API 导入成功")
except ImportError as e:
    print(f"❌ API导入失败: {e}")
    exit(1)

def create_test_data():
    """创建测试数据集"""
    print("\n📊 创建测试数据...")
    
    # 创建一个较大的测试数据集
    import random
    random.seed(42)
    
    n_samples = 500
    
    data = pl.DataFrame({
        "age": [random.randint(18, 80) for _ in range(n_samples)],
        "income": [random.randint(20000, 150000) for _ in range(n_samples)],
        "score": [random.uniform(60.0, 100.0) for _ in range(n_samples)],
        "category": [random.choice(["A", "B", "C", "D"]) for _ in range(n_samples)],
        "education_years": [random.randint(8, 20) for _ in range(n_samples)]
    })
    
    print(f"数据形状: {data.shape}")
    print("数据预览:")
    print(data.head())
    
    return data.lazy()

def test_dp_configuration():
    """测试DP配置"""
    print("\n⚙️  测试DP配置...")
    
    # 创建配置
    config = DPConfig(
        epsilon=1.0,
        delta=1e-7,
        contributions=1,
        auto_fix=True,
        auto_bounds=True,
        auto_candidates=True,
        show_warnings=True
    )
    
    # 分析配置
    analysis = validate_dp_config(config)
    print(f"隐私模型: {analysis['privacy_model']}")
    print(f"噪声分布: {analysis['noise_distribution']}")
    print(f"隐私强度: {analysis['privacy_strength']}")
    
    if analysis['recommendations']:
        print("建议:")
        for rec in analysis['recommendations']:
            print(f"  - {rec}")
    
    return config

def test_basic_statistics(data, config):
    """测试基础统计查询"""
    print("\n📈 测试基础统计查询...")
    
    # 创建DP查询构建器
    dp_query = enhanced_dp_context(data, config)
    
    try:
        # 预览隐私成本
        print("📋 预览隐私成本:")
        preview = dp_query.select(
            pl.len(),
            pl.col("age").mean(),
            pl.col("income").sum()
        ).preview_privacy_cost()
        print(preview)
        
        print("\n🎯 执行基础统计查询:")
        result = dp_query.select(
            pl.len().alias("总人数"),
            pl.col("age").mean().alias("平均年龄"),
            pl.col("income").sum().alias("总收入"),
            pl.col("score").median().alias("中位数分数")
        ).collect()
        
        print("查询结果:")
        print(result)
        return True
        
    except Exception as e:
        print(f"❌ 基础统计查询失败: {e}")
        return False

def test_group_by_analysis(data, config):
    """测试分组分析"""
    print("\n👥 测试分组分析...")
    
    dp_query = enhanced_dp_context(data, config, split_evenly_over=2)  # 分配给2个查询
    
    try:
        # 分组统计
        print("执行分组查询:")
        result = dp_query.group_by("category").agg(
            pl.len().alias("人数"),
            pl.col("age").mean().alias("平均年龄"),
            pl.col("income").mean().alias("平均收入")
        ).collect()
        
        print("分组分析结果:")
        print(result)
        return True
        
    except Exception as e:
        print(f"❌ 分组分析失败: {e}")
        return False

def test_advanced_features(data, config):
    """测试高级功能"""
    print("\n🔬 测试高级功能...")
    
    try:
        # 测试自动bounds和candidates生成
        config_advanced = DPConfig(
            epsilon=2.0,  # 更大的epsilon用于测试
            delta=1e-6,
            auto_fix=True,
            auto_bounds=True,
            auto_candidates=True,
            show_warnings=True
        )
        
        dp_query = enhanced_dp_context(data, config_advanced)
        
        # 复杂查询
        result = dp_query.select(
            pl.col("age").median().alias("年龄中位数"),
            pl.col("education_years").mean().alias("平均教育年限"),
            pl.col("score").sum().alias("总分数")
        ).collect()
        
        print("高级查询结果:")
        print(result)
        
        # 显示查询统计
        stats = dp_query.get_stats()
        print(f"\n📊 查询统计:")
        print(f"  操作数量: {stats['operations_count']}")
        print(f"  自动修复: {stats['auto_fixes_count']}")
        print(f"  转换统计: {stats['conversion_stats']}")
        
        return True
        
    except Exception as e:
        print(f"❌ 高级功能测试失败: {e}")
        return False

def main():
    """主测试函数"""
    try:
        # 创建测试数据
        data = create_test_data()
        
        # 测试配置
        config = test_dp_configuration()
        
        # 执行测试序列
        tests = [
            ("基础统计", lambda: test_basic_statistics(data, config)),
            ("分组分析", lambda: test_group_by_analysis(data, config)),
            ("高级功能", lambda: test_advanced_features(data, config))
        ]
        
        results = []
        for test_name, test_func in tests:
            print(f"\n{'='*20} {test_name} {'='*20}")
            try:
                result = test_func()
                results.append((test_name, result))
                status = "✅ 通过" if result else "❌ 失败"
                print(f"{status}: {test_name}")
            except Exception as e:
                print(f"❌ {test_name} 异常: {e}")
                results.append((test_name, False))
        
        # 总结
        print("\n" + "=" * 50)
        print("🎯 测试总结:")
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "✅" if result else "❌"
            print(f"  {status} {test_name}")
        
        print(f"\n📊 总计: {passed}/{total} 测试通过")
        
        if passed == total:
            print("🎉 所有测试通过！DP Polars Enhanced 工作正常！")
        else:
            print("⚠️  部分测试失败，需要进一步调试")
            
    except Exception as e:
        print(f"💥 测试过程中发生严重错误: {e}")

if __name__ == "__main__":
    main()
