#!/usr/bin/env python3
"""
测试差分隐私噪声变化
"""

import polars as pl
import sys
import os

# 添加路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api import DPConfig, enhanced_dp_context

def test_noise_variation():
    """测试多次运行相同查询的噪声变化"""
    print("🔊 测试差分隐私噪声变化")
    print("=" * 50)
    
    # 创建测试数据
    data = pl.DataFrame({
        "value": list(range(1, 1001))  # 1000个数值
    }).lazy()
    
    print(f"📊 真实数据行数: 1000")
    print(f"📊 真实数据总和: {sum(range(1, 1001))}")
    
    # DP配置
    config = DPConfig(epsilon=1.0, delta=1e-7, auto_fix=True, show_warnings=False)
    
    print(f"\n🔧 DP配置: epsilon={config.epsilon}, delta={config.delta}")
    print("\n🧪 运行多次相同查询，观察噪声变化：\n")
    
    # 测试计数查询
    print("1️⃣ 计数查询 (len) - 多次运行:")
    for i in range(5):
        try:
            dp_query = enhanced_dp_context(data, config)
            result = dp_query.select(pl.len()).collect()
            count = result['len'][0]
            diff = count - 1000
            print(f"   第{i+1}次: {count:>6} (差异: {diff:+3})")
        except Exception as e:
            print(f"   第{i+1}次: 失败 - {e}")
    
    print("\n2️⃣ 求和查询 (sum) - 多次运行:")
    true_sum = sum(range(1, 1001))
    for i in range(5):
        try:
            dp_query = enhanced_dp_context(data, config)
            result = dp_query.select(pl.col("value").sum()).collect()
            dp_sum = result['value'][0]
            diff = dp_sum - true_sum
            print(f"   第{i+1}次: {dp_sum:>8} (差异: {diff:+6})")
        except Exception as e:
            print(f"   第{i+1}次: 失败 - {e}")
    
    print(f"\n💡 说明: 差异来自OpenDP添加的随机噪声，用于保护隐私")

if __name__ == "__main__":
    test_noise_variation()
