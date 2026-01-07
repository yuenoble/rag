"""
KnowFlow 配置加载器

配置来源：
1. business_config.py 中定义的默认值
2. 环境变量覆盖（KNOWFLOW_ 前缀或 DOTS_ 前缀）

注意：
- MinerU/PaddleOCR 配置已迁移到 RAGFlow tenant_llm 表
- settings.yaml 已移除，不再从文件加载配置
"""

import os
import logging

from .business_config import RootConfig

logger = logging.getLogger(__name__)


def _load_dots_env_vars() -> dict:
    """从环境变量加载 DOTS 相关配置"""
    dots_env_config = {}

    # DOTS 环境变量映射
    env_mappings = {
        'DOTS_VLLM_URL': 'vllm.url',
        'DOTS_MODEL_NAME': 'vllm.model_name',
        'DOTS_TEMPERATURE': 'vllm.temperature',
        'DOTS_TOP_P': 'vllm.top_p',
        'DOTS_MAX_COMPLETION_TOKENS': 'vllm.max_completion_tokens',
    }

    for env_key, config_path in env_mappings.items():
        env_value = os.environ.get(env_key)
        if env_value is not None:
            # 类型转换
            if env_value.lower() in ["true", "false"]:
                processed_value = env_value.lower() == "true"
            elif env_value.replace('.', '').replace('-', '').isdigit():
                try:
                    processed_value = float(env_value) if '.' in env_value else int(env_value)
                except (ValueError, TypeError):
                    processed_value = env_value
            else:
                processed_value = env_value

            # 设置嵌套配置
            parts = config_path.split('.')
            d = dots_env_config
            for part in parts[:-1]:
                d = d.setdefault(part, {})
            d[parts[-1]] = processed_value

    if dots_env_config:
        return {'dots': dots_env_config}
    return {}


def load_configuration() -> RootConfig:
    """
    加载配置

    使用 business_config.py 中的默认值，支持环境变量覆盖。

    注意:
    - MinerU 配置已迁移到 RAGFlow tenant_llm 表
    - PaddleOCR 配置已迁移到 RAGFlow tenant_llm 表
    """
    config_data = {}

    # 从 DOTS 环境变量加载
    dots_env_data = _load_dots_env_vars()
    if dots_env_data:
        config_data.update(dots_env_data)

    # chunk_method 环境变量
    chunk_method = os.environ.get('KNOWFLOW_CHUNK_METHOD')
    if chunk_method:
        config_data.setdefault('app', {})['chunk_method'] = chunk_method

    # 使用 Pydantic 模型验证，自动应用默认值
    try:
        return RootConfig.model_validate(config_data)
    except Exception as e:
        logger.error(f"配置验证失败: {e}")
        raise


# 创建全局配置实例
CONFIG = load_configuration()
APP_CONFIG = CONFIG.app
EXCEL_CONFIG = CONFIG.excel
DOTS_CONFIG = CONFIG.dots

# 打印加载的配置（在开发模式下）
if os.getenv('FLASK_DEBUG', 'false').lower() == 'true':
    import json
    logger.info("--- 加载的配置 (开发模式) ---")
    logger.info(json.dumps(CONFIG.model_dump(), indent=2, default=str))
    logger.info("-----------------------------")
