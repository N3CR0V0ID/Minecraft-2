# MINECRAFT 2 - APPLICATION ENTRY POINT
# Play/ESC integration lives here so the original main menu stays unchanged.

from js import document, window

from menus.code.main_menu import MainMenu
from menus.code.world_menu import WorldMenu
from world import WorldConfig, WorldGenerator
from client.code.rendering import WorldRenderer


class Minecraft2App(MainMenu):
    """Main application controller built on the existing MainMenu."""

    def __init__(self):
        self.world_renderer = None
        self.active_world = None
        super().__init__()

        # Create the world menu once, after MainMenu has created its container.
        # Supplying the callback here guarantees the Play button is enabled,
        # regardless of which open_world_menu implementation is invoked.
        self.world_menu = WorldMenu(
            self.container,
            self.return_to_main_menu,
            self.start_world
        )

        print(
            "[Minecraft2] World menu Play callback connected:",
            self.world_menu.on_play is not None
        )

    # ----------------------------------
    # WORLD MENU
    # ----------------------------------

    def open_world_menu(self, event=None):
        """Open the existing world menu and attach the Play callback."""
        if self.world_menu is None:
            self.world_menu = WorldMenu(
                self.container,
                self.return_to_main_menu,
                self.start_world
            )

        self.current_screen = "worlds"
        self.title_image.style.display = "none"
        self.button_container.style.display = "none"
        self.world_menu.show()

        print("Opened world selection menu")

    # ----------------------------------
    # START WORLD
    # ----------------------------------

    def start_world(self, world_data):
        """Generate the selected world's first chunk and display it."""
        renderer = None

        try:
            if not isinstance(world_data, dict):
                raise TypeError("Selected world data must be a dictionary.")

            world_name = str(world_data.get("name", "")).strip()
            seed_text = str(world_data.get("seed", "")).strip()

            if not world_name:
                raise ValueError("The selected world has no name.")

            if not seed_text or seed_text == "-":
                raise ValueError("The selected world has an invalid seed.")

            seed = int(seed_text)

            config = WorldConfig(
                name=world_name,
                seed=seed
            )
            generator = WorldGenerator(config)
            first_chunk = generator.generate_chunk(0, 0)

            renderer = WorldRenderer(self.container)
            renderer.add_chunk(first_chunk)

            # Hide the menu visuals without changing their configuration.
            self.world_menu.hide()
            self.renderer.domElement.style.display = "none"
            self.title_image.style.display = "none"
            self.button_container.style.display = "none"
            self.fullscreen_button.style.display = "none"

            self.active_world = {
                "name": world_name,
                "seed": seed,
                "config": config,
            }
            self.current_screen = "game"

            self.world_renderer = renderer
            renderer.start()

            print(
                "[Minecraft2] Started world:",
                world_name,
                "seed:",
                seed
            )

        except Exception as error:
            print("[Minecraft2] Could not start world:", error)

            if renderer is not None:
                try:
                    renderer.close()
                except Exception as cleanup_error:
                    print("[Minecraft2] Renderer cleanup failed:", cleanup_error)

            self.world_renderer = None
            self.active_world = None
            self.current_screen = "worlds"

            self.renderer.domElement.style.display = ""
            self.title_image.style.display = "none"
            self.button_container.style.display = "none"
            self.fullscreen_button.style.display = (
                "none"
                if document.fullscreenElement == self.container
                else ""
            )

            if self.world_menu is not None:
                self.world_menu.show()

            window.alert("Could not start world:\n" + str(error))

    # ----------------------------------
    # LEAVE WORLD
    # ----------------------------------

    def leave_world(self):
        """Stop gameplay and return to world selection."""
        if self.current_screen != "game":
            return

        if self.world_renderer is not None:
            self.world_renderer.close()
            self.world_renderer = None

        self.active_world = None
        self.current_screen = "worlds"

        self.renderer.domElement.style.display = ""
        self.title_image.style.display = "none"
        self.button_container.style.display = "none"
        self.fullscreen_button.style.display = (
            "none"
            if document.fullscreenElement == self.container
            else ""
        )

        if self.world_menu is not None:
            self.world_menu.show()

        print("[Minecraft2] Returned to world selection")

    # ----------------------------------
    # KEYBOARD
    # ----------------------------------

    def handle_keydown(self, event):
        if event.key == "Escape" and self.current_screen == "game":
            event.preventDefault()
            self.leave_world()
            return

        # Preserve all original main-menu and world-menu Escape behavior.
        super().handle_keydown(event)


def start():
    return Minecraft2App()


print("Minecraft 2 - Starting")
app = start()
print("Minecraft 2 - Main menu started")
