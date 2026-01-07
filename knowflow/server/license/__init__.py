#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KnowFlow License 授权模块

提供离线 License 验证功能：
- License 文件读取和验证
- RSA 签名验证（防篡改）
- 功能和用量限制检查
"""

from .license_manager import (
    LicenseManager,
    LicenseStatus,
    LicenseError,
    LicenseInfo,
    get_license_manager,
    is_license_valid,
    is_feature_enabled
)
from .license_validator import (
    LicenseValidator,
    validate_license,
    get_machine_fingerprint
)

__all__ = [
    # 管理器
    'LicenseManager',
    'LicenseStatus',
    'LicenseError',
    'LicenseInfo',
    'get_license_manager',
    'is_license_valid',
    'is_feature_enabled',
    # 验证器
    'LicenseValidator',
    'validate_license',
    'get_machine_fingerprint'
]
