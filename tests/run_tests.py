#!/usr/bin/env python3
"""
测试运行器 - 运行tests文件夹中的所有测试

使用方法:
    python run_tests.py              # 运行所有测试
    python run_tests.py --quick      # 只运行快速测试
    python run_tests.py --core       # 只运行核心测试
    python run_tests.py --demo       # 只运行演示脚本
"""

import os
import subprocess
import sys
import argparse
from datetime import datetime

class TestRunner:
    def __init__(self):
        self.tests_dir = os.path.dirname(os.path.abspath(__file__))
        self.results = []
        
    def run_test(self, test_file, description=""):
        """运行单个测试文件"""
        print(f"\n🧪 运行 {test_file}...")
        if description:
            print(f"   {description}")
        
        try:
            result = subprocess.run(
                [sys.executable, test_file],
                cwd=self.tests_dir,
                capture_output=True,
                text=True,
                timeout=60  # 60秒超时
            )
            
            if result.returncode == 0:
                print(f"✅ {test_file} 通过")
                self.results.append((test_file, "PASS", ""))
                return True
            else:
                print(f"❌ {test_file} 失败")
                print(f"   错误输出: {result.stderr[:200]}")
                self.results.append((test_file, "FAIL", result.stderr[:200]))
                return False
                
        except subprocess.TimeoutExpired:
            print(f"⏱️ {test_file} 超时")
            self.results.append((test_file, "TIMEOUT", "测试运行超时"))
            return False
        except Exception as e:
            print(f"💥 {test_file} 出现异常: {e}")
            self.results.append((test_file, "ERROR", str(e)))
            return False
    
    def run_core_tests(self):
        """运行核心功能测试"""
        print("🎯 运行核心功能测试...")
        core_tests = [
            ("test_api.py", "API接口测试"),
            ("test_converter.py", "表达式转换测试"),
            ("test_new_modules.py", "新模块功能测试"),
            ("test_refactoring.py", "重构验证测试"),
        ]
        
        passed = 0
        for test_file, description in core_tests:
            if self.run_test(test_file, description):
                passed += 1
        
        print(f"\n📊 核心测试结果: {passed}/{len(core_tests)} 通过")
        return passed == len(core_tests)
    
    def run_integration_tests(self):
        """运行集成测试"""
        print("\n🔗 运行集成测试...")
        integration_tests = [
            ("test_end_to_end.py", "端到端集成测试"),
            ("simple_end_to_end.py", "简化端到端测试"),
            ("comprehensive_test.py", "综合功能验证"),
        ]
        
        passed = 0
        for test_file, description in integration_tests:
            if self.run_test(test_file, description):
                passed += 1
        
        print(f"\n📊 集成测试结果: {passed}/{len(integration_tests)} 通过")
        return passed == len(integration_tests)
    
    def run_quick_tests(self):
        """运行快速测试"""
        print("\n⚡ 运行快速测试...")
        quick_tests = [
            ("quick_test.py", "快速功能验证"),
            ("quick_warning_test.py", "警告控制快速测试"),
            ("test_warning_control.py", "警告控制测试"),
        ]
        
        passed = 0
        for test_file, description in quick_tests:
            if self.run_test(test_file, description):
                passed += 1
        
        print(f"\n📊 快速测试结果: {passed}/{len(quick_tests)} 通过")
        return passed == len(quick_tests)
    
    def run_demo_scripts(self):
        """运行演示脚本"""
        print("\n🎬 运行演示脚本...")
        demo_scripts = [
            ("project_summary_demo.py", "项目总结演示"),
            ("final_demo.py", "完整功能演示"),
        ]
        
        passed = 0
        for script_file, description in demo_scripts:
            if self.run_test(script_file, description):
                passed += 1
        
        print(f"\n📊 演示脚本结果: {passed}/{len(demo_scripts)} 通过")
        return passed == len(demo_scripts)
    
    def run_debug_tools(self):
        """运行调试工具"""
        print("\n🔧 运行调试工具...")
        debug_tools = [
            ("debug_margin.py", "Margin调试工具"),
            ("debug_diagnosis.py", "诊断调试工具"),
        ]
        
        passed = 0
        for tool_file, description in debug_tools:
            if self.run_test(tool_file, description):
                passed += 1
        
        print(f"\n📊 调试工具结果: {passed}/{len(debug_tools)} 通过")
        return passed == len(debug_tools)
    
    def print_summary(self):
        """打印测试总结"""
        print("\n" + "="*60)
        print("📋 测试运行总结")
        print("="*60)
        
        passed = sum(1 for _, status, _ in self.results if status == "PASS")
        total = len(self.results)
        
        print(f"📊 总体结果: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
        
        if passed == total:
            print("🎉 所有测试都通过了！")
        else:
            print("\n❌ 失败的测试:")
            for test_file, status, error in self.results:
                if status != "PASS":
                    print(f"   {test_file}: {status} - {error}")
        
        print(f"\n⏰ 测试完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

def main():
    parser = argparse.ArgumentParser(description="DP Polars Enhanced 测试运行器")
    parser.add_argument("--quick", action="store_true", help="只运行快速测试")
    parser.add_argument("--core", action="store_true", help="只运行核心测试")
    parser.add_argument("--demo", action="store_true", help="只运行演示脚本")
    parser.add_argument("--debug", action="store_true", help="只运行调试工具")
    parser.add_argument("--integration", action="store_true", help="只运行集成测试")
    
    args = parser.parse_args()
    
    runner = TestRunner()
    
    print("🚀 DP Polars Enhanced 测试运行器")
    print("="*60)
    print(f"📁 测试目录: {runner.tests_dir}")
    print(f"⏰ 开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 根据参数选择要运行的测试
    if args.quick:
        runner.run_quick_tests()
    elif args.core:
        runner.run_core_tests()
    elif args.demo:
        runner.run_demo_scripts()
    elif args.debug:
        runner.run_debug_tools()
    elif args.integration:
        runner.run_integration_tests()
    else:
        # 运行所有测试
        print("\n🎯 运行完整测试套件...")
        runner.run_core_tests()
        runner.run_integration_tests()
        runner.run_quick_tests()
        
        # 演示和调试工具可选运行
        print("\n💡 提示: 使用 --demo 参数运行演示脚本")
        print("💡 提示: 使用 --debug 参数运行调试工具")
    
    runner.print_summary()

if __name__ == "__main__":
    main()
