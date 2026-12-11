from pyscript import window, document
from pyodide.ffi import create_proxy, to_js
import math

THREE = window.THREE

def js_obj(py_dict):
    return to_js(py_dict, dict_converter=window.Object.fromEntries)

# ==========================================
# 1. GAME CONFIG & STATE
# ==========================================
CONFIG = {
    "sky_color": 0x78A7FF,
    "fog_near": 18,
    "fog_far": 45,
    "walk_speed": 0.08,
    "jump_force": 0.16,
    "gravity": 0.008,
    "reach_distance": 6.0,
    "world_radius": 10,
}

player = {
    "x": 0.0, "y": 5.0, "z": 0.0,
    "vy": 0.0, "yaw": 0.0, "pitch": 0.0,
    "grounded": False,
    "selected_block": "grass",
}

keys = set()
world_blocks = {}
block_meshes = []

# ==========================================
# 2. SCENE, CAMERA & RENDERER
# ==========================================
document.getElementById("loading").style.display = "none"

scene = THREE.Scene.new()
scene.background = THREE.Color.new(CONFIG["sky_color"])
scene.fog = THREE.Fog.new(CONFIG["sky_color"], CONFIG["fog_near"], CONFIG["fog_far"])

camera = THREE.PerspectiveCamera.new(75, window.innerWidth / window.innerHeight, 0.1, 1000)
camera.rotation.order = "YXZ"

renderer = THREE.WebGLRenderer.new(js_obj({"antialias": False}))
renderer.setSize(window.innerWidth, window.innerHeight)
renderer.setPixelRatio(window.devicePixelRatio)
document.body.appendChild(renderer.domElement)

scene.add(THREE.AmbientLight.new(0xffffff, 0.72))
sun = THREE.DirectionalLight.new(0xffffff, 0.65)
sun.position.set(20, 40, 15)
scene.add(sun)

# ==========================================
# 3. UPLOADED TEXTURES (from textures/ folder)
# ==========================================
texture_loader = THREE.TextureLoader.new()

def load_pixel_texture(file_path):
    tex = texture_loader.load(file_path)
    tex.magFilter = THREE.NearestFilter
    tex.minFilter = THREE.NearestFilter
    return tex

grass_top_tex  = load_pixel_texture("textures/grass_top.png")
grass_side_tex = load_pixel_texture("textures/grass_side.png")
dirt_tex       = load_pixel_texture("textures/dirt.png")
stone_tex      = load_pixel_texture("textures/stone.png")

MATERIALS = {
    "grass": to_js([
        THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
        THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
        THREE.MeshLambertMaterial.new(js_obj({"map": grass_top_tex})),
        THREE.MeshLambertMaterial.new(js_obj({"map": dirt_tex})),
        THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
        THREE.MeshLambertMaterial.new(js_obj({"map": grass_side_tex})),
    ]),
    "dirt":  THREE.MeshLambertMaterial.new(js_obj({"map": dirt_tex})),
    "stone": THREE.MeshLambertMaterial.new(js_obj({"map": stone_tex})),
}

# ==========================================
# 4. VOXEL WORLD & SMOOTH HILLS
# ==========================================
box_geo = THREE.BoxGeometry.new(1, 1, 1)

def add_block(x, y, z, b_type):
    if (x, y, z) in world_blocks:
        return
    cube = THREE.Mesh.new(box_geo, MATERIALS[b_type])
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

r = CONFIG["world_radius"]
for x in range(-r, r):
    for z in range(-r, r):
        h = round(math.sin(x * 0.35) * 1.8 + math.cos(z * 0.35) * 1.8)
        for y in range(-3, h + 1):
            if y == h:
                add_block(x, y, z, "grass")
            elif y >= h - 2:
                add_block(x, y, z, "dirt")
            else:
                add_block(x, y, z, "stone")

edges = THREE.EdgesGeometry.new(THREE.BoxGeometry.new(1.005, 1.005, 1.005))
outline = THREE.LineSegments.new(edges, THREE.LineBasicMaterial.new(js_obj({"color": 0x000000})))
outline.visible = False
scene.add(outline)

# ==========================================
# 5. CONTROLS, UI & FULL-SCREEN HANDLER
# ==========================================
hud_el = document.getElementById("hud")
fs_btn = document.getElementById("fs-btn")

def toggle_fullscreen(event=None):
    if not document.fullscreenElement:
        document.documentElement.requestFullscreen()
    else:
        document.exitFullscreen()

def on_fullscreen_change(event):
    is_fs = bool(document.fullscreenElement)
    hud_el.style.display = "none" if is_fs else "block"
    fs_btn.style.display = "none" if is_fs else "block"

def on_keydown(e):
    keys.add(e.code)
    if e.key.lower() == "f":
        toggle_fullscreen()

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
    if hits.length > 0 and hits[0].distance <= CONFIG["reach_distance"]:
        hit = hits[0]
        bx, by, bz = int(hit.object.position.x), int(hit.object.position.y), int(hit.object.position.z)
        if e.button == 0:
            remove_block(bx, by, bz)
        elif e.button == 2:
            nx = bx + round(hit.face.normal.x)
            ny = by + round(hit.face.normal.y)
            nz = bz + round(hit.face.normal.z)
            add_block(nx, ny, nz, player["selected_block"])

def on_resize(e):
    camera.aspect = window.innerWidth / window.innerHeight
    camera.updateProjectionMatrix()
    renderer.setSize(window.innerWidth, window.innerHeight)

fs_btn.addEventListener("click", create_proxy(toggle_fullscreen))
document.addEventListener("fullscreenchange", create_proxy(on_fullscreen_change))
window.addEventListener("keydown", create_proxy(on_keydown))
window.addEventListener("keyup", create_proxy(on_keyup))
window.addEventListener("mousemove", create_proxy(on_mousemove))
window.addEventListener("mousedown", create_proxy(on_mousedown))
window.addEventListener("contextmenu", create_proxy(lambda e: e.preventDefault()))
window.addEventListener("resize", create_proxy(on_resize))

# ==========================================
# 6. PHYSICS & RENDER LOOP
# ==========================================
def is_solid(x, y, z):
    return (round(x), round(y), round(z)) in world_blocks

def animate(timestamp):
    speed = CONFIG["walk_speed"]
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

    if "Space" in keys and player["grounded"]:
        player["vy"] = CONFIG["jump_force"]
        player["grounded"] = False

    player["vy"] -= CONFIG["gravity"]
    next_y = player["y"] + player["vy"]
    if is_solid(player["x"], next_y - 1.6, player["z"]):
        player["vy"] = 0.0
        player["grounded"] = True
        player["y"] = round(next_y - 1.6) + 2.1
    else:
        player["y"] = next_y
        player["grounded"] = False

    if player["y"] < -15:
        player["x"], player["y"], player["z"], player["vy"] = 0.0, 6.0, 0.0, 0.0

    camera.position.set(player["x"], player["y"], player["z"])
    camera.rotation.y = player["yaw"]
    camera.rotation.x = player["pitch"]

    raycaster.setFromCamera(center, camera)
    hits = raycaster.intersectObjects(to_js(block_meshes))
    if hits.length > 0 and hits[0].distance <= CONFIG["reach_distance"]:
        p = hits[0].object.position
        outline.position.set(p.x, p.y, p.z)
        outline.visible = True
    else:
        outline.visible = False

    renderer.render(scene, camera)
    window.requestAnimationFrame(animate_proxy)

animate_proxy = create_proxy(animate)
window.requestAnimationFrame(animate_proxy)
