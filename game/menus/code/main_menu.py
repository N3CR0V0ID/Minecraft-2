
print("MAIN MENU VERSION 15")

import math
from js import THREE, document, window, Reflect, Array
from pyodide.ffi import create_proxy
from menus.code.world_menu import WorldMenu


def js_new(cls, *args):
    js_args = Array.new()

    for arg in args:
        js_args.push(arg)

    return Reflect.construct(cls, js_args)


class MainMenu:
    def __init__(self):
        # Current screen
        self.current_screen = "main"
        self.world_menu = None

        # Independent Three.js scene
        self.scene = js_new(THREE.Scene)

        # Camera
        self.camera = js_new(
            THREE.PerspectiveCamera,
            70,
            window.innerWidth / window.innerHeight,
            0.1,
            100
        )

        self.camera.position.set(0, 0, 0)
        self.camera.rotation.order = "YXZ"

        # Independent renderer
        self.renderer = js_new(THREE.WebGLRenderer)

        # Container keeps menu elements together
        self.container = document.createElement("div")
        self.container.style.position = "relative"

        self.container.appendChild(self.renderer.domElement)
        document.body.appendChild(self.container)

        # Set canvas size
        self.resize()

        # Browser resizing
        self.resize_proxy = create_proxy(self.resize)
        window.addEventListener("resize", self.resize_proxy)

        # Fullscreen button
        self.add_fullscreen_button()

        # Title logo
        self.add_title()

        # Main menu buttons
        self.add_menu_buttons()

        # Keyboard navigation
        self.keydown_proxy = create_proxy(self.handle_keydown)
        document.addEventListener("keydown", self.keydown_proxy)

        # Fullscreen change handling
        self.fullscreen_change_proxy = create_proxy(
            self.update_fullscreen
        )

        document.addEventListener(
            "fullscreenchange",
            self.fullscreen_change_proxy
        )

        # Keyboard lock error callback
        self.keyboard_lock_error_proxy = create_proxy(
            self.keyboard_lock_failed
        )

        # Temporary background while panorama loads
        self.scene.background = js_new(THREE.Color, 0x78A7FF)
        self.set_status("Loading panorama...")

        # Load panorama
        loader = js_new(THREE.CubeTextureLoader)
        loader.setPath("game/menus/assets/backgrounds/")

        images = Array.new()

        # Three.js cube face order
        images.push("panorama_1.png")  # +X
        images.push("panorama_3.png")  # -X
        images.push("panorama_4.png")  # +Y (sky)
        images.push("panorama_5.png")  # -Y (water)
        images.push("panorama_0.png")  # +Z
        images.push("panorama_2.png")  # -Z

        # Keep callbacks alive
        self.load_proxy = create_proxy(self.panorama_loaded)
        self.error_proxy = create_proxy(self.panorama_error)

        self.panorama = loader.load(
            images,
            self.load_proxy,
            None,
            self.error_proxy
        )

        print("Panorama requested")
        print("Renderer created:", self.renderer is not None)

        # Animation
        self.rotation = 0
        self.last_timestamp = None

        self.animate_proxy = create_proxy(self.animate)
        window.requestAnimationFrame(self.animate_proxy)

    # ----------------------------------
    # STATUS
    # ----------------------------------

    def set_status(self, message):
        status = document.getElementById("status")

        if status is not None:
            status.textContent = message

        print(message)

    def panorama_loaded(self, texture):
        self.scene.background = texture
        self.set_status("Panorama loaded successfully!")

    def panorama_error(self, error):
        self.set_status(
            "PANORAMA FAILED TO LOAD. Check image paths and files."
        )
        print("Panorama error:", error)

    # ----------------------------------
    # RESIZING
    # ----------------------------------

    def resize(self, event=None):
        canvas = self.renderer.domElement

        width = canvas.clientWidth
        height = canvas.clientHeight

        if width <= 0 or height <= 0:
            return

        self.renderer.setSize(width, height, False)

        self.camera.aspect = width / height
        self.camera.updateProjectionMatrix()

    # ----------------------------------
    # FULLSCREEN BUTTON
    # ----------------------------------

    def add_fullscreen_button(self):
        self.fullscreen_button = document.createElement("button")
        self.fullscreen_button.textContent = "Fullscreen"

        self.fullscreen_button.setAttribute(
            "style",
            """
            position: absolute;
            top: 40px;
            right: 15px;
            z-index: 10000;
            padding: 10px 16px;
            background: #333333;
            color: white;
            border: 1px solid #888888;
            border-radius: 4px;
            cursor: pointer;
            font: 14px Arial, sans-serif;
            """
        )

        self.fullscreen_click_proxy = create_proxy(
            self.toggle_fullscreen
        )

        self.fullscreen_button.addEventListener(
            "click",
            self.fullscreen_click_proxy
        )

        self.container.appendChild(self.fullscreen_button)

    # ----------------------------------
    # TITLE LOGO
    # ----------------------------------

    def add_title(self):
        self.title_image = document.createElement("img")

        self.title_image.src = (
            "game/menus/assets/logos/title.png"
        )

        self.title_image.alt = "Minecraft 2"

        self.title_image.setAttribute(
            "style",
            """
            position: absolute;
            top: 5%;
            left: 50%;
            transform: translateX(-50%);
            width: 50%;
            max-width: 1000px;
            max-height: 25vh;
            height: auto;
            object-fit: contain;
            z-index: 5;
            pointer-events: none;
            """
        )

        self.container.appendChild(self.title_image)

    # ----------------------------------
    # MAIN MENU BUTTONS
    # ----------------------------------

    def add_menu_buttons(self):
        style = document.createElement("style")

        style.textContent = """
        @font-face {
            font-family: "Mojangles";
            src: url("game/menus/assets/fonts/mojangles.otf") format("opentype");
            font-weight: normal;
            font-style: normal;
            font-display: swap;
        }

        .minecraft-menu-button {
            width: 450px;
            max-width: 90vw;
            height: 84px;
            padding: 0 24px;
            box-sizing: border-box;

            border: 5px solid transparent;
            border-image-source: url("game/menus/assets/buttons/classic-button.png");
            border-image-slice: 1 fill;
            border-image-width: 5px;
            border-image-repeat: stretch;

            background-color: #C6C6C6;
            outline: 1px solid #000000;
            outline-offset: 0;

            color: #454545;
            font-family: "Mojangles", monospace;
            font-size: 32px;
            font-weight: normal;
            text-shadow: 1px 1px 0 rgba(0, 0, 0, 0.12);

            cursor: pointer;
        }

        .minecraft-menu-button:hover {
            border-image-source: url("game/menus/assets/buttons/classic-button-hover.png");
        }

        .minecraft-menu-button:active {
            border-image-source: url("game/menus/assets/buttons/classic-button-pressed.png");
            color: white;
        }
        """

        document.head.appendChild(style)

        self.button_container = document.createElement("div")

        self.button_container.style.cssText = (
            "position:absolute;"
            "top:43%;"
            "left:50%;"
            "transform:translateX(-50%);"
            "display:flex;"
            "flex-direction:column;"
            "align-items:center;"
            "gap:10px;"
            "z-index:20;"
        )

        self.container.appendChild(self.button_container)

        self.play_click_proxy = create_proxy(self.open_world_menu)

        for label in ("Play", "Settings", "Browse"):
            button = document.createElement("button")
            button.type = "button"
            button.className = "minecraft-menu-button"
            button.textContent = label

            if label == "Play":
                button.addEventListener(
                    "click",
                    self.play_click_proxy
                )
                self.play_button = button

            self.button_container.appendChild(button)

    # ----------------------------------
    # WORLD MENU NAVIGATION
    # ----------------------------------

    def open_world_menu(self, event=None):
        if self.world_menu is None:
            self.world_menu = WorldMenu(
                self.container,
                self.return_to_main_menu
            )

        self.current_screen = "worlds"

        self.title_image.style.display = "none"
        self.button_container.style.display = "none"

        self.world_menu.show()

        print("Opened world selection menu")

    def return_to_main_menu(self):
        if self.world_menu is not None:
            self.world_menu.hide()

        self.current_screen = "main"

        self.title_image.style.display = ""
        self.button_container.style.display = "flex"

        print("Returned to main menu")

    # ----------------------------------
    # KEYBOARD NAVIGATION
    # ----------------------------------

    def handle_keydown(self, event):
        if event.key != "Escape":
            return

        if self.current_screen == "worlds":
            event.preventDefault()
            self.return_to_main_menu()

        elif (
            self.current_screen == "main"
            and document.fullscreenElement == self.container
        ):
            event.preventDefault()
            document.exitFullscreen()

    # ----------------------------------
    # KEYBOARD LOCK
    # ----------------------------------

    def request_escape_lock(self):
        try:
            keyboard = getattr(window.navigator, "keyboard", None)

            if keyboard is None:
                print("Keyboard Lock unavailable.")
                return

            lock_method = getattr(keyboard, "lock", None)

            if lock_method is None:
                print("Keyboard Lock unavailable.")
                return

            keys = Array.new()
            keys.push("Escape")

            promise = lock_method(keys)
            promise.catch(self.keyboard_lock_error_proxy)

            print("Requested Escape keyboard lock")

        except Exception as error:
            print("Could not request keyboard lock:", error)

    def release_escape_lock(self):
        try:
            keyboard = getattr(window.navigator, "keyboard", None)

            if keyboard is not None:
                unlock_method = getattr(keyboard, "unlock", None)

                if unlock_method is not None:
                    unlock_method()
                    print("Keyboard unlocked")

        except Exception as error:
            print("Could not unlock keyboard:", error)

    def keyboard_lock_failed(self, error):
        print("Keyboard Lock failed:", error)

    # ----------------------------------
    # FULLSCREEN ACTIONS
    # ----------------------------------

    def toggle_fullscreen(self, event):
        if document.fullscreenElement:
            document.exitFullscreen()
        else:
            self.container.requestFullscreen()

    def update_fullscreen(self, event=None):
        canvas = self.renderer.domElement

        if document.fullscreenElement == self.container:
            # Fullscreen mode
            self.container.style.setProperty(
                "width", "100vw", "important"
            )
            self.container.style.setProperty(
                "height", "100vh", "important"
            )
            self.container.style.setProperty(
                "margin", "0", "important"
            )
            self.container.style.setProperty(
                "padding", "0", "important"
            )
            self.container.style.setProperty(
                "background", "#000000", "important"
            )

            canvas.style.setProperty(
                "width", "100vw", "important"
            )
            canvas.style.setProperty(
                "height", "100vh", "important"
            )
            canvas.style.setProperty(
                "margin", "0", "important"
            )
            canvas.style.setProperty(
                "border", "0", "important"
            )
            canvas.style.setProperty(
                "border-radius", "0", "important"
            )

            # Hide fullscreen button
            self.fullscreen_button.style.display = "none"

            # Request Escape lock
            self.request_escape_lock()

        else:
            # Normal mode
            self.container.removeAttribute("style")
            self.container.style.position = "relative"

            for prop in [
                "width",
                "height",
                "margin",
                "border",
                "border-radius"
            ]:
                canvas.style.removeProperty(prop)

            # Show fullscreen button
            self.fullscreen_button.style.display = ""

            # Release keyboard lock
            self.release_escape_lock()

            # Fallback: if fullscreen exited while in world selection,
            # return to the main menu.
            if self.current_screen == "worlds":
                self.return_to_main_menu()

        self.resize()

    # ----------------------------------
    # ANIMATION
    # ----------------------------------

    def animate(self, timestamp):
        # Frame-rate-independent rotation: 2 degrees per second
        if self.last_timestamp is None:
            self.last_timestamp = timestamp

        delta_time = (
            timestamp - self.last_timestamp
        ) / 1000

        self.last_timestamp = timestamp

        self.rotation -= math.radians(2) * delta_time
        self.camera.rotation.y = self.rotation

        # Gentle vertical movement
        self.camera.rotation.x = (
            0.06 * math.sin(timestamp * 0.0002)
        )

        # Keep horizon level
        self.camera.rotation.z = 0

        self.renderer.render(self.scene, self.camera)

        window.requestAnimationFrame(self.animate_proxy)


def start():
    return MainMenu()
