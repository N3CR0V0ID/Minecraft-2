
print("MAIN MENU VERSION 4")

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
            55,
            window.innerWidth / window.innerHeight,
            0.1,
            100
        )

        self.camera.position.set(0, 0, 0)

        # Independent renderer
        self.renderer = js_new(THREE.WebGLRenderer)

        document.body.appendChild(self.renderer.domElement)

        # Match the renderer to the actual canvas size
        width = self.renderer.domElement.clientWidth
        height = self.renderer.domElement.clientHeight

        self.renderer.setSize(width, height, False)

        self.camera.aspect = width / height
        self.camera.updateProjectionMatrix()

        document.body.appendChild(self.renderer.domElement)

        # Temporary background while panorama loads
        self.scene.background = js_new(THREE.Color, 0x78A7FF)
        self.set_status("Loading panorama...")

        # Load panorama
        loader = js_new(THREE.CubeTextureLoader)
        loader.setPath("game/menus/assets/backgrounds/")

        images = Array.new()

        # Three.js cube face order
        images.push("panorama_1.png")  # Right
        images.push("panorama_3.png")  # Left
        images.push("panorama_4.png")  # Sky
        images.push("panorama_5.png")  # Water / bottom
        images.push("panorama_2.png")  # Back
        images.push("panorama_0.png")  # Front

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
        self.animate_proxy = create_proxy(self.animate)

        window.requestAnimationFrame(self.animate_proxy)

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
            "PANORAMA FAILED TO LOAD. Check the image paths and files."
        )
        print("Panorama error:", error)

    def animate(self, timestamp):
        self.rotation += 0.002
        self.camera.rotation.y = self.rotation

        self.renderer.render(self.scene, self.camera)

        window.requestAnimationFrame(self.animate_proxy)


def start():
    return MainMenu()
