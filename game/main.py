


from world import WorldConfig, WorldGenerator
from js import window

# Create a world.
config = WorldConfig(
    name="Generation Test",
    seed=12345
)

generator = WorldGenerator(config)

# Generate the first chunk.
chunk = generator.generate_chunk(0, 0)

# Check that terrain exists.
assert chunk.block_count > 0

# Check terrain at a column.
height = generator.get_height_at(0, 0)

assert chunk.get_block(0, 0, 0) == "minecraft:bedrock"
assert chunk.get_block(0, height, 0) == "minecraft:grass_block"

# Check that the chunk is deterministic.
chunk_again = generator.generate_chunk(0, 0)

assert chunk.to_dict() == chunk_again.to_dict()

# Generate an adjacent chunk.
next_chunk = generator.generate_chunk(1, 0)

assert next_chunk.get_block(
    0,
    generator.get_height_at(16, 0),
    0
) == "minecraft:grass_block"

# Check negative chunk coordinates.
negative_chunk = generator.generate_chunk(-1, -1)

assert negative_chunk.block_count > 0

window.alert(
    "GENERATION TEST PASSED!\n\n"
    f"Seed: {config.seed}\n"
    f"Chunk: {chunk}\n"
    f"Terrain height at 0,0: {height}"
)








print("Minecraft 2 - Starting")

from menus.code.main_menu import start

menu = start()

print("Minecraft 2 - Main menu started")
