
"""Core world simulation modules."""

from .config import WorldConfig
from .chunks import Chunk
from .blocks import (
    BlockDefinition,
    BlockRegistry,
    create_default_registry,
    AIR_BLOCK_ID
)

__all__ = [
    "WorldConfig",
    "Chunk",
    "BlockDefinition",
    "BlockRegistry",
    "create_default_registry",
    "AIR_BLOCK_ID"
]
