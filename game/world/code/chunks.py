
# CHUNKS VERSION 1

class Chunk:
    """
    Stores block data for one section of the world.

    Chunk coordinates identify its position in the world.
    Local coordinates identify blocks inside the chunk.

    This class has no rendering dependencies.
    """

    AIR_BLOCK = "air"

    def __init__(self, chunk_x=0, chunk_z=0, chunk_size=16):
        self.chunk_x = self._validate_integer(
            chunk_x, "chunk_x"
        )

        self.chunk_z = self._validate_integer(
            chunk_z, "chunk_z"
        )

        self.chunk_size = self._validate_integer(
            chunk_size, "chunk_size", minimum=1
        )

        # Only non-air blocks are stored.
        self._blocks = {}

    # ----------------------------------
    # VALIDATION
    # ----------------------------------

    @staticmethod
    def _validate_integer(value, name, minimum=None):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer.")

        if minimum is not None and value < minimum:
            raise ValueError(
                f"{name} must be at least {minimum}."
            )

        return value

    def _validate_local_position(self, x, y, z):
        x = self._validate_integer(x, "x", minimum=0)
        y = self._validate_integer(y, "y", minimum=0)
        z = self._validate_integer(z, "z", minimum=0)

        if x >= self.chunk_size:
            raise ValueError("Local X is outside this chunk.")

        if z >= self.chunk_size:
            raise ValueError("Local Z is outside this chunk.")

        return x, y, z

    @staticmethod
    def _validate_block_id(block_id):
        if not isinstance(block_id, str):
            raise TypeError("Block ID must be a string.")

        block_id = block_id.strip()

        if not block_id:
            raise ValueError("Block ID cannot be empty.")

        return block_id

    # ----------------------------------
    # BLOCK ACCESS
    # ----------------------------------

    def get_block(self, x, y, z):
        """Get a block using local chunk coordinates."""

        position = self._validate_local_position(x, y, z)

        return self._blocks.get(
            position,
            self.AIR_BLOCK
        )

    def set_block(self, x, y, z, block_id):
        """
        Set a block using local chunk coordinates.

        Setting a block to air removes it from storage.
        Returns the previous block ID.
        """

        position = self._validate_local_position(x, y, z)
        block_id = self._validate_block_id(block_id)

        previous = self._blocks.get(
            position,
            self.AIR_BLOCK
        )

        if block_id == self.AIR_BLOCK:
            self._blocks.pop(position, None)
        else:
            self._blocks[position] = block_id

        return previous

    def remove_block(self, x, y, z):
        """Remove a block and return its previous ID."""

        return self.set_block(
            x, y, z, self.AIR_BLOCK
        )

    # ----------------------------------
    # BLOCK INFORMATION
    # ----------------------------------

    @property
    def block_count(self):
        return len(self._blocks)

    @property
    def is_empty(self):
        return len(self._blocks) == 0

    def clear(self):
        """Remove every block from this chunk."""

        self._blocks.clear()

    def iter_blocks(self):
        """Iterate over all non-air blocks."""

        for (x, y, z), block_id in self._blocks.items():
            yield x, y, z, block_id

    def iter_world_blocks(self):
        """Iterate over blocks using world coordinates."""

        origin_x = self.chunk_x * self.chunk_size
        origin_z = self.chunk_z * self.chunk_size

        for x, y, z, block_id in self.iter_blocks():
            yield (
                origin_x + x,
                y,
                origin_z + z,
                block_id
            )

    # ----------------------------------
    # SAVE DATA
    # ----------------------------------

    def to_dict(self):
        """Convert chunk data into a save-friendly dictionary."""

        return {
            "chunk_x": self.chunk_x,
            "chunk_z": self.chunk_z,
            "chunk_size": self.chunk_size,
            "blocks": [
                [x, y, z, block_id]
                for x, y, z, block_id in self.iter_blocks()
            ]
        }

    @classmethod
    def from_dict(cls, data):
        """Rebuild a chunk from saved data."""

        if not isinstance(data, dict):
            raise TypeError("Chunk data must be a dictionary.")

        chunk = cls(
            chunk_x=data.get("chunk_x", 0),
            chunk_z=data.get("chunk_z", 0),
            chunk_size=data.get("chunk_size", 16)
        )

        blocks = data.get("blocks", [])

        if not isinstance(blocks, list):
            raise TypeError("Chunk blocks must be a list.")

        for entry in blocks:
            if not isinstance(entry, (list, tuple)) or len(entry) != 4:
                raise ValueError("Invalid block entry in chunk data.")

            x, y, z, block_id = entry

            chunk.set_block(x, y, z, block_id)

        return chunk

    def __len__(self):
        return self.block_count

    def __repr__(self):
        return (
            f"Chunk("
            f"x={self.chunk_x}, "
            f"z={self.chunk_z}, "
            f"size={self.chunk_size}, "
            f"blocks={self.block_count})"
        )
