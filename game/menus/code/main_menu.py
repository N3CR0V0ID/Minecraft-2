
from js import THREE, document, window
from pyodide.ffi import create_proxy
from pathlib import Path
import math


class MainMenu:
    def __init__(self):
        self.container = document.body

        # Independent Three.js scene
        self.scene = THREE.Scene()
        self.camera = THREE.PerspectiveCamera(
            75,
            window.innerWidth / window.innerHeight,
            0.1,
            100
        )

        self.camera.position.set(0, 0, 0)

        # Own renderer, separate from gameplay
        self.renderer = THREE.WebGLRenderer(
            {"antialias": False}
        )
        self.renderer.setSize(
            window.innerWidth,
            window.innerHeight
        )

        self.container.appendChild(self.renderer.domElement)

        # Panorama textures
        loader = THREE.CubeTextureLoader()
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
