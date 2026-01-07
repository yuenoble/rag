#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PaddleOCR 配置服务

从 RAGFlow tenant_llm 表获取 PaddleOCR 模型配置参数。
"""

import json
import logging
from typing import Optional, Dict, Any, List

from database import get_db_connection

logger = logging.getLogger(__name__)


class PaddleOCRConfigService:
    """从 RAGFlow tenant_llm 表获取 PaddleOCR 配置"""

    @classmethod
    def get_paddleocr_config(cls, tenant_id: str, llm_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        获取 PaddleOCR 配置

        Args:
            tenant_id: 租户 ID（在 RAGFlow 中 user_id = tenant_id）
            llm_name: 可选的模型名称，如不指定则返回第一个可用的 PaddleOCR 配置

        Returns:
            PaddleOCR 配置字典，包含：
            - llm_name: 模型名称
            - paddleocr_url: PaddleOCR API 服务器地址
            - paddleocr_timeout: 请求超时时间（秒）
            - paddleocr_max_file_size: 最大文件大小（MB）
        """
        if not tenant_id:
            logger.warning("tenant_id is required to get PaddleOCR config")
            return None

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:
            if llm_name:
                query = """
                    SELECT api_key, llm_name
                    FROM tenant_llm
                    WHERE tenant_id = %s
                      AND llm_factory = 'PaddleOCR'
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
                      AND llm_factory = 'PaddleOCR'
                      AND model_type = 'ocr'
                      AND status = '1'
                    ORDER BY llm_name
                    LIMIT 1
                """
                cursor.execute(query, (tenant_id,))

            row = cursor.fetchone()
            if not row:
                logger.debug(f"No PaddleOCR config found for tenant {tenant_id}")
                return None

            # 解析 api_key JSON
            config = cls._parse_api_key(row.get('api_key', '{}'))

            result = {
                'llm_name': row['llm_name'],
                'paddleocr_url': config.get('paddleocr_url', ''),
                # 默认值来自原 settings.yaml: timeout=30000秒, max_file_size=5000MB
                'paddleocr_timeout': int(config.get('paddleocr_timeout', 30000)),
                'paddleocr_max_file_size': int(config.get('paddleocr_max_file_size', 5000)),
            }

            logger.info(f"Loaded PaddleOCR config for tenant {tenant_id}: llm_name={result['llm_name']}, "
                       f"url={result['paddleocr_url']}, timeout={result['paddleocr_timeout']}")

            return result

        except Exception as e:
            logger.error(f"Failed to get PaddleOCR config for tenant {tenant_id}: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def list_paddleocr_models(cls, tenant_id: str) -> List[Dict[str, Any]]:
        """
        列出租户的所有 PaddleOCR 模型配置

        Args:
            tenant_id: 租户 ID

        Returns:
            PaddleOCR 模型配置列表
        """
        if not tenant_id:
            logger.warning("tenant_id is required to list PaddleOCR models")
            return []

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:
            query = """
                SELECT llm_name, api_key, status
                FROM tenant_llm
                WHERE tenant_id = %s
                  AND llm_factory = 'PaddleOCR'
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
                    'paddleocr_url': config.get('paddleocr_url', ''),
                    # 默认值来自原 settings.yaml: timeout=30000秒, max_file_size=5000MB
                    'paddleocr_timeout': int(config.get('paddleocr_timeout', 30000)),
                    'paddleocr_max_file_size': int(config.get('paddleocr_max_file_size', 5000)),
                })

            logger.debug(f"Found {len(results)} PaddleOCR models for tenant {tenant_id}")
            return results

        except Exception as e:
            logger.error(f"Failed to list PaddleOCR models for tenant {tenant_id}: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    @classmethod
    def _parse_api_key(cls, api_key_raw: str) -> Dict[str, Any]:
        """
        解析 api_key JSON 字段

        支持两种格式：
        1. 新格式: {"api_key": {"paddleocr_url": "...", ...}}
        2. 旧格式: {"PADDLEOCR_URL": "...", ...}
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
            'PADDLEOCR_URL': 'paddleocr_url',
            'PADDLEOCR_TIMEOUT': 'paddleocr_timeout',
            'PADDLEOCR_MAX_FILE_SIZE': 'paddleocr_max_file_size',
        }

        for old_key, new_key in key_mapping.items():
            if old_key in api_key_data:
                result[new_key] = api_key_data[old_key]

        # 如果旧格式也没有，直接返回原数据（可能已经是小写格式）
        if not result:
            return api_key_data

        return result


def get_current_tenant_paddleocr_config(llm_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    获取当前请求用户的 PaddleOCR 配置（便捷函数）

    Args:
        llm_name: 可选的模型名称

    Returns:
        PaddleOCR 配置字典
    """
    try:
        from flask import g
        tenant_id = getattr(g, 'current_user_id', None)
        if not tenant_id:
            logger.warning("No current user found in request context")
            return None
        return PaddleOCRConfigService.get_paddleocr_config(tenant_id, llm_name)
    except (ImportError, RuntimeError):
        logger.warning("Not in Flask request context")
        return None
