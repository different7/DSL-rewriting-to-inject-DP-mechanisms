# Tests Directory

This directory contains all test files for the DP Polars Enhanced project. The tests are now organized into categories for better maintainability and clarity.

## 📁 Test Organization

### 🧪 `unit/` - Unit Tests
Individual component testing with isolated functionality verification.
- **`test_api.py`** - Core API interface testing
- **`test_converter.py`** - Expression converter testing  
- **`test_new_modules.py`** - New module functionality testing
- **`test_refactoring.py`** - Post-refactoring validation

### 🔗 `integration/` - Integration Tests  
Multi-component cooperation and end-to-end workflow testing.
- **`comprehensive_test.py`** - Complete functionality integration testing
- **`test_end_to_end.py`** - Full end-to-end workflow testing
- **`simple_end_to_end.py`** - Simplified workflow testing

### 🎯 `functional/` - Functional Tests
Specific feature behavior and characteristic verification.
- **`quick_test.py`** - Fast basic functionality validation
- **`test_noise.py`** - **NEW** Differential privacy noise testing
- **`test_warning_control.py`** - Warning system testing
- **`quick_warning_test.py`** - Quick warning functionality test

### 📋 `review/` - Under Review
Files moved during cleanup that need further evaluation.
- See `review/README.md` for details

## 🚀 Running Tests

### Quick Validation
```bash
python tests/functional/quick_test.py
```

### Comprehensive Testing
```bash
python tests/integration/comprehensive_test.py
```

### Noise Testing (NEW)
```bash
python tests/functional/test_noise.py
```

### Category-wise Testing
```bash
# Run all unit tests
python -m pytest tests/unit/

# Run all integration tests  
python -m pytest tests/integration/

# Run all functional tests
python -m pytest tests/functional/
```

### Run All Tests
```bash
python tests/run_tests.py
```

## 📊 Test Infrastructure
- **`run_tests.py`** - Test runner script
- **`__init__.py`** - Package initialization
- **`demo_employee_data.csv`** - Test data file

## 🎯 Test Categories Explained

### Unit Tests
- ✅ **Fast execution**
- ✅ **Independent** - No external dependencies
- ✅ **Focused** - Test single components
- ✅ **Isolated** - Minimal system interaction

### Integration Tests  
- 🔗 **Component cooperation**
- 🎯 **Real scenarios** 
- ⏱️ **Longer execution time**
- 🛡️ **System-level validation**

### Functional Tests
- 🎯 **Feature-specific**
- 🔍 **Behavior verification** 
- 🚀 **Generally fast**
- 📊 **Output validation**

## 📈 Recent Improvements

### Noise Testing Addition
- **`test_noise.py`** added to validate real differential privacy noise
- Demonstrates noise variation across multiple query executions
- Validates privacy protection mechanisms
- Shows different noise levels for different query types

## 🔧 Maintenance Notes

- Directory reorganized on 2025-06-18 for better structure
- Tests categorized by purpose and execution characteristics  
- Each category has detailed README with specific guidance
- Import paths updated to work with new structure
