# MinerU 配置指南

## 📖 配置说明

MinerU 配置已迁移到 **RAGFlow 租户配置系统**（`tenant_llm` 表），不再从 `settings.yaml` 读取。

## 🎯 配置方式

### 方法1: RAGFlow 管理界面配置（推荐）

1. 登录 RAGFlow 管理后台
2. 进入 **系统设置 → 模型管理 → MinerU**
3. 配置以下参数：
   - `mineru_apiserver`: MinerU FastAPI 服务地址
   - `mineru_backend`: 后端类型（pipeline/vlm-http-client）
   - `mineru_server_url`: VLM 服务器地址（可选）

### 方法2: 直接数据库配置

在 `tenant_llm` 表中添加记录：

```sql
INSERT INTO tenant_llm (
    tenant_id,
    llm_factory,
    model_type,
    llm_name,
    api_key,
    status
) VALUES (
    'your-tenant-id',
    'MinerU',
    'ocr',
    'MinerU-Default',
    '{"api_key": {"mineru_apiserver": "http://your-mineru-server:8888", "mineru_backend": "pipeline"}}',
    '1'
);
```

## 📚 配置参数说明

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `mineru_apiserver` | 是 | - | MinerU FastAPI 服务地址 |
| `mineru_backend` | 否 | `pipeline` | 后端类型：pipeline, vlm-http-client |
| `mineru_server_url` | 否 | - | VLM 服务器地址（vlm-http-client 模式需要） |

## 🔧 后端类型说明

| 后端类型 | 说明 |
|----------|------|
| `pipeline` | 通用解析，兼容性最好，推荐使用 |
| `vlm-http-client` | VLM 高级 OCR，需要配置 `mineru_server_url` |

## 📌 配置继承

- 超级管理员配置的 MinerU 模型会自动继承给新创建的用户
- 每个用户可以独立修改自己的 MinerU 配置

## 🧪 配置测试

```python
from services.knowledgebases.mineru_parse.mineru_config_service import MinerUConfigService

# 获取指定租户的配置
config = MinerUConfigService.get_mineru_config("your-tenant-id")
print(f"MinerU 服务地址: {config.get('mineru_apiserver')}")
print(f"后端类型: {config.get('mineru_backend')}")
```

## ⚠️ 注意事项

1. **配置迁移**：旧的 `settings.yaml` 中的 MinerU 配置已不再生效
2. **服务依赖**：确保 MinerU FastAPI 服务正在运行且可访问
3. **权限控制**：普通用户只能查看和使用自己的配置

## 🔗 相关文档

- [MinerU FastAPI 适配器使用指南](README_FASTAPI.md)
- [配置服务源码](mineru_config_service.py)
- [适配器源码](fastapi_adapter.py)
