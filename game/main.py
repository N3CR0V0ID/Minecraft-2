
# MINECRAFT 2 - RENDERING TEST

from world import WorldConfig, WorldGenerator
from client.code.rendering import WorldRenderer


# Generate terrain.
config = WorldConfig(
    name="Rendering Test",
    seed=12345
)

generator = WorldGenerator(config)

chunk = generator.generate_chunk(0, 0)


# Render terrain.
renderer = WorldRenderer()

renderer.add_chunk(chunk)

renderer.start()


print("WORLD RENDERING STARTED")








print("Minecraft 2 - Starting")

from menus.code.main_menu import start

menu = start()

print("Minecraft 2 - Main menu started")
