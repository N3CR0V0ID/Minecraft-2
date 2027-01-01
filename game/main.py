from world import WorldConfig
from js import window

test_world = WorldConfig(
    name="Test World",
    seed=12345
)

loaded_world = WorldConfig.from_dict(
    test_world.to_dict()
)

assert loaded_world.name == "Test World"
assert loaded_world.seed == 12345

window.alert(
    "WorldConfig test passed!\n\n"
    + str(loaded_world)
)





print("Minecraft 2 - Starting")

from menus.code.main_menu import start

menu = start()

print("Minecraft 2 - Main menu started")
