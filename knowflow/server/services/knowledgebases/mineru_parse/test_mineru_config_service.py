#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinerU 配置服务单元测试

测试从 RAGFlow tenant_llm 表获取 MinerU 配置的功能。
"""

import sys
import os

# 添加 knowflow/server 到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.knowledgebases.mineru_parse.mineru_config_service import MinerUConfigService


def test_get_mineru_config():
    """测试获取 MinerU 配置"""
    # 41@qq.com 的 tenant_id
    tenant_id = "47f337a6d97f11f08e8f66fc51ac58de"

    print(f"\n{'='*60}")
    print(f"测试获取 MinerU 配置")
    print(f"tenant_id: {tenant_id}")
    print(f"{'='*60}")

    # 测试1: 获取默认配置（第一个可用的）
    print("\n[测试1] 获取默认 MinerU 配置...")
    config = MinerUConfigService.get_mineru_config(tenant_id)

    if config:
        print(f"✅ 成功获取配置:")
        print(f"   - llm_name: {config['llm_name']}")
        print(f"   - mineru_apiserver: {config['mineru_apiserver']}")
        print(f"   - mineru_backend: {config['mineru_backend']}")
        print(f"   - mineru_server_url: {config['mineru_server_url']}")
        print(f"   - mineru_delete_output: {config['mineru_delete_output']}")
    else:
        print(f"❌ 未找到配置")
        return False

    # 测试2: 指定 llm_name 获取配置
    print("\n[测试2] 指定 llm_name='mineru' 获取配置...")
    config2 = MinerUConfigService.get_mineru_config(tenant_id, llm_name="mineru")

    if config2:
        print(f"✅ 成功获取配置: llm_name={config2['llm_name']}")
    else:
        print(f"⚠️  未找到指定的配置")

    # 测试3: 列出所有 MinerU 模型
    print("\n[测试3] 列出所有 MinerU 模型...")
    models = MinerUConfigService.list_mineru_models(tenant_id)

    if models:
        print(f"✅ 找到 {len(models)} 个 MinerU 模型:")
        for m in models:
            print(f"   - {m['llm_name']} (status={m['status']}): {m['mineru_apiserver']}")
    else:
        print(f"⚠️  未找到任何模型")

    # 测试4: 测试不存在的 tenant_id
    print("\n[测试4] 测试不存在的 tenant_id...")
    config3 = MinerUConfigService.get_mineru_config("non_existent_tenant_id")

    if config3 is None:
        print(f"✅ 正确返回 None")
    else:
        print(f"❌ 应该返回 None，但返回了: {config3}")
        return False

    # 测试5: 测试空 tenant_id
    print("\n[测试5] 测试空 tenant_id...")
    config4 = MinerUConfigService.get_mineru_config("")

    if config4 is None:
        print(f"✅ 正确返回 None")
    else:
        print(f"❌ 应该返回 None，但返回了: {config4}")
        return False

    print(f"\n{'='*60}")
    print(f"✅ 所有测试通过!")
    print(f"{'='*60}")
    return True


def test_parse_api_key():
    """测试解析 api_key 的两种格式"""
    print(f"\n{'='*60}")
    print(f"测试解析 api_key JSON 格式")
    print(f"{'='*60}")

    # 新格式
    new_format = '{"api_key": {"mineru_apiserver": "http://new:8001", "mineru_backend": "pipeline"}}'
    result1 = MinerUConfigService._parse_api_key(new_format)
    print(f"\n[新格式] {new_format}")
    print(f"解析结果: {result1}")
    assert result1.get('mineru_apiserver') == 'http://new:8001', "新格式解析失败"
    print(f"✅ 新格式解析正确")

    # 旧格式
    old_format = '{"MINERU_APISERVER": "http://old:8001", "MINERU_BACKEND": "vlm-http-client"}'
    result2 = MinerUConfigService._parse_api_key(old_format)
    print(f"\n[旧格式] {old_format}")
    print(f"解析结果: {result2}")
    assert result2.get('mineru_apiserver') == 'http://old:8001', "旧格式解析失败"
    assert result2.get('mineru_backend') == 'vlm-http-client', "旧格式解析失败"
    print(f"✅ 旧格式解析正确")

    # 空字符串
    result3 = MinerUConfigService._parse_api_key('')
    assert result3 == {}, "空字符串应返回空字典"
    print(f"\n✅ 空字符串解析正确")

    # 无效 JSON
    result4 = MinerUConfigService._parse_api_key('invalid json')
    assert result4 == {}, "无效JSON应返回空字典"
    print(f"✅ 无效JSON解析正确")

    print(f"\n{'='*60}")
    print(f"✅ api_key 解析测试全部通过!")
    print(f"{'='*60}")
    return True


if __name__ == "__main__":
    print("\n" + "="*60)
    print("MinerU 配置服务单元测试")
    print("="*60)

    # 运行测试
    success = True

    try:
        success = test_parse_api_key() and success
    except Exception as e:
        print(f"❌ api_key 解析测试失败: {e}")
        success = False

    try:
        success = test_get_mineru_config() and success
    except Exception as e:
        print(f"❌ 配置获取测试失败: {e}")
        import traceback
        traceback.print_exc()
        success = False

    print("\n" + "="*60)
    if success:
        print("✅ 所有测试通过!")
    else:
        print("❌ 部分测试失败!")
    print("="*60)

    sys.exit(0 if success else 1)
