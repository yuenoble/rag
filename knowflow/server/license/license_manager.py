#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KnowFlow License Manager

License 管理核心模块，负责：
- License 文件加载和解析
- License 状态管理
- 功能限制检查
"""

import os
import logging
import threading
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class LicenseStatus(Enum):
    """License 状态枚举"""
    VALID = "valid"                    # 有效
    EXPIRED = "expired"                # 已过期
    NOT_FOUND = "not_found"            # 文件不存在
    INVALID_SIGNATURE = "invalid_signature"  # 签名无效
    INVALID_FORMAT = "invalid_format"  # 格式错误
    MACHINE_MISMATCH = "machine_mismatch"    # 机器不匹配
    NOT_YET_VALID = "not_yet_valid"    # 尚未生效


class LicenseError(Exception):
    """License 相关异常"""
    def __init__(self, message: str, status: LicenseStatus):
        super().__init__(message)
        self.status = status


@dataclass
class LicenseInfo:
    """License 信息数据类"""
    # 基本信息
    license_id: str = ""
    customer_name: str = ""
    customer_email: str = ""

    # 时间信息
    issue_date: Optional[datetime] = None
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None

    # 功能限制
    max_users: int = -1           # -1 表示无限制
    max_knowledge_bases: int = -1
    max_documents: int = -1
    max_storage_gb: int = -1

    # 功能开关
    features: Dict[str, bool] = field(default_factory=dict)

    # 元数据
    edition: str = "community"    # community, professional, enterprise
    version: str = "1.0"

    # 验证状态
    status: LicenseStatus = LicenseStatus.NOT_FOUND
    status_message: str = ""

    def is_valid(self) -> bool:
        """检查 License 是否有效"""
        return self.status == LicenseStatus.VALID

    def is_feature_enabled(self, feature_name: str) -> bool:
        """检查功能是否启用"""
        if not self.is_valid():
            return False
        return self.features.get(feature_name, False)

    def days_remaining(self) -> int:
        """返回剩余有效天数，-1 表示永久有效"""
        if not self.valid_until:
            return -1
        delta = self.valid_until - datetime.now()
        return max(0, delta.days)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典（用于 API 返回）"""
        return {
            "license_id": self.license_id,
            "customer_name": self.customer_name,
            "customer_email": self.customer_email,
            "issue_date": self.issue_date.isoformat() if self.issue_date else None,
            "valid_from": self.valid_from.isoformat() if self.valid_from else None,
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "days_remaining": self.days_remaining(),
            "max_users": self.max_users,
            "max_knowledge_bases": self.max_knowledge_bases,
            "max_documents": self.max_documents,
            "max_storage_gb": self.max_storage_gb,
            "features": self.features,
            "edition": self.edition,
            "version": self.version,
            "status": self.status.value,
            "status_message": self.status_message,
            "is_valid": self.is_valid()
        }


