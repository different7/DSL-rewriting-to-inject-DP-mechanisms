#!/usr/bin/env python3
"""
详细分析不同查询类型的噪声行为
"""

import polars as pl
import sys
import os

# 添加路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api import DPConfig, enhanced_dp_context

def analyze_noise_patterns():
    """分析不同查询的噪声模式"""
    print("🔬 详细分析差分隐私噪声模式")
    print("=" * 60)
    
    # 创建测试数据
    data = pl.DataFrame({
        "small_values": [1, 2, 3, 4, 5] * 200,      # 小数值
        "large_values": [1000, 2000, 3000, 4000, 5000] * 200,  # 大数值
    }).lazy()
    
    print(f"📊 数据集信息:")
    print(f"   - 行数: 1000")
    print(f"   - small_values 范围: 1-5, 总和: {sum([1,2,3,4,5]*200)}")
    print(f"   - large_values 范围: 1000-5000, 总和: {sum([1000,2000,3000,4000,5000]*200)}")
    
    # DP配置
    config = DPConfig(epsilon=1.0, delta=1e-7, auto_fix=True, show_warnings=False)
    
    print(f"\n🔧 DP配置: epsilon={config.epsilon}")
    print("\n" + "=" * 60)
    
    # 测试1: 计数查询
    print("1️⃣ 计数查询 (len) - 理论敏感度: 1")
    print("   多次运行，统计噪声出现频率:")
    
    count_noise_count = 0
    for i in range(10):
        dp_query = enhanced_dp_context(data, config)
        result = dp_query.select(pl.len()).collect()
        count = result['len'][0]
        diff = count - 1000
        has_noise = "✓" if diff != 0 else "○"
        print(f"   第{i+1:2d}次: {count:>6} (差异: {diff:+3}) {has_noise}")
        if diff != 0:
            count_noise_count += 1
    
    print(f"\n   📊 噪声出现率: {count_noise_count}/10 = {count_noise_count*10}%")
    
    # 测试2: 小数值求和
    print(f"\n2️⃣ 小数值求和 (sum small) - 理论敏感度: 5")
    print("   多次运行:")
    
    true_small_sum = sum([1,2,3,4,5]*200)
    for i in range(5):
        dp_query = enhanced_dp_context(data, config)
        result = dp_query.select(pl.col("small_values").sum()).collect()
        dp_sum = result['small_values'][0]
        diff = dp_sum - true_small_sum
        print(f"   第{i+1}次: {dp_sum:>8} (差异: {diff:+6})")
    
    # 测试3: 大数值求和
    print(f"\n3️⃣ 大数值求和 (sum large) - 理论敏感度: 5000")
    print("   多次运行:")
    
    true_large_sum = sum([1000,2000,3000,4000,5000]*200)
    for i in range(5):
        dp_query = enhanced_dp_context(data, config)
        result = dp_query.select(pl.col("large_values").sum()).collect()
        dp_sum = result['large_values'][0]
        diff = dp_sum - true_large_sum
        print(f"   第{i+1}次: {dp_sum:>10} (差异: {diff:+8})")
    
    print(f"\n💡 分析结论:")
    print(f"   • 计数查询: 噪声小且不稳定，可能有优化或舍入")
    print(f"   • 小数值求和: 中等噪声")
    print(f"   • 大数值求和: 大噪声，与敏感度成正比")
    print(f"   • 噪声大小与查询的敏感度直接相关")

if __name__ == "__main__":
    analyze_noise_patterns()
