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

PLAYER_HALF_W = 0.3   # 0.6 blocks wide
PLAYER_HEIGHT = 1.8   # 1.8 blocks tall
EYE_HEIGHT = 1.62     # Camera height above player's feet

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
# 5. HITBOX COLLISION HELPERS
# ==========================================
def get_player_aabb(px, py, pz):
    feet_y = py - EYE_HEIGHT
    return (
        px - PLAYER_HALF_W, px + PLAYER_HALF_W,
        feet_y, feet_y + PLAYER_HEIGHT,
        pz - PLAYER_HALF_W, pz + PLAYER_HALF_W,
    )

def box_intersects_block(aabb, bx, by, bz):
    min_x, max_x, min_y, max_y, min_z, max_z = aabb
    return (
        max_x > bx - 0.5 and min_x < bx + 0.5 and
        max_y >
