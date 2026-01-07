#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
KnowFlow License Validator

License 验证模块，负责：
- AES 解密
- RSA 签名验证
- License 数据解析
- 有效期检查
- 机器指纹匹配（可选）
"""

import json
import base64
import hashlib
import logging
import uuid
import platform
import subprocess
from datetime import datetime
from typing import Optional, Dict

from .license_manager import LicenseInfo, LicenseStatus

logger = logging.getLogger(__name__)


class LicenseValidator:
    """License 验证器"""

    # KnowFlow 公钥（用于验证签名）
    PUBLIC_KEY = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAyjtd1u+rq+UtrDUbEKWy
v0Y7kiVWw5i94/qmsTF5DKjJX31dMmtRopvHHA2bcR035SMNHreklzbMaccU2ljA
Ip4SAzv0XaOyXK1T3XTbQ65/7bb/Sd9liGFiFwxvR1IauXpmnyKx/V3MlvsKE3zD
QpXarpj7NXXHq4CWRnnh7ik6/Rpa8KAhv2vzMPceYLRSywJAkpleZv91xE6dS+lb
8A9u0QWPDbGJcQmRc4xddMQxY/QXnJHn2z6vgGLjCglXeDgfmBQW9cMqTzFit6NL
GGRsK+PkfA54CtR/hkxoNMP1nVitoa/+hYSfgccOENUbZXQcU+vkq15rpORULZoI
ZQIDAQAB
-----END PUBLIC KEY-----"""

    # AES 加密密钥（32 字节，用于 AES-256）
    # 注意：这个密钥需要与 license_generator.py 中的密钥一致
    _AES_KEY = b'KnowFlow@2024!License#SecretKey!'  # 32 bytes for AES-256

    def __init__(self):
        self._public_key = None

    def _decrypt_license(self, encrypted_content: str) -> str:
        """
        解密 License 文件内容

        Args:
            encrypted_content: Base64 编码的加密内容

        Returns:
            解密后的 JSON 字符串
        """
        # 检查是否为明文 JSON（未加密的旧格式）
        content_stripped = encrypted_content.strip()
        if content_stripped.startswith('{'):
            logger.error("License 文件为明文 JSON 格式，需要使用加密格式的 License 文件")
            raise ValueError("License 文件格式错误：检测到明文 JSON，请使用加密格式的 License 文件")

        try:
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            from cryptography.hazmat.backends import default_backend
        except ImportError:
            logger.error("cryptography 库未安装，请运行: pip install cryptography")
            raise ValueError("cryptography 库未安装，无法解密 License")

        try:
            # Base64 解码
            encrypted_data = base64.b64decode(encrypted_content)

            # 检查数据长度
            if len(encrypted_data) < 32:
                raise ValueError("License 文件数据太短，格式无效")

            # 提取 IV（前 16 字节）和密文
            iv = encrypted_data[:16]
            ciphertext = encrypted_data[16:]

            # AES 解密
            cipher = Cipher(
                algorithms.AES(self._AES_KEY),
                modes.CBC(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            padded_data = decryptor.update(ciphertext) + decryptor.finalize()

            # 去除 PKCS7 填充
            padding_len = padded_data[-1]
            data = padded_data[:-padding_len]

            return data.decode('utf-8')

        except base64.binascii.Error as e:
            logger.error(f"License 文件 Base64 解码失败: {e}")
            raise ValueError("License 文件格式错误：无效的 Base64 编码")
        except Exception as e:
            logger.error(f"License 解密失败: {e}")
            raise ValueError(f"License 解密失败: {e}")

    def _get_public_key(self):
        """获取公钥对象"""
        if self._public_key is None:
            try:
                from cryptography.hazmat.primitives import serialization
                from cryptography.hazmat.backends import default_backend

                self._public_key = serialization.load_pem_public_key(
                    self.PUBLIC_KEY.encode(),
                    backend=default_backend()
                )
            except ImportError:
                logger.warning("cryptography 库未安装，跳过签名验证")
                return None
            except Exception as e:
                logger.error(f"公钥加载失败: {e}")
                return None

        return self._public_key

    def validate_license_file(self, file_path: str) -> LicenseInfo:
        """
        验证 License 文件

        License 文件格式：
        - 加密格式：Base64 编码的 AES 加密数据
        - 解密后为 JSON:
          {
              "license_data": {...},
              "signature": "base64_encoded_signature"
          }
        """
        try:
            # 1. 读取文件
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()

            # 2. 解密 License 文件
            try:
                decrypted_content = self._decrypt_license(content)
                logger.debug("License 文件解密成功")
            except Exception as e:
                return LicenseInfo(
                    status=LicenseStatus.INVALID_FORMAT,
                    status_message=f"License 文件解密失败: {str(e)}"
                )

            # 3. 解析 JSON
            license_json = json.loads(decrypted_content)

            # 3. 提取数据和签名
            license_data = license_json.get("license_data", {})
            signature = license_json.get("signature", "")

            if not license_data:
                return LicenseInfo(
                    status=LicenseStatus.INVALID_FORMAT,
                    status_message="License 文件格式错误：缺少 license_data"
                )

            # 4. 验证签名（强制要求）
            if not signature:
                return LicenseInfo(
                    status=LicenseStatus.INVALID_SIGNATURE,
                    status_message="License 文件缺少签名，无法验证有效性"
                )

            if not self._verify_signature(license_data, signature):
                return LicenseInfo(
                    status=LicenseStatus.INVALID_SIGNATURE,
                    status_message="License 签名验证失败，可能被篡改"
                )
            logger.debug("License 签名验证通过")

            # 5. 解析 License 数据
            info = self._parse_license_data(license_data)

            # 6. 验证有效期
            info = self._validate_time(info)

            # 7. 验证机器指纹（可选）
            machine_fingerprint = license_data.get("machine_fingerprint")
            if machine_fingerprint:
                info = self._validate_machine(info, machine_fingerprint)

            return info

        except json.JSONDecodeError as e:
            return LicenseInfo(
                status=LicenseStatus.INVALID_FORMAT,
                status_message=f"License 文件 JSON 解析失败: {str(e)}"
            )
        except FileNotFoundError:
            return LicenseInfo(
                status=LicenseStatus.NOT_FOUND,
                status_message=f"License 文件不存在: {file_path}"
            )
        except Exception as e:
            logger.exception(f"License 验证异常: {e}")
            return LicenseInfo(
                status=LicenseStatus.INVALID_FORMAT,
                status_message=f"License 验证失败: {str(e)}"
            )

    def _verify_signature(self, license_data: Dict, signature: str) -> bool:
        """验证 RSA 签名"""
        try:
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import padding

            public_key = self._get_public_key()
            if public_key is None:
                logger.error("无法加载公钥，签名验证失败")
                return False

            # 计算数据的哈希
            data_str = json.dumps(license_data, sort_keys=True, separators=(',', ':'))
            data_bytes = data_str.encode('utf-8')

            # 解码签名
            signature_bytes = base64.b64decode(signature)

            # 验证签名
            public_key.verify(
                signature_bytes,
                data_bytes,
                padding.PKCS1v15(),
                hashes.SHA256()
            )

            return True

        except ImportError:
            logger.error("cryptography 库未安装，无法验证签名")
            return False
        except Exception as e:
            logger.error(f"签名验证失败: {e}")
            return False

    def _parse_license_data(self, data: Dict) -> LicenseInfo:
        """解析 License 数据字段"""
        def parse_datetime(value) -> Optional[datetime]:
            if not value:
                return None
            if isinstance(value, datetime):
                return value
            try:
                # 支持多种日期格式
                for fmt in ["%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"]:
                    try:
                        return datetime.strptime(value, fmt)
                    except ValueError:
                        continue
                return None
            except Exception:
                return None

        return LicenseInfo(
            license_id=data.get("license_id", ""),
            customer_name=data.get("customer_name", ""),
            customer_email=data.get("customer_email", ""),
            issue_date=parse_datetime(data.get("issue_date")),
            valid_from=parse_datetime(data.get("valid_from")),
            valid_until=parse_datetime(data.get("valid_until")),
            max_users=data.get("max_users", -1),
            max_knowledge_bases=data.get("max_knowledge_bases", -1),
            max_documents=data.get("max_documents", -1),
            max_storage_gb=data.get("max_storage_gb", -1),
            features=data.get("features", {}),
            edition=data.get("edition", "community"),
            version=data.get("version", "1.0"),
            status=LicenseStatus.VALID,
            status_message="License 有效"
        )

    def _validate_time(self, info: LicenseInfo) -> LicenseInfo:
        """验证 License 时间有效性"""
        now = datetime.now()

        # 检查生效时间
        if info.valid_from and now < info.valid_from:
            info.status = LicenseStatus.NOT_YET_VALID
            info.status_message = f"License 尚未生效，生效时间: {info.valid_from}"
            return info

        # 检查过期时间
        if info.valid_until and now > info.valid_until:
            info.status = LicenseStatus.EXPIRED
            info.status_message = f"License 已过期，过期时间: {info.valid_until}"
            return info

        return info

    def _validate_machine(self, info: LicenseInfo, expected_fingerprint: str) -> LicenseInfo:
        """验证机器指纹"""
        current_fingerprint = self.get_machine_fingerprint()

        if expected_fingerprint != current_fingerprint:
            info.status = LicenseStatus.MACHINE_MISMATCH
            info.status_message = "License 与当前机器不匹配"
            logger.warning(f"机器指纹不匹配: 期望={expected_fingerprint[:16]}..., 当前={current_fingerprint[:16]}...")

        return info

    @staticmethod
    def get_machine_fingerprint() -> str:
        """
        获取当前机器的指纹

        指纹基于以下信息生成：
        - 主机名
        - MAC 地址
        - CPU ID（如果可用）
        - 操作系统信息
        """
        components = []

        # 1. 主机名
        try:
            components.append(platform.node())
        except Exception:
            pass

        # 2. MAC 地址
        try:
            mac = ':'.join(['{:02x}'.format((uuid.getnode() >> i) & 0xff) for i in range(0, 48, 8)])
            components.append(mac)
        except Exception:
            pass

        # 3. 操作系统信息
        try:
            components.append(platform.system())
            components.append(platform.machine())
        except Exception:
            pass

        # 4. 尝试获取 CPU ID（Linux）
        try:
            if platform.system() == "Linux":
                result = subprocess.run(
                    ["cat", "/proc/cpuinfo"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                for line in result.stdout.split('\n'):
                    if 'model name' in line.lower():
                        components.append(line.split(':')[1].strip())
                        break
        except Exception:
            pass

        # 生成指纹哈希
        fingerprint_str = '|'.join(components)
        fingerprint_hash = hashlib.sha256(fingerprint_str.encode()).hexdigest()

        return fingerprint_hash


# 便捷函数
def validate_license(file_path: str) -> LicenseInfo:
    """验证 License 文件的便捷函数"""
    validator = LicenseValidator()
    return validator.validate_license_file(file_path)


def get_machine_fingerprint() -> str:
    """获取机器指纹的便捷函数"""
    return LicenseValidator.get_machine_fingerprint()
