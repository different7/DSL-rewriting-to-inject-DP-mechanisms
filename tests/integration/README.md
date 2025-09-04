# Integration Tests

这个目录包含**集成测试**，测试多个组件协同工作的完整流程。

## 文件说明

### 🔗 端到端测试
- **`test_end_to_end.py`** - 完整的端到端工作流测试
  - 从数据加载到查询执行的完整流程
  - 多个组件的集成验证
  - 真实使用场景模拟

### 🚀 简单端到端测试
- **`simple_end_to_end.py`** - 简化的端到端测试
  - 基础工作流验证
  - 快速集成验证
  - 基本功能完整性检查

### 🏗️ 综合测试
- **`comprehensive_test.py`** - 全面的功能集成测试
  - 所有主要功能的集成测试
  - 复杂查询场景验证
  - 性能和稳定性测试

## 运行集成测试

```bash
# 运行所有集成测试
python -m pytest tests/integration/

# 运行特定测试
python tests/integration/comprehensive_test.py
python tests/integration/simple_end_to_end.py
```

## 测试特点

- 🔗 **组件集成** - 测试多个模块的协同工作
- 🎯 **真实场景** - 模拟实际使用情况
- ⏱️ **执行时间较长** - 可能需要更多时间完成
- 🛡️ **系统级验证** - 验证整个系统的正确性
- 📊 **数据流测试** - 验证完整的数据处理流程
