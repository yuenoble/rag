#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinerU 配置服务

从 RAGFlow tenant_llm 表获取 MinerU 模型配置参数。
"""

import json
import logging
from typing import Optional, Dict, Any, List

from database import get_db_connection

logger = logging.getLogger(__name__)


class MinerUConfigService:
    """从 RAGFlow tenant_llm 表获取 MinerU 配置"""

    @classmethod
    def get_mineru_config(cls, tenant_id: str, llm_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        获取 MinerU 配置

        Args:
            tenant_id: 租户 ID（在 RAGFlow 中 user_id = tenant_id）
            llm_name: 可选的模型名称，如不指定则返回第一个可用的 MinerU 配置

        Returns:
            MinerU 配置字典，包含：
            - llm_name: 模型名称
            - mineru_apiserver: MinerU API 服务器地址
            - mineru_backend: 处理后端类型 (pipeline/vlm-http-client)
            - mineru_server_url: VLM 服务器 URL 地址
            - mineru_output_dir: 输出目录
            - mineru_delete_output: 是否删除输出
        """
        if not tenant_id:
            logger.warning("tenant_id is required to get MinerU config")
            return None

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:
            if llm_name:
                query = """
                    SELECT api_key, llm_name
                    FROM tenant_llm
                    WHERE tenant_id = %s
                      AND llm_factory = 'MinerU'
                      AND model_type = 'ocr'
                      AND llm_name = %s
                      AND status = '1'
                    LIMIT 1
                """
                cursor.execute(query, (tenant_id, llm_name))
            else:
                query = """
                    SELECT api_key, llm_name
                    FROM tenant_llm
                    WHERE tenant_id = %s
                      AND llm_factory = 'MinerU'
                      AND model_type = 'ocr'
                      AND status = '1'
                    ORDER BY llm_name
                    LIMIT 1
                """
                cursor.execute(query, (tenant_id,))

            row = cursor.fetchone()
            if not row:
                logger.debug(f"No MinerU config found for tenant {tenant_id}")
                return None

            # 解析 api_key JSON
            config = cls._parse_api_key(row.get('api_key', '{}'))

            result = {
                'llm_name': row['llm_name'],
                'mineru_apiserver': config.get('mineru_apiserver', ''),
                'mineru_backend': config.get('mineru_backend', 'pipeline'),
                'mineru_server_url': config.get('mineru_server_url', ''),
                'mineru_output_dir': config.get('mineru_output_dir', ''),
                'mineru_delete_output': config.get('mineru_delete_output', '1'),
            }

            logger.info(f"Loaded MinerU config for tenant {tenant_id}: llm_name={result['llm_name']}, "
                       f"apiserver={result['mineru_apiserver']}, backend={result['mineru_backend']}")

            return result

        except Exception as e:
            logger.error(f"Failed to get MinerU config for tenant {tenant_id}: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def list_mineru_models(cls, tenant_id: str) -> List[Dict[str, Any]]:
        """
        列出租户的所有 MinerU 模型配置

        Args:
            tenant_id: 租户 ID

        Returns:
            MinerU 模型配置列表
        """
        if not tenant_id:
            logger.warning("tenant_id is required to list MinerU models")
            return []

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:
            query = """
                SELECT llm_name, api_key, status
                FROM tenant_llm
                WHERE tenant_id = %s
                  AND llm_factory = 'MinerU'
                  AND model_type = 'ocr'
                ORDER BY llm_name
            """
            cursor.execute(query, (tenant_id,))
            rows = cursor.fetchall()

            results = []
            for row in rows:
                config = cls._parse_api_key(row.get('api_key', '{}'))
                results.append({
                    'llm_name': row['llm_name'],
                    'status': row['status'],
                    'mineru_apiserver': config.get('mineru_apiserver', ''),
                    'mineru_backend': config.get('mineru_backend', 'pipeline'),
                    'mineru_server_url': config.get('mineru_server_url', ''),
                })

            logger.debug(f"Found {len(results)} MinerU models for tenant {tenant_id}")
            return results

        except Exception as e:
            logger.error(f"Failed to list MinerU models for tenant {tenant_id}: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def _parse_api_key(cls, api_key_raw: str) -> Dict[str, Any]:
        """
        解析 api_key JSON 字段

        支持两种格式：
        1. 新格式: {"api_key": {"mineru_apiserver": "...", ...}}
        2. 旧格式: {"MINERU_APISERVER": "...", ...}
        """
        if not api_key_raw:
            return {}

        try:
            api_key_data = json.loads(api_key_raw)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse api_key JSON: {e}")
            return {}

        if not isinstance(api_key_data, dict):
            return {}

        # 新格式：嵌套在 api_key 字段中
        if 'api_key' in api_key_data and isinstance(api_key_data['api_key'], dict):
            return api_key_data['api_key']

        # 旧格式：直接是大写的环境变量名
        # 转换为小写格式
        result = {}
        key_mapping = {
            'MINERU_APISERVER': 'mineru_apiserver',
            'MINERU_BACKEND': 'mineru_backend',
            'MINERU_SERVER_URL': 'mineru_server_url',
            'MINERU_OUTPUT_DIR': 'mineru_output_dir',
            'MINERU_DELETE_OUTPUT': 'mineru_delete_output',
        }

        for old_key, new_key in key_mapping.items():
            if old_key in api_key_data:
                result[new_key] = api_key_data[old_key]

        # 如果旧格式也没有，直接返回原数据（可能已经是小写格式）
        if not result:
            return api_key_data

        return result


def get_current_tenant_mineru_config(llm_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    获取当前请求用户的 MinerU 配置（便捷函数）

    Args:
        llm_name: 可选的模型名称

    Returns:
        MinerU 配置字典
    """
    try:
        from flask import g
        tenant_id = getattr(g, 'current_user_id', None)
        if not tenant_id:
            logger.warning("No current user found in request context")
            return None
        return MinerUConfigService.get_mineru_config(tenant_id, llm_name)
    except (ImportError, RuntimeError):
        logger.warning("Not in Flask request context")
        return None
