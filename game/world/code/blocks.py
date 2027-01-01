
# BLOCKS VERSION 1

from dataclasses import dataclass
import math


AIR_BLOCK_ID = "air"


@dataclass(frozen=True)
class BlockDefinition:
    """
    Defines the properties of a block.

    Texture values are resource identifiers, not file paths.
    The client renderer will resolve them to actual texture files.
    """

    block_id: str
    display_name: str

    collidable: bool = True
    opaque: bool = True
    replaceable: bool = False
    breakable: bool = True

    hardness: float = 1.0

    texture: str = None
    top_texture: str = None
    bottom_texture: str = None
    side_texture: str = None

    def __post_init__(self):
        if not isinstance(self.block_id, str):
            raise TypeError("Block ID must be a string.")

        block_id = self.block_id.strip()

        if not block_id or any(c.isspace() for c in block_id):
            raise ValueError("Invalid block ID.")

        object.__setattr__(self, "block_id", block_id)

        if not isinstance(self.display_name, str):
            raise TypeError("Display name must be a string.")

        if not self.display_name.strip():
            raise ValueError("Display name cannot be empty.")

        for property_name in (
            "collidable",
            "opaque",
            "replaceable",
            "breakable"
        ):
            if not isinstance(getattr(self, property_name), bool):
                raise TypeError(
                    f"{property_name} must be a boolean."
                )

        if (
            isinstance(self.hardness, bool)
            or not isinstance(self.hardness, (int, float))
        ):
            raise TypeError("Hardness must be a number.")

        if not math.isfinite(self.hardness) or self.hardness < 0:
            raise ValueError(
                "Hardness must be a finite, non-negative number."
            )

        object.__setattr__(self, "hardness", float(self.hardness))

        for property_name in (
            "texture",
            "top_texture",
            "bottom_texture",
            "side_texture"
        ):
            value = getattr(self, property_name)

            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"{property_name} must be None or a non-empty string."
                    )

                object.__setattr__(
                    self,
                    property_name,
                    value.strip()
                )

    def get_texture(self, face="side"):
        """Get the texture identifier for a block face."""

        face_textures = {
            "top": self.top_texture,
            "bottom": self.bottom_texture,
            "side": self.side_texture
        }

        if face not in face_textures:
            raise ValueError(f"Unknown block face: {face}")

        return face_textures[face] or self.texture


class BlockRegistry:
    """
    Stores all registered block definitions.

    The registry is independent of rendering and world generation.
    """

    def __init__(self):
        self._blocks = {}

    def register(self, definition, replace=False):
        """Register a block definition."""

        if not isinstance(definition, BlockDefinition):
            raise TypeError(
                "Only BlockDefinition instances can be registered."
            )

        if not isinstance(replace, bool):
            raise TypeError("replace must be a boolean.")

        block_id = definition.block_id

        if block_id in self._blocks and not replace:
            raise ValueError(
                f"Block '{block_id}' is already registered."
            )

        self._blocks[block_id] = definition

        return definition

    def get(self, block_id):
        """Get a block definition or raise KeyError."""

        if not isinstance(block_id, str):
            raise TypeError("Block ID must be a string.")

        block_id = block_id.strip()

        try:
            return self._blocks[block_id]
        except KeyError:
            raise KeyError(
                f"Unknown block ID: '{block_id}'"
            ) from None

    def get_or_none(self, block_id):
        """Get a block definition, returning None if missing."""

        if not isinstance(block_id, str):
            return None

        return self._blocks.get(block_id.strip())

    def contains(self, block_id):
        return self.get_or_none(block_id) is not None

    def ids(self):
        """Return all registered block IDs."""

        return tuple(self._blocks.keys())

    def values(self):
        """Return all registered definitions."""

        return tuple(self._blocks.values())

    def __contains__(self, block_id):
        return self.contains(block_id)

    def __iter__(self):
        return iter(self._blocks.values())

    def __len__(self):
        return len(self._blocks)


def create_default_registry():
    """Create a registry containing the built-in blocks."""

    registry = BlockRegistry()

    default_blocks = [
        BlockDefinition(
            block_id="air",
            display_name="Air",
            collidable=False,
            opaque=False,
            replaceable=True,
            breakable=False,
            hardness=0
        ),

        BlockDefinition(
            block_id="minecraft:stone",
            display_name="Stone",
            hardness=1.5,
            texture="minecraft:block/stone"
        ),

        BlockDefinition(
            block_id="minecraft:dirt",
            display_name="Dirt",
            hardness=0.5,
            texture="minecraft:block/dirt"
        ),

        BlockDefinition(
            block_id="minecraft:grass_block",
            display_name="Grass Block",
            hardness=0.6,
            top_texture="minecraft:block/grass_block_top",
            bottom_texture="minecraft:block/dirt",
            side_texture="minecraft:block/grass_block_side"
        ),

        BlockDefinition(
            block_id="minecraft:cobblestone",
            display_name="Cobblestone",
            hardness=2.0,
            texture="minecraft:block/cobblestone"
        ),

        BlockDefinition(
            block_id="minecraft:oak_log",
            display_name="Oak Log",
            hardness=2.0,
            top_texture="minecraft:block/oak_log_top",
            bottom_texture="minecraft:block/oak_log_top",
            side_texture="minecraft:block/oak_log"
        ),

        BlockDefinition(
            block_id="minecraft:oak_planks",
            display_name="Oak Planks",
            hardness=2.0,
            texture="minecraft:block/oak_planks"
        ),

        BlockDefinition(
            block_id="minecraft:oak_leaves",
            display_name="Oak Leaves",
            collidable=True,
            opaque=False,
            hardness=0.2,
            texture="minecraft:block/oak_leaves"
        ),

        BlockDefinition(
            block_id="minecraft:sand",
            display_name="Sand",
            hardness=0.5,
            texture="minecraft:block/sand"
        ),

        BlockDefinition(
            block_id="minecraft:bedrock",
            display_name="Bedrock",
            breakable=False,
            hardness=0,
            texture="minecraft:block/bedrock"
        ),

        BlockDefinition(
            block_id="minecraft:water",
            display_name="Water",
            collidable=False,
            opaque=False,
            replaceable=True,
            hardness=100,
            texture="minecraft:block/water_still"
        )
    ]

    for definition in default_blocks:
        registry.register(definition)

    return registry
