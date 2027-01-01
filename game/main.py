
from world import Chunk
from js import window

# Create a chunk.
chunk = Chunk(
    chunk_x=2,
    chunk_z=-1,
    chunk_size=16
)

# Place some blocks.
chunk.set_block(1, 10, 2, "minecraft:stone")
chunk.set_block(1, 11, 2, "minecraft:dirt")
chunk.set_block(2, 10, 2, "minecraft:grass_block")

# Check block access.
assert chunk.get_block(1, 10, 2) == "minecraft:stone"
assert chunk.get_block(5, 5, 5) == "air"

# Check block removal.
chunk.remove_block(1, 11, 2)
assert chunk.get_block(1, 11, 2) == "air"

# Save and reload the chunk.
saved_data = chunk.to_dict()
loaded_chunk = Chunk.from_dict(saved_data)

assert loaded_chunk.block_count == 2
assert loaded_chunk.get_block(1, 10, 2) == "minecraft:stone"

# Check world coordinates.
world_blocks = list(loaded_chunk.iter_world_blocks())

assert (33, 10, -14, "minecraft:stone") in world_blocks

window.alert(
    "CHUNK TEST PASSED!\n\n"
    + str(loaded_chunk)
)






print("Minecraft 2 - Starting")

from menus.code.main_menu import start

menu = start()

print("Minecraft 2 - Main menu started")
