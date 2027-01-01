
# WORLD RENDERER VERSION 1

from js import THREE, document, window, Reflect, Array
from pyodide.ffi import create_proxy


def js_new(js_class, *args):
    """Safely construct JavaScript objects from Pyodide."""

    js_args = Array.new()

    for arg in args:
        js_args.push(arg)

    return Reflect.construct(js_class, js_args)


class WorldRenderer:
    """
    Displays generated world chunks using Three.js.

    Responsibilities:
    - Create the Three.js scene.
    - Set up the camera and lighting.
    - Convert chunk block data into InstancedMeshes.
    - Manage the rendering loop.

    This module does not generate or modify world data.
    """

    BLOCK_COLOURS = {
        "minecraft:bedrock": 0x444444,
        "minecraft:stone": 0x858585,
        "minecraft:dirt": 0x89613C,
        "minecraft:grass_block": 0x65A33F,
        "minecraft:cobblestone": 0x777777,
        "minecraft:oak_log": 0x79532D,
        "minecraft:oak_planks": 0xB28A55,
        "minecraft:oak_leaves": 0x397C32,
        "minecraft:sand": 0xD8C483,
        "minecraft:water": 0x397FC5,
    }

    DEFAULT_BLOCK_COLOUR = 0xAA55CC

    def __init__(self, container=None):
        self.container = (
            container if container is not None
            else document.body
        )

        self.running = False
        self.frame_id = None

        self.chunk_meshes = {}
        self.materials = {}

        self._frame_proxy = None
        self._resize_proxy = None

        self.build_scene()

    # ----------------------------------
    # SCENE SETUP
    # ----------------------------------

    def build_scene(self):

        # Container
        self.root = document.createElement("div")
        self.root.className = "world-renderer"

        # Fixed positioning lets gameplay fill the viewport even after
        # the main-menu canvas is hidden.
        self.root.style.position = "fixed"
        self.root.style.inset = "0"
        self.root.style.zIndex = "1"
        self.root.style.overflow = "hidden"
        self.root.style.background = "#87CEEB"

        self.container.appendChild(self.root)

        # Scene
        self.scene = js_new(THREE.Scene)

        self.scene.background = js_new(
            THREE.Color,
            0x87CEEB
        )

        # Camera
        width = max(1, int(window.innerWidth))
        height = max(1, int(window.innerHeight))

        self.camera = js_new(
            THREE.PerspectiveCamera,
            60,
            width / height,
            0.1,
            1000
        )

        self.camera.position.set(
            24,
            21,
            28
        )

        self.camera.lookAt(
            8,
            7,
            8
        )

        # Renderer
        self.renderer = js_new(THREE.WebGLRenderer)

        pixel_ratio = float(
            window.devicePixelRatio or 1
        )

        self.renderer.setPixelRatio(
            min(pixel_ratio, 2)
        )

        self.renderer.setSize(width, height)

        self.renderer.domElement.style.display = "block"
        self.renderer.domElement.style.width = "100%"
        self.renderer.domElement.style.height = "100%"

        self.root.appendChild(
            self.renderer.domElement
        )

        # Lighting
        ambient = js_new(
            THREE.AmbientLight,
            0xFFFFFF,
            0.65
        )

        self.scene.add(ambient)

        sunlight = js_new(
            THREE.DirectionalLight,
            0xFFFFFF,
            1.1
        )

        sunlight.position.set(
            30,
            50,
            20
        )

        self.scene.add(sunlight)

        # Shared block geometry
        self.block_geometry = js_new(
            THREE.BoxGeometry,
            1,
            1,
            1
        )

        # Reusable transformation object
        self.dummy = js_new(THREE.Object3D)

    # ----------------------------------
    # MATERIALS
    # ----------------------------------

    def get_material(self, block_id):

        if block_id in self.materials:
            return self.materials[block_id]

        colour = self.BLOCK_COLOURS.get(
            block_id,
            self.DEFAULT_BLOCK_COLOUR
        )

        material = js_new(
            THREE.MeshLambertMaterial
        )

        material.color.setHex(colour)

        self.materials[block_id] = material

        return material

    # ----------------------------------
    # CHUNK RENDERING
    # ----------------------------------

    def add_chunk(self, chunk):
        """
        Convert a Chunk into grouped InstancedMeshes.

        Every block is positioned using absolute world coordinates.
        """

        if not hasattr(chunk, "iter_world_blocks"):
            raise TypeError(
                "add_chunk requires a valid Chunk object."
            )

        chunk_key = (
            chunk.chunk_x,
            chunk.chunk_z
        )

        # Replace an existing rendering of this chunk.
        self.remove_chunk(
            chunk.chunk_x,
            chunk.chunk_z
        )

        # Group block positions by block ID.
        groups = {}

        for x, y, z, block_id in chunk.iter_world_blocks():

            if block_id == "air":
                continue

            groups.setdefault(
                block_id,
                []
            ).append((x, y, z))

        rendered_meshes = []

        # Create one InstancedMesh per block type.
        for block_id, positions in groups.items():

            material = self.get_material(block_id)

            mesh = js_new(
                THREE.InstancedMesh,
                self.block_geometry,
                material,
                len(positions)
            )

            mesh.name = (
                f"chunk_{chunk.chunk_x}_"
                f"{chunk.chunk_z}_{block_id}"
            )

            for index, position in enumerate(positions):

                x, y, z = position

                self.dummy.position.set(
                    x + 0.5,
                    y + 0.5,
                    z + 0.5
                )

                self.dummy.updateMatrix()

                mesh.setMatrixAt(
                    index,
                    self.dummy.matrix
                )

            mesh.instanceMatrix.needsUpdate = True

            mesh.castShadow = True
            mesh.receiveShadow = True

            self.scene.add(mesh)

            rendered_meshes.append(mesh)

        self.chunk_meshes[chunk_key] = rendered_meshes

        print(
            f"Rendered chunk {chunk_key}: "
            f"{len(rendered_meshes)} block groups."
        )

    # ----------------------------------
    # CHUNK REMOVAL
    # ----------------------------------

    def remove_chunk(self, chunk_x, chunk_z):

        chunk_key = (chunk_x, chunk_z)

        meshes = self.chunk_meshes.pop(
            chunk_key,
            []
        )

        for mesh in meshes:
            self.scene.remove(mesh)

    def clear_chunks(self):

        for chunk_x, chunk_z in list(
            self.chunk_meshes.keys()
        ):

            self.remove_chunk(
                chunk_x,
                chunk_z
            )

    # ----------------------------------
    # RESIZING
    # ----------------------------------

    def resize(self, event=None):

        width = max(1, int(window.innerWidth))
        height = max(1, int(window.innerHeight))

        self.camera.aspect = width / height
        self.camera.updateProjectionMatrix()

        self.renderer.setSize(
            width,
            height
        )

    # ----------------------------------
    # RENDER LOOP
    # ----------------------------------

    def start(self):

        if self.running:
            return

        self.running = True

        self._resize_proxy = create_proxy(
            self.resize
        )

        self._frame_proxy = create_proxy(
            self.animate
        )

        window.addEventListener(
            "resize",
            self._resize_proxy
        )

        self.frame_id = window.requestAnimationFrame(
            self._frame_proxy
        )

    def animate(self, timestamp=None):

        if not self.running:
            return

        self.renderer.render(
            self.scene,
            self.camera
        )

        self.frame_id = window.requestAnimationFrame(
            self._frame_proxy
        )

    # ----------------------------------
    # SHUTDOWN
    # ----------------------------------

    def stop(self):

        self.running = False

        if self.frame_id is not None:
            window.cancelAnimationFrame(
                self.frame_id
            )

            self.frame_id = None

        if self._resize_proxy is not None:

            window.removeEventListener(
                "resize",
                self._resize_proxy
            )

            self._resize_proxy.destroy()
            self._resize_proxy = None

        if self._frame_proxy is not None:

            self._frame_proxy.destroy()
            self._frame_proxy = None

    def close(self):

        self.stop()
        self.clear_chunks()

        for material in self.materials.values():
            material.dispose()

        self.materials.clear()

        self.block_geometry.dispose()
        self.renderer.dispose()

        self.root.remove()
