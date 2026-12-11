
from pyscript import window, document
from pyodide.ffi import create_proxy, to_js
import math

from core.config import (
    CONFIG,
    PLAYER_HALF_W,
    PLAYER_HEIGHT,
    EYE_HEIGHT
)

from world.textures import load_textures

THREE = window.THREE


def js_obj(py_dict):
    return to_js(py_dict, dict_converter=window.Object.fromEntries)


# ==========================================
# 1. GAME STATE
# ==========================================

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

scene = THREE.Scene.new()
scene.background = THREE.Color.new(CONFIG["sky_color"])
scene.fog = THREE.Fog.new(
    CONFIG["sky_color"],
    CONFIG["fog_near"],
    CONFIG["fog_far"]
)

camera = THREE.PerspectiveCamera.new(
    75,
    window.innerWidth / window.innerHeight,
    0.1,
    1000
)
camera.rotation.order = "YXZ"

renderer = THREE.WebGLRenderer.new(
    js_obj({"antialias": False})
)
renderer.setSize(window.innerWidth, window.innerHeight)
renderer.setPixelRatio(window.devicePixelRatio)
document.body.appendChild(renderer.domElement)

scene.add(THREE.AmbientLight.new(0xffffff, 0.72))

sun = THREE.DirectionalLight.new(0xffffff, 0.65)
sun.position.set(20, 40, 15)
scene.add(sun)


# ==========================================
# 3. TEXTURES
# ==========================================

TEXTURES = load_textures()

grass_top_tex = TEXTURES["grass_top"]
grass_side_tex = TEXTURES["grass_side"]
dirt_tex = TEXTURES["dirt"]
stone_tex = TEXTURES["stone"]


# ==========================================
# 4. BLOCK MATERIALS
# ==========================================

MATERIALS = {
    "grass": to_js([
        THREE.MeshLambertMaterial.new(
            js_obj({"map": grass_side_tex})
        ),
        THREE.MeshLambertMaterial.new(
            js_obj({"map": grass_side_tex})
        ),
        THREE.MeshLambertMaterial.new(
            js_obj({"map": grass_top_tex})
        ),
        THREE.MeshLambertMaterial.new(
            js_obj({"map": dirt_tex})
        ),
        THREE.MeshLambertMaterial.new(
            js_obj({"map": grass_side_tex})
        ),
        THREE.MeshLambertMaterial.new(
            js_obj({"map": grass_side_tex})
        ),
    ]),

    "dirt": THREE.MeshLambertMaterial.new(
        js_obj({"map": dirt_tex})
    ),

    "stone": THREE.MeshLambertMaterial.new(
        js_obj({"map": stone_tex})
    ),
}


# ==========================================
# 5. VOXEL WORLD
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

        h = round(
            math.sin(x * 0.35) * 1.8
            + math.cos(z * 0.35) * 1.8
        )

        for y in range(-3, h + 1):

            if y == h:
                add_block(x, y, z, "grass")

            elif y >= h - 2:
                add_block(x, y, z, "dirt")

            else:
                add_block(x, y, z, "stone")


edges = THREE.EdgesGeometry.new(
    THREE.BoxGeometry.new(1.005, 1.005, 1.005)
)

outline = THREE.LineSegments.new(
    edges,
    THREE.LineBasicMaterial.new(
        js_obj({"color": 0x000000})
    )
)

outline.visible = False
scene.add(outline)


# ==========================================
# 6. COLLISION HELPERS
# ==========================================

def get_player_aabb(px, py, pz):
    feet_y = py - EYE_HEIGHT

    return (
        px - PLAYER_HALF_W,
        px + PLAYER_HALF_W,
        feet_y,
        feet_y + PLAYER_HEIGHT,
        pz - PLAYER_HALF_W,
        pz + PLAYER_HALF_W,
    )


def box_intersects_block(aabb, bx, by, bz):
    min_x, max_x, min_y, max_y, min_z, max_z = aabb

    return (
        max_x > bx - 0.5 and min_x < bx + 0.5
        and max_y > by - 0.5 and min_y < by + 0.5
        and max_z > bz - 0.5 and min_z < bz + 0.5
    )


