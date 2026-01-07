# KnowFlow License 授权系统

## 概述

KnowFlow 需要有效的 License 文件才能启动。License 验证功能包括：
- RSA 签名验证（防篡改）
- 有效期检查
- 机器指纹绑定（可选）
- 功能和用量限制

## License 文件位置

将 `knowflow.license` 文件放置到以下任一位置：

| 优先级 | 路径 | 说明 |
|--------|------|------|
| 1 | `$KNOWFLOW_LICENSE_PATH` | 环境变量指定路径 |
| 2 | `/app/docker/knowflow.license` | Docker 容器内 |
| 3 | `/ragflow/docker/knowflow.license` | Docker 挂载路径 |
| 4 | `{project_root}/docker/knowflow.license` | 项目相对路径 |

## 验证 License

启动 KnowFlow Server 后，License 会自动验证。

**无有效 License 时，服务将拒绝启动**：
```
✗ License 验证失败: not_found - License 文件不存在
请将有效的 License 文件放置到 docker/knowflow.license
或设置环境变量 KNOWFLOW_LICENSE_PATH 指定 License 文件路径
```

可通过 API 查看 License 状态：
```bash
curl http://localhost:5000/api/v1/license/status
```

---

## API 接口

### 获取 License 状态

```http
GET /api/v1/license/status
```

**响应示例：**

```json
{
  "code": 0,
  "data": {
    "license_id": "uuid-xxx",
    "customer_name": "ABC公司",
    "customer_email": "admin@abc.com",
    "issue_date": "2025-01-01T00:00:00",
    "valid_from": "2025-01-01T00:00:00",
    "valid_until": "2025-12-31T00:00:00",
    "days_remaining": 365,
    "max_users": -1,
    "max_knowledge_bases": -1,
    "max_documents": -1,
    "max_storage_gb": -1,
    "features": {
      "knowledge_base": true,
      "vision_enhancement": true
    },
    "edition": "professional",
    "status": "valid",
    "status_message": "License 有效",
    "is_valid": true
  },
  "message": "获取 License 状态成功"
}
```

### 重新加载 License

```http
POST /api/v1/license/reload
Authorization: Bearer <token>
```

### 获取机器指纹

```http
GET /api/v1/license/machine-fingerprint
```

用于获取当前机器指纹，申请绑定机器的 License 时需要提供。

### 健康检查

```http
GET /health
```

返回服务状态，包含 License 信息。

---

## License 状态

| 状态 | 说明 |
|------|------|
| `valid` | 有效 |
| `expired` | 已过期 |
| `not_found` | 文件不存在 |
| `invalid_signature` | 签名无效（可能被篡改） |
| `invalid_format` | 格式错误 |
| `machine_mismatch` | 机器不匹配 |
| `not_yet_valid` | 尚未生效 |

---

## 版本功能

| 功能 | Professional | Enterprise |
|------|:------------:|:----------:|
| 知识库管理 | ✓ | ✓ |
| 文档解析 | ✓ | ✓ |
| 对话问答 | ✓ | ✓ |
| 搜索检索 | ✓ | ✓ |
| 图片理解增强 | ✓ | ✓ |
| 视频解析 | ✓ | ✓ |
| 高级分块方法 | ✓ | ✓ |
| API 访问 | ✓ | ✓ |
| 多租户 | - | ✓ |
| SSO 单点登录 | - | ✓ |
| 审计日志 | - | ✓ |

---

## 代码集成

### 检查 License 有效性

```python
from license import is_license_valid, get_license_manager

# 方式1：快捷函数
if is_license_valid():
    print("License 有效")

# 方式2：获取详细信息
license_mgr = get_license_manager()
info = license_mgr.get_license_info()

print(f"版本: {info.edition}")
print(f"剩余天数: {info.days_remaining()}")
```

### 检查功能是否启用

```python
from license import is_feature_enabled

if is_feature_enabled("vision_enhancement"):
    # 执行图片理解增强
    pass
```

### 检查用量限制

```python
from license import get_license_manager

license_mgr = get_license_manager()

# 检查是否可以创建更多用户
if license_mgr.check_limit("users", current_users):
    # 可以创建
    pass
```

---

## 故障排除

### License 未找到

```
License 验证失败: not_found
```

**解决**：联系管理员获取 License 文件，放置到正确路径

### 签名验证失败

```
License 签名验证失败，可能被篡改
```

**解决**：License 文件可能被修改，请联系管理员重新获取

### License 已过期

```
License 验证失败: expired
```

**解决**：联系管理员续期 License

### 机器不匹配

```
License 与当前机器不匹配
```

**解决**：
1. 获取当前机器指纹：`GET /api/v1/license/machine-fingerprint`
2. 联系管理员申请新的 License
