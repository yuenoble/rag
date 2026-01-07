#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinerU FastAPI 适配器测试脚本

用于测试 FastAPI 适配器的基本功能和连接性。
MinerU 配置从 RAGFlow tenant_llm 表获取。
"""

import os
import sys
from pathlib import Path

# 添加项目路径
current_dir = Path(__file__).parent
server_dir = current_dir.parent.parent.parent
sys.path.insert(0, str(server_dir))

from .fastapi_adapter import (
    get_global_adapter,
    get_adapter_for_tenant,
    test_adapter_connection,
    configure_adapter,
    get_adapter_config_info
)


def test_fastapi_connection():
    """测试 FastAPI 连接"""
    print("\n=== 测试 FastAPI 连接 ===")

    # 测试默认连接
    result = test_adapter_connection()
    print(f"连接测试结果: {result['status']}")
    print(f"服务地址: {result['url']}")
    print(f"消息: {result['message']}")

    return result['status'] == 'success'


def test_adapter_initialization():
    """测试适配器初始化"""
    print("\n=== 测试适配器初始化 ===")

    try:
        adapter = get_global_adapter()
        print(f"适配器初始化成功")
        print(f"  基础URL: {adapter.base_url}")
        print(f"  默认后端: {adapter.backend}")
        print(f"  VLM Server URL: {adapter.server_url}")
        print(f"  Pipeline配置: parse_method={adapter.parse_method}, lang={adapter.lang}")
        return True
    except Exception as e:
        print(f"适配器初始化失败: {e}")
        return False


def test_adapter_config_info():
    """测试适配器配置信息获取"""
    print("\n=== 测试适配器配置信息 ===")

    try:
        config_info = get_adapter_config_info()
        print("当前配置信息:")
        print(f"  配置来源: {config_info.get('config_source', 'unknown')}")
        print(f"  租户ID: {config_info.get('tenant_id', 'N/A')}")
        print(f"  FastAPI配置: {config_info.get('fastapi_config', {})}")
        print(f"  Pipeline配置: {config_info.get('pipeline_config', {})}")
        return True
    except Exception as e:
        print(f"获取配置信息失败: {e}")
        return False


def test_configuration_changes():
    """测试配置变更"""
    print("\n=== 测试配置变更 ===")

    try:
        # 测试配置更改
        configure_adapter(
            base_url='http://localhost:9999',
            backend='vlm-http-client'
        )

        # 验证配置是否生效（注意：这会创建新的全局适配器）
        config_info = get_adapter_config_info()
        print(f"新配置 - URL: {config_info['fastapi_config']['base_url']}")
        print(f"新配置 - 后端: {config_info['fastapi_config']['backend']}")

        print("配置变更测试完成")
        return True

    except Exception as e:
        print(f"配置变更测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("🚀 MinerU FastAPI 适配器测试")
    print("=" * 50)
    print("注意: MinerU 配置现从 RAGFlow tenant_llm 表获取")
    print("=" * 50)

    tests = [
        ("连接测试", test_fastapi_connection),
        ("初始化测试", test_adapter_initialization),
        ("配置信息测试", test_adapter_config_info),
        ("配置变更测试", test_configuration_changes),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"{test_name} 执行出错: {e}")
            results.append((test_name, False))

    # 输出测试总结
    print("\n" + "=" * 50)
    print("📊 测试结果总结")
    print("=" * 50)

    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1

    print(f"\n总体结果: {passed}/{len(results)} 个测试通过")

    if passed == len(results):
        print("🎉 所有测试通过！FastAPI 适配器运行正常")
    else:
        print("⚠️  部分测试失败，请检查配置和服务状态")


if __name__ == '__main__':
    main()
