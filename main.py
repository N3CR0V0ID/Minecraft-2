from pyscript import window, document
from pyodide.ffi import create_proxy, to_js
import math
import random

THREE = window.THREE

def js_obj(py_dict):
    return to_js(py_dict, dict_converter=window.Object.fromEntries)

document.getElementById("loading").style.display = "none"

# 1. Scene, Camera & Renderer
scene = THREE.Scene.new()
scene.background = THREE.Color.new(0x78A7FF)
scene.fog = THREE.Fog.new(0x78A7FF, 18, 45)

camera = THREE.PerspectiveCamera.new(75, window.innerWidth / window.innerHeight, 0.1, 1000)
camera.rotation.order = "YXZ"

renderer = THREE.WebGLRenderer.new(js_obj({"antialias": False}))
renderer.setSize(window.innerWidth, window.innerHeight)
renderer.setPixelRatio(window.devicePixelRatio)
document.body.appendChild(renderer.domElement)

# 2. Procedural 16x16 Pixel-Art Texture Generator
def make_pixel_texture(palette, pattern_fn):
    canvas = document.createElement("canvas")
    canvas.width = 16
    canvas.height = 16
    ctx = canvas.getContext("2d")
    for x in range(16):
        for y in range(16):
            ctx.fillStyle = pattern_fn(x, y, palette)
            ctx.fillRect(x, y, 1, 1)
    tex = THREE.CanvasTexture.new(canvas)
    tex.magFilter = THREE.NearestFilter  # Keeps pixels sharp like Minecraft!
    tex.minFilter = THREE.NearestFilter
    return tex

def noise_pat(x, y, pal):
    return random.choice(pal)

def grass_side_pat(x, y, pal):
    # Green overhang at top (y < 4), brown dirt below
    overhang = 3 + ((x * 7) % 3)
    return random.choice(pal["grass"]) if y < overhang else random.choice(pal["dirt"])

grass_top_tex = make_pixel_texture(["#599C34", "#63A83D", "#4F8F2D", "#6BB344"], noise_pat)
dirt_tex      = make_pixel_texture(["#866043", "#79553A", "#91694A", "#6E4D34"], noise_pat)
stone_tex     = make_pixel_texture(["#7D7D7D", "#737373", "#888888", "#6B6B6B"], noise_pat)
grass_side_tex = make_pixel_texture(
    {"grass": ["#599C34", "#63A83D", "#4F8F2D"], "dirt": ["#866043", "#79553A", "#91694A"]},
    grass_side_pat
)

# Grass block uses 6 materials: [right, left, top, bottom, front, back]
grass_mats = to_js([
    THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
    THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
    THREE.MeshLambertMaterial.new(js_obj({"map": grass_top_tex})),
    THREE.MeshLambertMaterial.new(js_obj({"map": dirt_tex})),
    THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
    THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
])

materials = {
    "grass": grass_mats,
    "dirt":  THREE.MeshLambertMaterial.new(js_obj({"map": dirt_tex})),
    "stone": THREE.MeshLambertMaterial.new(js_obj({"map": stone_tex})),
}

# 3. Lighting (Bright sunlight + soft sky bounce)
scene.add(THREE.AmbientLight.new(0xffffff, 0.72))
sun = THREE.DirectionalLight.new(0xffffff, 0.65)
sun.position.set(20, 40, 15)
scene.add(sun)

# 4. Voxel World & Smooth Hills
box_geo = THREE.BoxGeometry.new(1, 1, 1)
world_blocks = {}
block_meshes = []

def add_block(x, y, z, b_type):
    if (x, y, z) in world_blocks:
        return
    cube = THREE.Mesh.new(box_geo, materials[b_type])
    cube.position.set(x, y, z)
    cube.userData.pos = to_js([x, y, z])
    scene.add(cube)
    world_blocks[(x, y, z)] = cube
    block_meshes.append(cube)

def remove_block(x, y, z):
    cube = world_blocks.pop((x, y, z), None)
    if cube:
        scene.remove(cube)
        block_meshes.remove(cube)

# Generate smooth rolling hills (20x20 area)
for x in range(-10, 10):
    for z in range(-10, 10):
        # Smooth wave terrain instead of jagged spikes
        h = round(math.sin(x * 0.35) * 1.8 + math.cos(z * 0.35) * 1.8)
        for y in range(-3, h + 1):
            if y == h:
                add_block(x, y, z, "grass")
            elif y >= h - 2:
                add_block(x, y, z, "dirt")
            else:
                add_block(x, y, z, "stone")

# 5. Block Selection Wireframe Outline
edges = THREE.EdgesGeometry.new(THREE.BoxGeometry.new(1.005, 1.005, 1.005))
outline = THREE.LineSegments.new(edges, THREE.LineBasicMaterial.new(js_obj({"color": 0x000000})))
outline.visible = False
scene.add(outline)

