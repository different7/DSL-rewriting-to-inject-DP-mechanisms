"""
基础使用示例 - 展示DP Polars Enhanced的核心功能

这个示例展示如何使用增强的API进行基础的差分隐私数据分析。
"""

import polars as pl
import sys
import os

# 添加父目录到路径，以便导入我们的包
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import opendp.prelude as dp
    dp.enable_features("contrib")
    print("✅ OpenDP已成功导入并启用contrib特性")
except ImportError:
    print("❌ OpenDP未安装。请安装: pip install opendp")
    sys.exit(1)

# 导入我们的增强API
try:
    from api import DPConfig, enhanced_dp_context
    print("✅ DP Polars Enhanced API已导入")
except ImportError as e:
    print(f"❌ 导入DP Polars Enhanced失败: {e}")
    sys.exit(1)


def create_sample_data():
    """创建示例数据"""
    print("📊 创建示例数据...")
    
    # 创建一个简单的数据集
    data = pl.DataFrame({
        "age": [25, 30, 35, 40, 45, 28, 33, 38, 42, 29] * 100,
        "income": [30000, 45000, 55000, 65000, 75000, 35000, 50000, 60000, 70000, 40000] * 100,
        "category": ["A", "B", "A", "C", "B", "A", "C", "B", "A", "C"] * 100,
        "score": [85.5, 92.3, 78.9, 88.1, 95.2, 82.7, 89.4, 76.8, 91.5, 87.3] * 100
    })
    
    print(f"数据形状: {data.shape}")
    print("数据预览:")
    print(data.head())
    
    return data.lazy()


def test_basic_api():
    """测试基础API功能"""
    print("\n🧪 测试基础API...")
    
    # 创建数据
    data = create_sample_data()
    
    # 创建DP配置
    config = DPConfig(
        epsilon=1.0,
        delta=1e-7,
        contributions=1,
        auto_fix=True,
        show_warnings=True
    )
    
    print(f"📋 DP配置: epsilon={config.epsilon}, delta={config.delta}")
    
    # 创建增强的DP查询构建器
    try:
        dp_query = enhanced_dp_context(data, config)
        print("✅ 成功创建DP查询构建器")
    except Exception as e:
        print(f"❌ 创建DP查询构建器失败: {e}")
        return False
    
    return True


def test_simple_query():
    """测试简单查询"""
    print("\n📊 测试简单统计查询...")
    
    data = create_sample_data()
    config = DPConfig(epsilon=1.0, delta=1e-7, auto_fix=True)
    
    try:
        dp_query = enhanced_dp_context(data, config)
        print("✅ DP查询构建器创建成功")
        
        # 测试基本的查询操作（不执行完整查询）
        print("🧪 测试基本查询接口...")
          # 简单地检查是否可以调用select方法
        try:
            query_builder = dp_query.select(pl.len())
            print("✅ select()方法可用")
            
            # 测试真正的查询执行和加噪
            print("🔊 测试真正的DP查询执行（带噪声）...")
            result = query_builder.collect()  # 这里会真正加噪
            print(f"✅ 带噪声的计数结果: {result}")
            
        except Exception as e:
            print(f"❌ select()方法失败: {e}")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ 创建DP查询失败: {e}")
        return False


def main():
    """主函数"""
    print("🚀 DP Polars Enhanced - 基础使用示例")
    print("=" * 50)
    
    # 测试序列
    tests = [
        ("基础API", test_basic_api),
        ("简单查询", test_simple_query),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n📋 运行测试: {test_name}")
        try:
            result = test_func()
            results.append((test_name, result))
            print(f"✅ {test_name}: {'通过' if result else '失败'}")
        except Exception as e:
            print(f"❌ {test_name}: 异常 - {e}")
            results.append((test_name, False))
    
    # 总结
    print("\n" + "=" * 50)
    print("📊 测试总结:")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {test_name}: {status}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！")
    else:
        print("⚠️  部分测试失败，请检查实现")


if __name__ == "__main__":
    main()