def collides_with_world(px, py, pz):
    aabb = get_player_aabb(px, py, pz)

    min_x, max_x, min_y, max_y, min_z, max_z = aabb

    for bx in range(
        math.floor(min_x + 0.5),
        math.floor(max_x + 0.5) + 1
    ):
        for by in range(
            math.floor(min_y + 0.5),
            math.floor(max_y + 0.5) + 1
        ):
            for bz in range(
                math.floor(min_z + 0.5),
                math.floor(max_z + 0.5) + 1
            ):

                if (
                    (bx, by, bz) in world_blocks
                    and box_intersects_block(aabb, bx, by, bz)
                ):
                    return True

    return False


# ==========================================
# 7. SAFE SPAWN SEARCH
# ==========================================

def find_safe_spawn(target_x, target_y, target_z):

    candidates = []

    # Build a map of the highest block in each column.
    column_tops = {}

    for bx, by, bz in world_blocks:

        column = (bx, bz)

        if (
            column not in column_tops
            or by > column_tops[column]
        ):
            column_tops[column] = by

    # Search outward from the target.
    for dx in range(-12, 13):
        for dz in range(-12, 13):

            x = target_x + dx * 0.5
            z = target_z + dz * 0.5

            min_x = math.floor(
                x - PLAYER_HALF_W + 0.5
            )
            max_x = math.floor(
                x + PLAYER_HALF_W + 0.5
            )

            min_z = math.floor(
                z - PLAYER_HALF_W + 0.5
            )
            max_z = math.floor(
                z + PLAYER_HALF_W + 0.5
            )

            # Find the highest surface overlapping the player.
            surface_y = None

            for bx in range(min_x, max_x + 1):
                for bz in range(min_z, max_z + 1):

                    top = column_tops.get((bx, bz))

                    if top is not None:
                        if surface_y is None or top > surface_y:
                            surface_y = top

            if surface_y is None:
                continue

            # Position the player's feet just above the surface.
            y = surface_y + 0.5 + 0.001 + EYE_HEIGHT

            # Reject positions that intersect blocks.
            if collides_with_world(x, y, z):
                continue

            # Compare full 3D distance to the original target.
            distance = (
                (x - target_x) ** 2
                + (y - target_y) ** 2
                + (z - target_z) ** 2
            )

            candidates.append((distance, x, y, z))

    if not candidates:
        return target_x, target_y + 10.0, target_z

    # Closest safe position wins.
    candidates.sort(key=lambda candidate: candidate[0])

    _, x, y, z = candidates[0]

    return x, y, z


# Initial spawn.
spawn_x, spawn_y, spawn_z = find_safe_spawn(
    0.0, 5.0, 0.0
)

player["x"] = spawn_x
player["y"] = spawn_y
player["z"] = spawn_z


# ==========================================
# 8. UI
# ==========================================

document.getElementById("loading").style.display = "none"


def create_ui_element(tag, text, css_text):
    el = document.createElement(tag)
    el.textContent = text
    el.style.cssText = css_text
    document.body.appendChild(el)
    return el


hud_el = create_ui_element(
    "div",
    "Click screen to play • WASD Move • Space Jump • "
    "Left-Click Break • Right-Click Place • F Full Screen",
    "position:fixed; top:14px; left:14px; color:white; "
    "background:rgba(0,0,0,0.55); padding:10px 14px; "
    "border-radius:8px; font-size:14px; z-index:10; "
    "pointer-events:none;"
)

fs_btn = create_ui_element(
    "button",
    "⛶ Full Screen",
    "position:fixed; top:14px; right:14px; color:white; "
    "background:rgba(0,0,0,0.65); "
    "border:1px solid rgba(255,255,255,0.3); "
    "padding:8px 14px; border-radius:8px; "
    "font-size:14px; cursor:pointer; z-index:10;"
)

