from pyscript import window, document
from pyodide.ffi import create_proxy
import random

THREE = window.THREE

# Hide loading screen once Python initializes
document.getElementById("loading").style.display = "none"

# 1. Full-Screen Scene, Camera & Renderer
scene = THREE.Scene.new()
scene.background = THREE.Color.new(0x87CEEB)
scene.fog = THREE.Fog.new(0x87CEEB, 20, 60)

camera = THREE.PerspectiveCamera.new(
    75, window.innerWidth / window.innerHeight, 0.1, 1000
)
camera.position.set(12, 10, 12)
camera.lookAt(0, 0, 0)

renderer = THREE.WebGLRenderer.new({"antialias": True})
renderer.setSize(window.innerWidth, window.innerHeight)
renderer.setPixelRatio(window.devicePixelRatio)
document.body.appendChild(renderer.domElement)

# 2. Dynamic Window Resize Handler (Keeps canvas full-screen)
def on_resize(event):
    camera.aspect = window.innerWidth / window.innerHeight
    camera.updateProjectionMatrix()
    renderer.setSize(window.innerWidth, window.innerHeight)

window.addEventListener("resize", create_proxy(on_resize))

# 3. True Browser Full-Screen Toggle (Button or 'F' key)
def toggle_fullscreen(event=None):
    if not document.fullscreenElement:
        document.documentElement.requestFullscreen()
    else:
        document.exitFullscreen()

def on_keydown(event):
    if event.key.lower() == "f":
        toggle_fullscreen()

document.getElementById("fs-btn").addEventListener("click", create_proxy(toggle_fullscreen))
window.addEventListener("keydown", create_proxy(on_keydown))

# 4. Lighting
ambient = THREE.AmbientLight.new(0xffffff, 0.65)
scene.add(ambient)
sun = THREE.DirectionalLight.new(0xffffff, 0.85)
sun.position.set(15, 30, 15)
scene.add(sun)

# 5. Voxel World Data & Materials
box_geo = THREE.BoxGeometry.new(1, 1, 1)
materials = {
    "grass": THREE.MeshLambertMaterial.new({"color": 0x4C9A2A}),
    "dirt":  THREE.MeshLambertMaterial.new({"color": 0x8B4513}),
    "stone": THREE.MeshLambertMaterial.new({"color": 0x808080}),
}

world_blocks = {}

def add_block(x, y, z, block_type):
    cube = THREE.Mesh.new(box_geo, materials[block_type])
    cube.position.set(x, y, z)
    scene.add(cube)
    world_blocks[(x, y, z)] = {"type": block_type, "mesh": cube}

# Generate a 12x12 terrain chunk
for x in range(-6, 6):
    for z in range(-6, 6):
        height = random.randint(0, 2)
        for y in range(-2, height + 1):
            if y == height:
                b_type = "grass"
            elif y >= 0:
                b_type = "dirt"
            else:
                b_type = "stone"
            add_block(x, y, z, b_type)

# 6. Main Render Loop
angle = 0.0
def animate(timestamp):
    global angle
    angle += 0.004
    camera.position.x = 14 * window.Math.cos(angle)
    camera.position.z = 14 * window.Math.sin(angle)
    camera.lookAt(0, 0, 0)
    renderer.render(scene, camera)
    window.requestAnimationFrame(animate_proxy)

animate_proxy = create_proxy(animate)
window.requestAnimationFrame(animate_proxy)