# 6. First-Person Player Controls (WASD + Mouse Look + Click to Build/Break)
player = {"x": 0.0, "y": 5.0, "z": 0.0, "vy": 0.0, "yaw": 0.0, "pitch": 0.0, "grounded": False}
keys = set()

def on_keydown(e):
    keys.add(e.code)
    if e.key.lower() == "f":
        if not document.fullscreenElement:
            document.documentElement.requestFullscreen()
        else:
            document.exitFullscreen()

def on_keyup(e):
    keys.discard(e.code)

def on_mousemove(e):
    if document.pointerLockElement == renderer.domElement:
        player["yaw"] -= e.movementX * 0.0022
        player["pitch"] = max(-1.55, min(1.55, player["pitch"] - e.movementY * 0.0022))

raycaster = THREE.Raycaster.new()
center = THREE.Vector2.new(0, 0)

def on_mousedown(e):
    if document.pointerLockElement != renderer.domElement:
        renderer.domElement.requestPointerLock()
        return
    raycaster.setFromCamera(center, camera)
    hits = raycaster.intersectObjects(to_js(block_meshes))
    if hits.length > 0:
        hit = hits[0]
        if hit.distance <= 6.0:
            bx, by, bz = int(hit.object.position.x), int(hit.object.position.y), int(hit.object.position.z)
            if e.button == 0:    # Left-click: Break block
                remove_block(bx, by, bz)
            elif e.button == 2:  # Right-click: Place block
                nx = bx + round(hit.face.normal.x)
                ny = by + round(hit.face.normal.y)
                nz = bz + round(hit.face.normal.z)
                add_block(nx, ny, nz, "grass")

window.addEventListener("keydown", create_proxy(on_keydown))
window.addEventListener("keyup", create_proxy(on_keyup))
window.addEventListener("mousemove", create_proxy(on_mousemove))
window.addEventListener("mousedown", create_proxy(on_mousedown))
window.addEventListener("contextmenu", create_proxy(lambda e: e.preventDefault()))
document.getElementById("fs-btn").addEventListener("click", create_proxy(lambda e: document.documentElement.requestFullscreen()))

def on_resize(e):
    camera.aspect = window.innerWidth / window.innerHeight
    camera.updateProjectionMatrix()
    renderer.setSize(window.innerWidth, window.innerHeight)

window.addEventListener("resize", create_proxy(on_resize))

# 7. Physics & Render Loop
def is_solid(x, y, z):
    return (round(x), round(y), round(z)) in world_blocks

def animate(timestamp):
    # Horizontal movement
    speed = 0.08
    forward_x = -math.sin(player["yaw"])
    forward_z = -math.cos(player["yaw"])
    right_x = math.cos(player["yaw"])
    right_z = -math.sin(player["yaw"])

    dx, dz = 0.0, 0.0
    if "KeyW" in keys: dx += forward_x; dz += forward_z
    if "KeyS" in keys: dx -= forward_x; dz -= forward_z
    if "KeyD" in keys: dx += right_x;   dz += right_z
    if "KeyA" in keys: dx -= right_x;   dz -= right_z

    if not is_solid(player["x"] + dx * speed, player["y"] - 1.0, player["z"]):
        player["x"] += dx * speed
    if not is_solid(player["x"], player["y"] - 1.0, player["z"] + dz * speed):
        player["z"] += dz * speed

    # Gravity & Jumping
    if "Space" in keys and player["grounded"]:
        player["vy"] = 0.16
        player["grounded"] = False

    player["vy"] -= 0.008
    next_y = player["y"] + player["vy"]
    if is_solid(player["x"], next_y - 1.6, player["z"]):
        player["vy"] = 0.0
        player["grounded"] = True
        player["y"] = round(next_y - 1.6) + 2.1
    else:
        player["y"] = next_y
        player["grounded"] = False

    # Respawn if player falls off the island
    if player["y"] < -15:
        player["x"], player["y"], player["z"], player["vy"] = 0.0, 6.0, 0.0, 0.0

    # Sync camera
    camera.position.set(player["x"], player["y"], player["z"])
    camera.rotation.y = player["yaw"]
    camera.rotation.x = player["pitch"]

    # Highlight targeted block
    raycaster.setFromCamera(center, camera)
    hits = raycaster.intersectObjects(to_js(block_meshes))
    if hits.length > 0 and hits[0].distance <= 6.0:
        p = hits[0].object.position
        outline.position.set(p.x, p.y, p.z)
        outline.visible = True
    else:
        outline.visible = False

    renderer.render(scene, camera)
    window.requestAnimationFrame(animate_proxy)

animate_proxy = create_proxy(animate)
window.requestAnimationFrame(animate_proxy)
