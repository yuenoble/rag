#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinerU FastAPI 适配器

直接通过 FastAPI 接口处理文档，提供高性能的文档解析服务。
配置从 RAGFlow tenant_llm 表获取（基于当前用户的 tenant_id）。
"""

import os
import tempfile
import requests
import json
from typing import Optional, Callable, Dict, Any
from loguru import logger

# 导入 RAGFlow 配置服务
try:
    from .mineru_config_service import MinerUConfigService
    RAGFLOW_CONFIG_AVAILABLE = True
except ImportError:
    try:
        from services.knowledgebases.mineru_parse.mineru_config_service import MinerUConfigService
        RAGFLOW_CONFIG_AVAILABLE = True
    except ImportError:
        RAGFLOW_CONFIG_AVAILABLE = False
        logger.warning("无法导入 RAGFlow 配置服务，将使用环境变量作为备用")


class MinerUFastAPIAdapter:
    """MinerU FastAPI 适配器 - 统一配置管理版本"""
    
    def __init__(self,
                 base_url: str = "http://localhost:8888",
                 backend: str = "pipeline",
                 # VLM 配置参数
                 server_url: Optional[str] = None,
                 # Pipeline 配置参数
                 parse_method: str = "auto",
                 lang: str = "ch",
                 formula_enable: bool = True,
                 table_enable: bool = True):
        """
        初始化适配器 - 统一配置管理

        Args:
            base_url: FastAPI 服务地址
            backend: 默认后端类型
            server_url: SGLang 服务器地址（vlm-sglang-client 后端）
            parse_method: 解析方法（pipeline 后端）
            lang: 语言设置（pipeline 后端）
            formula_enable: 公式解析开关（pipeline 后端）
            table_enable: 表格解析开关（pipeline 后端）
        """
        self.base_url = base_url.rstrip('/')
        self.backend = backend
        
        # VLM 配置
        # 【改】
        self.server_url = None
        
        # Pipeline 配置
        self.parse_method = parse_method
        self.lang = lang
        self.formula_enable = formula_enable
        self.table_enable = table_enable
        
        self.session = requests.Session()

        # 【改】增加headers
        headers = {
            'X-TC-Version': '2020-10-01',
            'X-TC-Service': 'modelservice-2418',
            'X-TC-Project': '3356104273',
            'Host': 'aimodel.trinasolar.com',
            'X-TC-Action': '/v2/file_parse'
        }
        self.session.headers.update(headers)

        logger.info(f"MinerU FastAPI适配器已初始化: URL={self.base_url}, Backend={self.backend}")
        logger.info(f"VLM配置: server_url={self.server_url}")
        logger.info(f"Pipeline配置: parse_method={self.parse_method}, lang={self.lang}, formula_enable={self.formula_enable}, table_enable={self.table_enable}")
        
    def _check_server_health(self) -> bool:
        """检查 FastAPI 服务器是否可访问"""
        try:
            response = self.session.get(f"{self.base_url}/docs", timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"FastAPI 服务器不可访问: {e}")
            return False
    
    def _prepare_request_data(self, 
                             backend: str = None,
                             parse_method: str = None,
                             lang: str = None, 
                             formula_enable: bool = None,
                             table_enable: bool = None,
                             server_url: Optional[str] = None,
                             **kwargs) -> Dict[str, Any]:
        """准备请求数据 - 使用适配器配置作为默认值，匹配curl请求格式"""
        backend = backend or self.backend
        
        data = {
            'backend': backend,
            'parse_method': parse_method or self.parse_method,
            'lang_list': lang or self.lang,
            'formula_enable': formula_enable if formula_enable is not None else self.formula_enable,
            'table_enable': table_enable if table_enable is not None else self.table_enable,
            'return_md': True,
            'return_middle_json': True,
            'return_images': True
        }
        
        # 添加特定后端参数，优先使用传入参数，否则使用适配器配置
        if backend == 'vlm-http-client':
            final_server_url = server_url or self.server_url
            if final_server_url:
                data['server_url'] = final_server_url
                logger.info(f"使用 vlm-http-client server_url: {final_server_url}")
            else:
                logger.warning("vlm-http-client 后端需要 server_url 参数，但未配置")
                
        # 注意：pipeline 配置已经在上面设置了，不需要重复设置
        logger.info(f"使用配置: parse_method={data['parse_method']}, lang_list={data['lang_list']}, formula_enable={data['formula_enable']}, table_enable={data['table_enable']}")
        
        # 合并额外参数，允许用户覆盖默认设置
        data.update(kwargs)
        return data
    
    def process_file(self,
                    file_path: str,
                    update_progress: Optional[Callable] = None,
                    backend: str = None,
                    **kwargs) -> Dict[str, Any]:
        """
        处理文件的主要接口 - 简化版本，自动使用适配器配置
        
        Args:
            file_path: 文件路径（支持PDF、Office文档、URL等）
            update_progress: 进度回调函数
            backend: 指定后端类型（可选，覆盖适配器默认值）
            **kwargs: 其他参数（可选，覆盖适配器配置）
            
        Returns:
            Dict: 处理结果
        """
        if update_progress:
            update_progress(0.1, "开始连接 FastAPI 服务")
            
        # 检查服务器健康状态
        if not self._check_server_health():
            raise Exception(f"FastAPI 服务器不可访问: {self.base_url}")
            
        if update_progress:
            update_progress(0.15, "检查文件格式")
            
        # 检查文件是否存在（对于本地文件）
        if not file_path.startswith(("http://", "https://")) and not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        try:
            # 验证输入文件是PDF格式
            if not file_path.lower().endswith('.pdf'):
                raise Exception(f"KnowFlow Server 期望接收PDF格式文件，但收到: {file_path}")

            logger.info(f"处理PDF文件: {file_path}")

            if update_progress:
                update_progress(0.2, "PDF文件验证完成")
                update_progress(0.3, f"开始处理文档")

            # 准备请求数据（自动使用适配器配置）
            data = self._prepare_request_data(backend=backend, **kwargs)

            # 发送请求
            with open(file_path, 'rb') as f:
                files = {'files': (os.path.basename(file_path), f, 'application/pdf')}
                response = self.session.post(
                    f"{self.base_url}/file_parse",
                    files=files,
                    data=data
                )
                
            if response.status_code == 200:
                result = response.json()
                
                if update_progress:
                    update_progress(0.8, "FastAPI 处理完成")
                    
                # 添加处理信息
                result['_adapter_info'] = {
                    'backend_used': backend or self.backend,
                    'file_processed': os.path.basename(file_path),
                    'adapter_version': '2.2.0',  # 更新版本号
                    'processing_mode': 'fastapi_direct_pdf'
                }
                
                if update_progress:
                    update_progress(1.0, "处理完成")
                    
                return result
            else:
                error_msg = f"FastAPI 请求失败: {response.status_code} - {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
                
        except requests.exceptions.Timeout:
            error_msg = "FastAPI 请求超时"
            logger.error(error_msg)
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"FastAPI 请求失败: {str(e)}"
            logger.error(error_msg)
            raise Exception(error_msg)
        # 不需要清理，因为不创建临时文件


# 全局适配器实例（按 tenant_id 缓存）
_tenant_adapters: Dict[str, MinerUFastAPIAdapter] = {}
_global_adapter = None  # 环境变量配置的适配器


def get_adapter_for_tenant(tenant_id: str) -> MinerUFastAPIAdapter:
    """
    获取指定租户的适配器实例

    从 RAGFlow tenant_llm 表获取 MinerU 配置

    Args:
        tenant_id: 租户 ID（user_id = tenant_id）

    Returns:
        MinerUFastAPIAdapter: 适配器实例
    """
    global _tenant_adapters

    # 检查缓存
    if tenant_id and tenant_id in _tenant_adapters:
        return _tenant_adapters[tenant_id]

    # 从 RAGFlow tenant_llm 表获取配置
    config = None
    if RAGFLOW_CONFIG_AVAILABLE and tenant_id:
        config = MinerUConfigService.get_mineru_config(tenant_id)

    if config and config.get('mineru_apiserver'):
        # 使用 RAGFlow 配置
        fastapi_url = config['mineru_apiserver']
        backend = config.get('mineru_backend', 'pipeline')
        server_url = config.get('mineru_server_url', '')

        # Pipeline 默认配置（RAGFlow 当前不存储这些参数）
        parse_method = 'auto'
        lang = 'ch'
        formula_enable = True
        table_enable = True

        logger.info(f"从 RAGFlow tenant_llm 表加载 MinerU 配置: tenant_id={tenant_id}, url={fastapi_url}")
    else:
        # 环境变量备用方案
        logger.warning(f"RAGFlow 配置不可用 (tenant_id={tenant_id})，使用环境变量")
        fastapi_url = os.environ.get('MINERU_FASTAPI_URL', 'http://localhost:8888')
        backend = os.environ.get('MINERU_FASTAPI_BACKEND', 'pipeline')
        server_url = os.environ.get('MINERU_VLM_HTTP_SERVER_URL', '')
        parse_method = os.environ.get('MINERU_PARSE_METHOD', 'auto')
        lang = os.environ.get('MINERU_LANG', 'ch')
        formula_enable = os.environ.get('MINERU_FORMULA_ENABLE', 'true').lower() == 'true'
        table_enable = os.environ.get('MINERU_TABLE_ENABLE', 'true').lower() == 'true'

    adapter = MinerUFastAPIAdapter(
        base_url=fastapi_url,
        backend=backend,
        server_url=server_url,
        parse_method=parse_method,
        lang=lang,
        formula_enable=formula_enable,
        table_enable=table_enable
    )

    # 缓存适配器
    if tenant_id:
        _tenant_adapters[tenant_id] = adapter

    return adapter


def get_global_adapter() -> MinerUFastAPIAdapter:
    """
    获取全局适配器实例

    优先从 Flask g.current_user_id 获取 tenant_id，然后从 RAGFlow tenant_llm 表获取配置。
    如果无法获取 tenant_id，则使用环境变量配置。
    """
    # 尝试从 Flask 上下文获取当前用户
    tenant_id = None
    try:
        from flask import g
        tenant_id = getattr(g, 'current_user_id', None)
    except (ImportError, RuntimeError):
        # 不在 Flask 请求上下文中
        pass

    if tenant_id:
        logger.debug(f"使用当前用户的 MinerU 配置: tenant_id={tenant_id}")
        return get_adapter_for_tenant(tenant_id)

    # 无法获取 tenant_id，使用环境变量配置
    global _global_adapter
    if _global_adapter is None:
        logger.warning("无法获取当前用户 tenant_id，使用环境变量配置")
        fastapi_url = os.environ.get('MINERU_FASTAPI_URL', 'http://localhost:8888')
        backend = os.environ.get('MINERU_FASTAPI_BACKEND', 'pipeline')
        server_url = os.environ.get('MINERU_VLM_HTTP_SERVER_URL', '')
        parse_method = os.environ.get('MINERU_PARSE_METHOD', 'auto')
        lang = os.environ.get('MINERU_LANG', 'ch')
        formula_enable = os.environ.get('MINERU_FORMULA_ENABLE', 'true').lower() == 'true'
        table_enable = os.environ.get('MINERU_TABLE_ENABLE', 'true').lower() == 'true'

        _global_adapter = MinerUFastAPIAdapter(
            base_url=fastapi_url,
            backend=backend,
            server_url=server_url,
            parse_method=parse_method,
            lang=lang,
            formula_enable=formula_enable,
            table_enable=table_enable
        )

    return _global_adapter


def configure_adapter(base_url: str = None,
                     backend: str = None,
                     server_url: str = None,
                     parse_method: str = None,
                     lang: str = None,
                     formula_enable: bool = None,
                     table_enable: bool = None,
                     tenant_id: str = None):
    """
    配置适配器

    Args:
        base_url: FastAPI 服务地址
        backend: 后端类型
        server_url: VLM 服务器地址
        parse_method: 解析方法
        lang: 语言
        formula_enable: 公式解析开关
        table_enable: 表格解析开关
        tenant_id: 租户ID（可选，指定则配置该租户的适配器）
    """
    global _global_adapter, _tenant_adapters

    # 默认值
    current_url = os.environ.get('MINERU_FASTAPI_URL', 'http://localhost:8888')
    current_backend = os.environ.get('MINERU_FASTAPI_BACKEND', 'pipeline')
    current_server_url = os.environ.get('MINERU_VLM_HTTP_SERVER_URL', '')
    current_parse_method = os.environ.get('MINERU_PARSE_METHOD', 'auto')
    current_lang = os.environ.get('MINERU_LANG', 'ch')
    current_formula_enable = os.environ.get('MINERU_FORMULA_ENABLE', 'true').lower() == 'true'
    current_table_enable = os.environ.get('MINERU_TABLE_ENABLE', 'true').lower() == 'true'

    adapter = MinerUFastAPIAdapter(
        base_url=base_url or current_url,
        backend=backend or current_backend,
        server_url=server_url or current_server_url,
        parse_method=parse_method or current_parse_method,
        lang=lang or current_lang,
        formula_enable=formula_enable if formula_enable is not None else current_formula_enable,
        table_enable=table_enable if table_enable is not None else current_table_enable
    )

    if tenant_id:
        _tenant_adapters[tenant_id] = adapter
        logger.info(f"FastAPI 适配器配置已更新 (tenant_id={tenant_id})")
    else:
        _global_adapter = adapter
        logger.info("FastAPI 适配器配置已更新 (global)")


def test_adapter_connection(base_url: str = None) -> Dict[str, Any]:
    """测试适配器连接"""
    if base_url:
        test_url = base_url
    else:
        adapter = get_global_adapter()
        test_url = adapter.base_url
    
    try:
        response = requests.get(f"{test_url.rstrip('/')}/docs", timeout=10)
        if response.status_code == 200:
            return {
                'status': 'success',
                'url': test_url,
                'message': 'FastAPI 服务可访问'
            }
        else:
            return {
                'status': 'error',
                'url': test_url,
                'message': f'服务响应异常: {response.status_code}'
            }
    except Exception as e:
        return {
            'status': 'error',
            'url': test_url,
            'message': f'连接失败: {str(e)}'
        }


def get_adapter_config_info() -> Dict[str, Any]:
    """获取当前适配器配置信息"""
    adapter = get_global_adapter()

    # 尝试获取 tenant_id
    tenant_id = None
    config_source = 'environment_variables'
    try:
        from flask import g
        tenant_id = getattr(g, 'current_user_id', None)
        if tenant_id and RAGFLOW_CONFIG_AVAILABLE:
            config = MinerUConfigService.get_mineru_config(tenant_id)
            if config and config.get('mineru_apiserver'):
                config_source = 'ragflow_tenant_llm'
    except (ImportError, RuntimeError):
        pass

    return {
        'fastapi_config': {
            'base_url': adapter.base_url,
            'backend': adapter.backend
        },
        'vlm_config': {
            'server_url': adapter.server_url
        },
        'pipeline_config': {
            'parse_method': adapter.parse_method,
            'lang': adapter.lang,
            'formula_enable': adapter.formula_enable,
            'table_enable': adapter.table_enable
        },
        'tenant_id': tenant_id,
        'config_source': config_source
    } 