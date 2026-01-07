#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PaddleOCR 适配器集成测试

测试从 RAGFlow tenant_llm 表获取配置并创建客户端的完整流程。
"""

import sys
import os

# 添加 knowflow/server 到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from services.knowledgebases.paddleocr_parse.paddleocr_client import (
    get_client_for_tenant,
    PaddleOCRClient
)
from services.knowledgebases.paddleocr_parse.paddleocr_config_service import PaddleOCRConfigService


def test_get_client_for_tenant():
    """测试获取指定租户的客户端"""
    # 41@qq.com 的 tenant_id
    tenant_id = "47f337a6d97f11f08e8f66fc51ac58de"

    print(f"\n{'='*60}")
    print(f"测试获取指定租户的 PaddleOCR 客户端")
    print(f"tenant_id: {tenant_id}")
    print(f"{'='*60}")

    # 先获取配置，验证配置存在
    print("\n[步骤1] 验证 RAGFlow 配置存在...")
    config = PaddleOCRConfigService.get_paddleocr_config(tenant_id)
    if not config:
        print(f"⚠️ 未找到 PaddleOCR 配置，使用环境变量")
    else:
        print(f"✅ 配置存在: {config['paddleocr_url']}")

    # 获取客户端
    print("\n[步骤2] 获取客户端...")
    client = get_client_for_tenant(tenant_id)

    if not isinstance(client, PaddleOCRClient):
        print(f"❌ 返回类型错误: {type(client)}")
        return False

    print(f"✅ 客户端创建成功")
    print(f"   - api_url: {client.api_url}")
    print(f"   - timeout: {client.default_timeout}s")
    print(f"   - max_file_size: {client.max_file_size // (1024*1024)}MB")

    # 验证配置值
    print("\n[步骤3] 验证配置值...")
    if config and config.get('paddleocr_url'):
        expected_url = config['paddleocr_url']
        if client.api_url != expected_url:
            print(f"❌ api_url 不匹配: 期望 {expected_url}, 实际 {client.api_url}")
            return False
        print(f"✅ api_url 匹配: {client.api_url}")
    else:
        print(f"ℹ️ 使用环境变量配置: {client.api_url}")

    # 测试缓存
    print("\n[步骤4] 测试客户端缓存...")
    client2 = get_client_for_tenant(tenant_id)
    if client is not client2:
        print(f"❌ 缓存失效，返回了不同的实例")
        return False
    print(f"✅ 缓存有效，返回相同实例")

    # 测试不存在的 tenant_id（应回退到环境变量）
    print("\n[步骤5] 测试不存在的 tenant_id（应回退到环境变量）...")
    client3 = get_client_for_tenant("non_existent_tenant")
    print(f"✅ 回退成功: api_url={client3.api_url}")

    print(f"\n{'='*60}")
    print(f"✅ 所有测试通过!")
    print(f"{'='*60}")
    return True


def test_config_service():
    """测试配置服务"""
    tenant_id = "47f337a6d97f11f08e8f66fc51ac58de"

    print(f"\n{'='*60}")
    print(f"测试 PaddleOCR 配置服务")
    print(f"{'='*60}")

    # 获取配置
    config = PaddleOCRConfigService.get_paddleocr_config(tenant_id)

    if config:
        print(f"\n配置详情:")
        print(f"  llm_name: {config.get('llm_name', 'N/A')}")
        print(f"  paddleocr_url: {config.get('paddleocr_url', 'N/A')}")
        print(f"  paddleocr_timeout: {config.get('paddleocr_timeout', 'N/A')}")
        print(f"  paddleocr_max_file_size: {config.get('paddleocr_max_file_size', 'N/A')}")
    else:
        print(f"\n⚠️ 未找到配置，请在 RAGFlow 中配置 PaddleOCR 模型")

    print(f"\n✅ 配置服务测试完成!")
    return True


if __name__ == "__main__":
    print("\n" + "="*60)
    print("PaddleOCR 适配器集成测试")
    print("="*60)

    success = True

    try:
        success = test_get_client_for_tenant() and success
    except Exception as e:
        print(f"❌ 客户端测试失败: {e}")
        import traceback
        traceback.print_exc()
        success = False

    try:
        success = test_config_service() and success
    except Exception as e:
        print(f"❌ 配置服务测试失败: {e}")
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
