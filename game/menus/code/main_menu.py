
print("MAIN MENU VERSION 2 - REFLECT")

from js import THREE, document, window, Reflect, Array, Object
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

        self.camera = js_new(
            THREE.PerspectiveCamera,
            75,
            window.innerWidth / window.innerHeight,
            0.1,
            100
        )

        self.camera.position.set(0, 0, 0)

        # Independent renderer
        renderer_options = Object.new()
        renderer_options.antialias = False

        self.renderer = js_new(
            THREE.WebGLRenderer,
            renderer_options
        )

        self.renderer.setSize(
            window.innerWidth,
            window.innerHeight
        )

        document.body.appendChild(self.renderer.domElement)

        # Load panorama
        loader = js_new(THREE.CubeTextureLoader)
        loader.setPath("menus/assets/backgrounds/")

        self.panorama = loader.load([
            "panorama_0.png",
            "panorama_1.png",
            "panorama_2.png",
            "panorama_3.png",
            "panorama_4.png",
            "panorama_5.png"
        ])

        self.scene.background = self.panorama

        # Animation
        self.rotation = 0
        self.animate_proxy = create_proxy(self.animate)

        window.requestAnimationFrame(self.animate_proxy)

    def animate(self, timestamp):
        self.rotation += 0.0002
        self.camera.rotation.y = self.rotation

        self.renderer.render(self.scene, self.camera)

        window.requestAnimationFrame(self.animate_proxy)


def start():
    return MainMenu()