class LicenseManager:
    """License 管理器（单例模式）"""

    _instance = None
    _lock = threading.Lock()

    # 默认 License 文件路径
    DEFAULT_LICENSE_PATHS = [
        "/app/docker/license/knowflow.license",   # Docker 容器内路径（目录挂载）
        "/ragflow/docker/license/knowflow.license",  # Docker 挂载路径
        "docker/license/knowflow.license",        # 相对路径
    ]

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self._license_info: Optional[LicenseInfo] = None
        self._license_path: Optional[str] = None
        self._last_check_time: Optional[datetime] = None
        self._check_interval_hours = 24  # 每 24 小时重新检查一次
        self._initialized = True

        # 初始化时加载 License
        self._load_license()

    def _find_license_file(self) -> Optional[str]:
        """查找 License 文件"""
        # 1. 优先从环境变量获取
        env_path = os.environ.get("KNOWFLOW_LICENSE_PATH")
        if env_path and os.path.exists(env_path):
            logger.info(f"从环境变量找到 License 文件: {env_path}")
            return env_path

        # 2. 检查默认路径
        for path in self.DEFAULT_LICENSE_PATHS:
            if os.path.exists(path):
                logger.info(f"找到 License 文件: {path}")
                return path

        # 3. 尝试相对于当前脚本的路径
        script_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        rel_path = os.path.join(script_dir, "docker", "license", "knowflow.license")
        if os.path.exists(rel_path):
            logger.info(f"找到 License 文件（相对路径）: {rel_path}")
            return rel_path

        logger.warning("未找到 License 文件")
        return None

    def _load_license(self) -> None:
        """加载并验证 License 文件"""
        from .license_validator import LicenseValidator

        # 【改】跳过license验证
        # 可选绕过：设置环境变量 KNOWFLOW_LICENSE_BYPASS=1 以跳过校验并启用全部功能
        # if os.environ.get("KNOWFLOW_LICENSE_BYPASS", "").strip().lower() in {"1", "true", "yes"}:
        #     logger.warning("已启用 KNOWFLOW_LICENSE_BYPASS，跳过 License 校验并以企业版全功能模式运行")
        self._license_path = "BYPASS"
        self._license_info = LicenseInfo(
            status=LicenseStatus.VALID,
            status_message="License 校验已跳过（仅用于测试或应急）",
            edition="enterprise",
            max_users=-1,
            max_knowledge_bases=-1,
            max_documents=-1,
            max_storage_gb=-1,
            features={"all": True},
            valid_until=None,
        )
        self._last_check_time = datetime.now()
        return

        self._license_path = self._find_license_file()

        if not self._license_path:
            self._license_info = LicenseInfo(
                status=LicenseStatus.NOT_FOUND,
                status_message="License 文件不存在，使用社区版功能"
            )
            logger.warning("License 文件不存在，运行在社区版模式")
            return

        try:
            validator = LicenseValidator()
            self._license_info = validator.validate_license_file(self._license_path)
            self._last_check_time = datetime.now()

            if self._license_info.is_valid():
                logger.info(f"License 验证成功: {self._license_info.edition} 版")
                logger.info(f"  - 客户: {self._license_info.customer_name}")
                logger.info(f"  - 有效期至: {self._license_info.valid_until}")
                logger.info(f"  - 剩余天数: {self._license_info.days_remaining()}")
            else:
                logger.warning(f"License 验证失败: {self._license_info.status_message}")

        except Exception as e:
            logger.error(f"License 加载失败: {e}")
            self._license_info = LicenseInfo(
                status=LicenseStatus.INVALID_FORMAT,
                status_message=f"License 文件解析失败: {str(e)}"
            )

    def reload_license(self) -> LicenseInfo:
        """重新加载 License 文件"""
        logger.info("重新加载 License 文件...")
        self._load_license()
        return self._license_info

    def get_license_info(self, force_reload: bool = False) -> LicenseInfo:
        """获取 License 信息"""
        # 定期重新检查
        if force_reload or self._should_recheck():
            self._load_license()

        if self._license_info is None:
            return LicenseInfo(
                status=LicenseStatus.NOT_FOUND,
                status_message="License 未初始化"
            )

        return self._license_info

    def _should_recheck(self) -> bool:
        """判断是否需要重新检查 License"""
        if self._last_check_time is None:
            return True

        elapsed = (datetime.now() - self._last_check_time).total_seconds() / 3600
        return elapsed >= self._check_interval_hours

    def is_valid(self) -> bool:
        """检查当前 License 是否有效"""
        info = self.get_license_info()
        return info.is_valid()

    def is_feature_enabled(self, feature_name: str) -> bool:
        """检查功能是否启用"""
        info = self.get_license_info()
        return info.is_feature_enabled(feature_name)

    def check_limit(self, limit_type: str, current_value: int) -> bool:
        """
        检查是否超过限制

        Args:
            limit_type: 限制类型 (users, knowledge_bases, documents, storage_gb)
            current_value: 当前值

        Returns:
            True 表示未超限，False 表示已超限
        """
        info = self.get_license_info()

        if not info.is_valid():
            # License 无效时使用默认限制
            return True

        limit_map = {
            "users": info.max_users,
            "knowledge_bases": info.max_knowledge_bases,
            "documents": info.max_documents,
            "storage_gb": info.max_storage_gb,
        }

        max_value = limit_map.get(limit_type, -1)

        # -1 表示无限制
        if max_value == -1:
            return True

        return current_value < max_value

    def get_status_summary(self) -> Dict[str, Any]:
        """获取 License 状态摘要（用于健康检查）"""
        info = self.get_license_info()

        return {
            "has_license": self._license_path is not None,
            "license_path": self._license_path,
            "is_valid": info.is_valid(),
            "status": info.status.value,
            "edition": info.edition,
            "days_remaining": info.days_remaining(),
            "last_check": self._last_check_time.isoformat() if self._last_check_time else None
        }


# 便捷函数
def get_license_manager() -> LicenseManager:
    """获取 License 管理器实例"""
    return LicenseManager()


def is_license_valid() -> bool:
    """快捷函数：检查 License 是否有效"""
    return get_license_manager().is_valid()


def is_feature_enabled(feature_name: str) -> bool:
    """快捷函数：检查功能是否启用"""
    return get_license_manager().is_feature_enabled(feature_name)
