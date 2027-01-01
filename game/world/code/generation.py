
# WORLD GENERATION VERSION 1

from .config import WorldConfig
from .chunks import Chunk


_MASK_64 = (1 << 64) - 1

_HASH_X = 0x9E3779B185EBCA87
_HASH_Z = 0xC2B2AE3D27D4EB4F


class WorldGenerator:
    """
    Generates seeded terrain and fills Chunk objects.

    This module has no rendering dependencies.
    Terrain is generated using absolute world coordinates,
    so neighboring chunks have consistent terrain.
    """

    BASE_HEIGHT = 8

    # Terrain block layers
    BEDROCK = "minecraft:bedrock"
    STONE = "minecraft:stone"
    DIRT = "minecraft:dirt"
    GRASS = "minecraft:grass_block"

    def __init__(self, config):
        if not isinstance(config, WorldConfig):
            raise TypeError(
                "WorldGenerator requires a WorldConfig."
            )

        self.seed = config.seed
        self.chunk_size = config.chunk_size

    # ----------------------------------
    # VALIDATION
    # ----------------------------------

    @staticmethod
    def _validate_integer(value, name):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer.")

        return value

    # ----------------------------------
    # SEEDED NOISE
    # ----------------------------------

    def _lattice_value(self, x, z):
        """
        Generate a deterministic value for a grid coordinate.

        The result depends only on the world seed and coordinates.
        It does not depend on generation order or Python hash state.
        """

        value = self.seed & _MASK_64

        value = (
            value
            + ((x & _MASK_64) * _HASH_X)
            + ((z & _MASK_64) * _HASH_Z)
        ) & _MASK_64

        value = (
            (value ^ (value >> 30))
            * 0xBF58476D1CE4E5B9
        ) & _MASK_64

        value = (
            (value ^ (value >> 27))
            * 0x94D049BB133111EB
        ) & _MASK_64

        value ^= value >> 31

        # Convert to a value between -1 and 1.
        return ((value >> 11) / (1 << 53)) * 2.0 - 1.0

    @staticmethod
    def _smooth(value):
        """Smooth interpolation curve."""

        return value * value * (3.0 - 2.0 * value)

    @staticmethod
    def _lerp(a, b, amount):
        """Linear interpolation."""

        return a + (b - a) * amount

    def _noise_2d(self, x, z, scale):
        """
        Generate smooth 2D value noise.

        scale controls the size of the noise features.
        Larger scales produce broader terrain features.
        """

        grid_x = x // scale
        grid_z = z // scale

        local_x = (
            (x - grid_x * scale) / scale
        )

        local_z = (
            (z - grid_z * scale) / scale
        )

        local_x = self._smooth(local_x)
        local_z = self._smooth(local_z)

        # Get the four surrounding grid values.
        top_left = self._lattice_value(
            grid_x, grid_z
        )

        top_right = self._lattice_value(
            grid_x + 1, grid_z
        )

        bottom_left = self._lattice_value(
            grid_x, grid_z + 1
        )

        bottom_right = self._lattice_value(
            grid_x + 1, grid_z + 1
        )

        # Interpolate horizontally.
        top = self._lerp(
            top_left,
            top_right,
            local_x
        )

        bottom = self._lerp(
            bottom_left,
            bottom_right,
            local_x
        )

        # Interpolate vertically.
        return self._lerp(
            top,
            bottom,
            local_z
        )

    # ----------------------------------
    # TERRAIN HEIGHT
    # ----------------------------------

    def get_height_at(self, world_x, world_z):
        """
        Get the terrain height at an absolute world position.

        Uses several noise scales to create rolling terrain.
        """

        world_x = self._validate_integer(
            world_x, "world_x"
        )

        world_z = self._validate_integer(
            world_z, "world_z"
        )

        # Broad terrain features.
        broad = self._noise_2d(
            world_x, world_z, 48
        ) * 4.0

        # Medium hills.
        medium = self._noise_2d(
            world_x, world_z, 24
        ) * 2.0

        # Smaller terrain variation.
        detail = self._noise_2d(
            world_x, world_z, 12
        ) * 1.0

        fine = self._noise_2d(
            world_x, world_z, 6
        ) * 0.5

        height = (
            self.BASE_HEIGHT
            + broad
            + medium
            + detail
            + fine
        )

        return max(4, round(height))

    # ----------------------------------
    # CHUNK GENERATION
    # ----------------------------------

    def generate_chunk(self, chunk_x, chunk_z):
        """
        Generate one complete terrain chunk.

        Returns a populated Chunk object.
        """

        chunk_x = self._validate_integer(
            chunk_x, "chunk_x"
        )

        chunk_z = self._validate_integer(
            chunk_z, "chunk_z"
        )

        chunk = Chunk(
            chunk_x=chunk_x,
            chunk_z=chunk_z,
            chunk_size=self.chunk_size
        )

        origin_x = chunk_x * self.chunk_size
        origin_z = chunk_z * self.chunk_size

        for local_z in range(self.chunk_size):
            for local_x in range(self.chunk_size):

                # Convert to absolute world coordinates.
                world_x = origin_x + local_x
                world_z = origin_z + local_z

                height = self.get_height_at(
                    world_x,
                    world_z
                )

                # Fill the vertical terrain column.
                for y in range(height + 1):

                    if y == 0:
                        block_id = self.BEDROCK

                    elif y == height:
                        block_id = self.GRASS

                    elif y >= height - 3:
                        block_id = self.DIRT

                    else:
                        block_id = self.STONE

                    chunk.set_block(
                        local_x,
                        y,
                        local_z,
                        block_id
                    )

        return chunk

    def __repr__(self):
        return (
            f"WorldGenerator("
            f"seed={self.seed}, "
            f"chunk_size={self.chunk_size})"
        )
