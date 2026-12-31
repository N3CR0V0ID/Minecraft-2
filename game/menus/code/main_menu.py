
print("MAIN MENU VERSION 9")

import math
from js import THREE, document, window, Reflect, Array
from pyodide.ffi import create_proxy


def js_new(cls, *args):
    js_args = Array.new()

    for arg in args:
        js_args.push(arg)

    return Reflect.construct(cls, js_args)


class MainMenu:
    def __init__(self):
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

        # Fullscreen change handling
        self.fullscreen_change_proxy = create_proxy(
            self.update_fullscreen
        )

        document.addEventListener(
            "fullscreenchange",
            self.fullscreen_change_proxy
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

        # Z-axis images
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
            max-width: 650px;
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
        button_style = document.createElement("style")

        button_style.textContent = """
            .minecraft-menu-button {
                width: 320px;
                height: 52px;
                padding: 0 20px;
                box-sizing: border-box;

                /* Nine-slice image rendering */
                border: 4px solid transparent;
                border-image-source: url(
                    "game/menus/assets/buttons/classic-button.png"
                );
                border-image-slice: 4 fill;
                border-image-width: 4px;
                border-image-repeat: stretch;

                background: transparent;

                color: white;
                font-family: Arial, sans-serif;
                font-size: 20px;
                font-weight: bold;
                text-shadow: 2px 2px 2px #333333;

                cursor: pointer;
            }

            .minecraft-menu-button:hover {
                border-image-source: url(
                    "game/menus/assets/buttons/classic-button-hover.png"
                );
            }

            .minecraft-menu-button:active {
                border-image-source: url(
                    "game/menus/assets/buttons/classic-button-pressed.png"
                );
            }
        """

        document.head.appendChild(button_style)

        # Button container
        self.menu_button_container = document.createElement("div")

        self.menu_button_container.setAttribute(
            "style",
            """
            position: absolute;
            top: 43%;
            left: 50%;
            transform: translateX(-50%);

            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 10px;

            z-index: 6;
            """
        )

        # Create buttons
        self.menu_buttons = []

        for label in ["PLAY", "SETTINGS", "BROWSE"]:
            button = document.createElement("button")

            button.type = "button"
            button.textContent = label
            button.className = "minecraft-menu-button"

            self.menu_button_container.appendChild(button)
            self.menu_buttons.append(button)

        self.container.appendChild(self.menu_button_container)

    # ----------------------------------
    # FULLSCREEN HANDLING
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

            self.fullscreen_button.textContent = "Exit Fullscreen"
            self.fullscreen_button.style.top = "15px"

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

            self.fullscreen_button.textContent = "Fullscreen"
            self.fullscreen_button.style.top = "40px"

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
