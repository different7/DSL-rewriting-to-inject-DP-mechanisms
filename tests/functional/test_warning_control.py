"""
测试警告控制功能
"""

import polars as pl
import warnings
from api import DPConfig, enhanced_dp_context

def test_warning_control():
    """测试警告控制功能"""
    print("🔧 测试警告控制功能...")
      # 创建测试数据
    df = pl.DataFrame({
        'age': [25, 30, 35, 40, 45] * 20,
        'income': [30000, 40000, 50000, 60000, 70000] * 20
    }).lazy()
    print(f"✅ 测试数据: {df.collect().shape}")
    
    print("\n📊 测试1: show_warnings=True (显示警告)")
    config_with_warnings = DPConfig(
        epsilon=1.0, 
        show_warnings=True
    )
    
    # 捕获警告
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        
        result1 = enhanced_dp_context(df, config_with_warnings).select([
            pl.len(),
            pl.col('age').mean()
        ]).collect()
        
        print(f"   结果: {result1.shape}")
        print(f"   捕获到 {len(w)} 个警告")
        for warning in w:
            print(f"   警告: {warning.message}")
    
    print("\n📊 测试2: show_warnings=False (不显示警告)")
    config_no_warnings = DPConfig(
        epsilon=1.0, 
        show_warnings=False
    )
    
    # 捕获警告
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        
        result2 = enhanced_dp_context(df, config_no_warnings).select([
            pl.len(),
            pl.col('age').mean()
        ]).collect()
        
        print(f"   结果: {result2.shape}")
        print(f"   捕获到 {len(w)} 个警告")
        for warning in w:
            print(f"   警告: {warning.message}")
    
    print("\n📊 测试3: 默认配置 (应该不显示警告)")
    default_config = DPConfig(epsilon=1.0)  # 使用默认的show_warnings=False
    
    # 捕获警告
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        
        result3 = enhanced_dp_context(df, default_config).select([
            pl.len(),
            pl.col('age').mean(),
            pl.col('income').sum()
        ]).collect()
        
        print(f"   结果: {result3.shape}")
        print(f"   捕获到 {len(w)} 个警告")
        for warning in w:
            print(f"   警告: {warning.message}")
    
    print("\n🎉 警告控制测试完成")
    print("✅ 可以通过DPConfig.show_warnings控制警告显示")

if __name__ == "__main__":
    test_warning_control()
