from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


class AppConfig(BaseModel):
    """应用主配置"""
    # dev_mode 已移除，改为使用 FLASK_DEBUG 环境变量
    chunk_method: str = Field("smart", description="全局分块方法")


class ExcelConfig(BaseModel):
    """Excel处理配置"""
    default_strategy: str = Field("auto", description="默认分块策略")
    html_chunk_rows: int = Field(12, description="HTML分块的默认行数")
    enable_smart_chunk_size: bool = Field(True, description="是否启用智能分块大小计算")
    merge_adjacent_rows: int = Field(1, description="合并的相邻行数")
    preprocess_merged_cells: bool = Field(True, description="是否预处理合并的单元格")
    number_formatting: bool = Field(True, description="是否格式化数字")
    min_chunk_size: int = Field(50, description="最小分块字符数")
    max_chunk_size: int = Field(8000, description="最大分块字符数")
    preserve_table_structure: bool = Field(True, description="是否保持表格结构")


class ChunkingConfig(BaseModel):
    """分块预分段配置"""
    regex_pattern: str = Field("", description="正则表达式分段模式")
    strict_regex_split: bool = Field(False, description="严格按正则表达式分块，忽略token限制")


# =======================================================
# DOTS OCR 配置模型类
# =======================================================

@dataclass
class DOTSVLLMConfig:
    """DOTS VLLM 服务配置"""
    url: str = "http://localhost:30001"
    model_name: str = "dotsocr-model"
    temperature: float = 0.1
    top_p: float = 1.0
    max_completion_tokens: int = 16384

@dataclass
class DOTSConfig:
    """DOTS OCR 客户端配置"""
    vllm: DOTSVLLMConfig = field(default_factory=DOTSVLLMConfig)


class RootConfig(BaseModel):
    """根配置类"""
    app: AppConfig = Field(default_factory=AppConfig)
    excel: ExcelConfig = Field(default_factory=ExcelConfig)
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    dots: DOTSConfig = Field(default_factory=DOTSConfig)
    default_parser: str = Field("mineru", description="默认解析器: mineru, dots") 