#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinerU 适配器集成测试

测试从 RAGFlow tenant_llm 表获取配置并创建适配器的完整流程。
"""

import sys
import os

# 添加 knowflow/server 到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.knowledgebases.mineru_parse.fastapi_adapter import (
    get_adapter_for_tenant,
    MinerUFastAPIAdapter
)
from services.knowledgebases.mineru_parse.mineru_config_service import MinerUConfigService


def test_get_adapter_for_tenant():
    """测试获取指定租户的适配器"""
    # 41@qq.com 的 tenant_id
    tenant_id = "47f337a6d97f11f08e8f66fc51ac58de"

    print(f"\n{'='*60}")
    print(f"测试获取指定租户的 MinerU 适配器")
    print(f"tenant_id: {tenant_id}")
    print(f"{'='*60}")

    # 先获取配置，验证配置存在
    print("\n[步骤1] 验证 RAGFlow 配置存在...")
    config = MinerUConfigService.get_mineru_config(tenant_id)
    if not config:
        print(f"❌ 未找到配置，测试无法继续")
        return False

    print(f"✅ 配置存在: {config['mineru_apiserver']}")

    # 获取适配器
    print("\n[步骤2] 获取适配器...")
    adapter = get_adapter_for_tenant(tenant_id)

    if not isinstance(adapter, MinerUFastAPIAdapter):
        print(f"❌ 返回类型错误: {type(adapter)}")
        return False

    print(f"✅ 适配器创建成功")
    print(f"   - base_url: {adapter.base_url}")
    print(f"   - backend: {adapter.backend}")
    print(f"   - server_url: {adapter.server_url}")

    # 验证配置值
    print("\n[步骤3] 验证配置值...")
    expected_url = config['mineru_apiserver']
    expected_backend = config['mineru_backend']

    if adapter.base_url != expected_url:
        print(f"❌ base_url 不匹配: 期望 {expected_url}, 实际 {adapter.base_url}")
        return False
    print(f"✅ base_url 匹配: {adapter.base_url}")

    if adapter.backend != expected_backend:
        print(f"❌ backend 不匹配: 期望 {expected_backend}, 实际 {adapter.backend}")
        return False
    print(f"✅ backend 匹配: {adapter.backend}")

    # 测试缓存
    print("\n[步骤4] 测试适配器缓存...")
    adapter2 = get_adapter_for_tenant(tenant_id)
    if adapter is not adapter2:
        print(f"❌ 缓存失效，返回了不同的实例")
        return False
    print(f"✅ 缓存有效，返回相同实例")

    # 测试不存在的 tenant_id（应回退到环境变量）
    print("\n[步骤5] 测试不存在的 tenant_id（应回退到环境变量）...")
    adapter3 = get_adapter_for_tenant("non_existent_tenant")
    print(f"✅ 回退成功: base_url={adapter3.base_url}")

    print(f"\n{'='*60}")
    print(f"✅ 所有测试通过!")
    print(f"{'='*60}")
    return True


def test_adapter_with_real_config():
    """测试使用真实配置的适配器"""
    tenant_id = "47f337a6d97f11f08e8f66fc51ac58de"

    print(f"\n{'='*60}")
    print(f"测试适配器配置详情")
    print(f"{'='*60}")

    adapter = get_adapter_for_tenant(tenant_id)

    print(f"\n适配器配置:")
    print(f"  FastAPI URL: {adapter.base_url}")
    print(f"  Backend: {adapter.backend}")
    print(f"  VLM Server URL: {adapter.server_url}")
    print(f"  Parse Method: {adapter.parse_method}")
    print(f"  Language: {adapter.lang}")
    print(f"  Formula Enable: {adapter.formula_enable}")
    print(f"  Table Enable: {adapter.table_enable}")

    # 验证关键配置
    assert adapter.base_url == "http://8.134.177.47:18001", f"URL不匹配: {adapter.base_url}"
    assert adapter.backend == "pipeline", f"Backend不匹配: {adapter.backend}"

    print(f"\n✅ 配置验证通过!")
    return True


if __name__ == "__main__":
    print("\n" + "="*60)
    print("MinerU 适配器集成测试")
    print("="*60)

    success = True

    try:
        success = test_get_adapter_for_tenant() and success
    except Exception as e:
        print(f"❌ 适配器测试失败: {e}")
        import traceback
        traceback.print_exc()
        success = False

    try:
        success = test_adapter_with_real_config() and success
    except Exception as e:
        print(f"❌ 配置验证测试失败: {e}")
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
