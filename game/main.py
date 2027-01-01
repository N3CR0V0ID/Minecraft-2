

from world import (
    BlockDefinition,
    create_default_registry,
    Chunk
)

from js import window


# Create the default registry.
blocks = create_default_registry()

# Check built-in definitions.
assert blocks.contains("minecraft:stone")
assert blocks.contains("minecraft:grass_block")
assert blocks.contains("minecraft:bedrock")

# Check block properties.
stone = blocks.get("minecraft:stone")
assert stone.collidable is True
assert stone.opaque is True

# Check different face textures.
grass = blocks.get("minecraft:grass_block")

assert grass.get_texture("top") == (
    "minecraft:block/grass_block_top"
)

assert grass.get_texture("bottom") == (
    "minecraft:block/dirt"
)

# Register a custom block.
custom_block = BlockDefinition(
    block_id="example:ruby_block",
    display_name="Ruby Block",
    hardness=3.0,
    texture="example:block/ruby_block"
)

blocks.register(custom_block)

assert blocks.contains("example:ruby_block")

# Check chunk compatibility.
chunk = Chunk()
chunk.set_block(0, 5, 0, "minecraft:stone")

assert blocks.get(
    chunk.get_block(0, 5, 0)
).display_name == "Stone"

window.alert(
    "BLOCK REGISTRY TEST PASSED!\n\n"
    f"Registered blocks: {len(blocks)}"
)







print("Minecraft 2 - Starting")

from menus.code.main_menu import start

menu = start()

print("Minecraft 2 - Main menu started")