crosshair_el = create_ui_element(
    "div",
    "+",
    "position:fixed; top:50%; left:50%; "
    "transform:translate(-50%,-50%); "
    "color:rgba(255,255,255,0.9); font-size:26px; "
    "font-weight:bold; pointer-events:none; z-index:15; "
    "text-shadow:1px 1px 2px black;"
)


# ==========================================
# 9. FULLSCREEN & INPUT
# ==========================================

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

        player["pitch"] = max(
            -1.55,
            min(
                1.55,
                player["pitch"] - e.movementY * 0.0022
            )
        )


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

        bx = int(hit.object.position.x)
        by = int(hit.object.position.y)
        bz = int(hit.object.position.z)

        if e.button == 0:
            remove_block(bx, by, bz)

        elif e.button == 2:
            nx = bx + round(hit.face.normal.x)
            ny = by + round(hit.face.normal.y)
            nz = bz + round(hit.face.normal.z)

            player_box = get_player_aabb(
                player["x"],
                player["y"],
                player["z"]
            )

            if not box_intersects_block(player_box, nx, ny, nz):
                add_block(nx, ny, nz, player["selected_block"])


def on_resize(e):
    camera.aspect = window.innerWidth / window.innerHeight
    camera.updateProjectionMatrix()
    renderer.setSize(window.innerWidth, window.innerHeight)


fs_btn.addEventListener(
    "click",
    create_proxy(toggle_fullscreen)
)

document.addEventListener(
    "fullscreenchange",
    create_proxy(on_fullscreen_change)
)

window.addEventListener("keydown", create_proxy(on_keydown))
window.addEventListener("keyup", create_proxy(on_keyup))
window.addEventListener("mousemove", create_proxy(on_mousemove))
window.addEventListener("mousedown", create_proxy(on_mousedown))

window.addEventListener(
    "contextmenu",
    create_proxy(lambda e: e.preventDefault())
)

window.addEventListener("resize", create_proxy(on_resize))


# ==========================================
# 10. PHYSICS
# ==========================================

def update_physics():
    speed = CONFIG["walk_speed"]

    forward_x = -math.sin(player["yaw"])
    forward_z = -math.cos(player["yaw"])

    right_x = math.cos(player["yaw"])
    right_z = -math.sin(player["yaw"])

    dx, dz = 0.0, 0.0

    if "KeyW" in keys:
        dx += forward_x
        dz += forward_z

    if "KeyS" in keys:
        dx -= forward_x
        dz -= forward_z

    if "KeyD" in keys:
        dx += right_x
        dz += right_z

    if "KeyA" in keys:
        dx -= right_x
        dz -= right_z

    length = math.hypot(dx, dz)

    if length > 0:
        dx = (dx / length) * speed
        dz = (dz / length) * speed

    if not collides_with_world(
        player["x"] + dx,
        player["y"],
        player["z"]
    ):
        player["x"] += dx

    if not collides_with_world(
        player["x"],
        player["y"],
        player["z"] + dz
    ):
        player["z"] += dz

    if "Space" in keys and player["grounded"]:
        player["vy"] = CONFIG["jump_force"]
        player["grounded"] = False

    player["vy"] -= CONFIG["gravity"]

    if not collides_with_world(
        player["x"],
        player["y"] + player["vy"],
        player["z"]
    ):
        player["y"] += player["vy"]
        player["grounded"] = False

    else:
        if player["vy"] < 0:
            feet_y = player["y"] - EYE_HEIGHT

            ground_block_y = math.floor(
                feet_y + player["vy"] + 0.5
            )

            player["y"] = ground_block_y + 0.5 + EYE_HEIGHT
            player["grounded"] = True

        player["vy"] = 0.0

    # Respawn if the player falls out of the world.
    if player["y"] < -15:

        player["x"], player["y"], player["z"] = find_safe_spawn(
            0.0, 5.0, 0.0
        )

        player["vy"] = 0.0
        player["grounded"] = False


# ==========================================
# 11. GAME LOOP
# ==========================================

def animate(timestamp):
    update_physics()

    camera.position.set(
        player["x"],
        player["y"],
        player["z"]
    )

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
