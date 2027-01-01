
# WORLD CONFIG VERSION 1

DEFAULT_WORLD_NAME = "New World"
DEFAULT_WORLD_SEED = 0
DEFAULT_CHUNK_SIZE = 16


class WorldConfig:
    """
    Stores the configuration for an individual world.

    This class contains configuration only.
    It does not generate terrain or create chunks.
    """

    def __init__(
        self,
        name=DEFAULT_WORLD_NAME,
        seed=DEFAULT_WORLD_SEED,
        chunk_size=DEFAULT_CHUNK_SIZE
    ):
        if not isinstance(name, str):
            raise TypeError("World name must be a string.")

        name = name.strip()

        if not name:
            raise ValueError("World name cannot be empty.")

        if isinstance(seed, bool) or not isinstance(seed, int):
            raise TypeError("World seed must be an integer.")

        if (
            isinstance(chunk_size, bool)
            or not isinstance(chunk_size, int)
            or chunk_size <= 0
        ):
            raise ValueError("Chunk size must be a positive integer.")

        self.name = name
        self.seed = seed
        self.chunk_size = chunk_size

    def to_dict(self):
        """Convert configuration into a dictionary for saving."""

        return {
            "name": self.name,
            "seed": self.seed,
            "chunk_size": self.chunk_size
        }

    @classmethod
    def from_dict(cls, data):
        """Create configuration from saved dictionary data."""

        if not isinstance(data, dict):
            raise TypeError("World configuration must be a dictionary.")

        return cls(
            name=data.get("name", DEFAULT_WORLD_NAME),
            seed=data.get("seed", DEFAULT_WORLD_SEED),
            chunk_size=data.get(
                "chunk_size",
                DEFAULT_CHUNK_SIZE
            )
        )

    def __repr__(self):
        return (
            f"WorldConfig("
            f"name={self.name!r}, "
            f"seed={self.seed}, "
            f"chunk_size={self.chunk_size})"
        )
