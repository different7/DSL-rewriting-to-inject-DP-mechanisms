# Unit Tests

这个目录包含**单元测试**，测试单个模块或组件的功能。

## 文件说明

### 📋 API 测试
- **`test_api.py`** - 测试主API接口的基本功能
  - DPConfig 配置类测试
  - enhanced_dp_context 函数测试
  - API 接口完整性验证

### 🔄 转换器测试
- **`test_converter.py`** - 测试表达式转换器
  - Polars 表达式到 OpenDP 表达式的转换
  - 自动类型推断
  - 错误处理机制

### 🆕 新模块测试
- **`test_new_modules.py`** - 测试新增模块功能
  - 新功能模块的单元测试
  - 模块间接口测试

### 🔧 重构测试
- **`test_refactoring.py`** - 测试重构后的代码
  - 验证重构没有破坏原有功能
  - 新旧接口兼容性测试

## 运行单元测试

```bash
# 运行所有单元测试
python -m pytest tests/unit/

# 运行特定测试
python tests/unit/test_api.py
python tests/unit/test_converter.py
```

## 测试特点

- ✅ **快速执行** - 单元测试应该快速完成
- ✅ **独立性** - 每个测试独立，不依赖其他测试
- ✅ **覆盖率** - 覆盖核心功能的各个方面
- ✅ **隔离性** - 测试单个组件，最小化外部依赖
