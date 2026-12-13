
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
from world.generation import generate_world_blocks
from world.chunks import build_chunks, chunk_coords

THREE = window.THREE


def js_obj(py_dict):
    return to_js(py_dict, dict_converter=window.Object.fromEntries)


Block_Action_delay = 0.03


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
held_buttons = set()
block_action_timer = 0.0

world_blocks = {}
chunk_meshes = []
mesh_blocks = {}

# Highest block in each X/Z column.
column_tops = {}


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
            js_obj({
                "map": grass_top_tex,
                "color": 0x91BD59
            })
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
# 5. VOXEL WORLD & CHUNKS
# ==========================================

box_geo = THREE.BoxGeometry.new(1, 1, 1)


def rebuild_chunks():
    global chunk_meshes, mesh_blocks

    for mesh in chunk_meshes:
        scene.remove(mesh)

    chunk_meshes = []
    mesh_blocks = {}

    chunk_meshes, mesh_blocks = build_chunks(
        world_blocks,
        CONFIG["chunk_size"],
        MATERIALS,
        box_geo,
        THREE
    )

    for mesh in chunk_meshes:
        scene.add(mesh)


def rebuild_chunk(cx, cz):
    global chunk_meshes, mesh_blocks

    remaining_meshes = []

    for mesh in chunk_meshes:
        mesh_id = str(mesh.uuid)
        positions = mesh_blocks.get(mesh_id, [])

        if positions:
            first_x, first_y, first_z = positions[0]

            old_cx, old_cz = chunk_coords(
                first_x,
                first_z,
                CONFIG["chunk_size"]
            )

            if old_cx == cx and old_cz == cz:
                scene.remove(mesh)
                mesh_blocks.pop(mesh_id, None)
                continue

        remaining_meshes.append(mesh)

    chunk_meshes = remaining_meshes

    chunk_blocks = {}

    for position, block_type in world_blocks.items():
        x, y, z = position

        block_cx, block_cz = chunk_coords(
            x,
            z,
            CONFIG["chunk_size"]
        )

        if block_cx == cx and block_cz == cz:
            chunk_blocks[position] = block_type

    if chunk_blocks:
        new_meshes, new_mesh_blocks = build_chunks(
            chunk_blocks,
            CONFIG["chunk_size"],
            MATERIALS,
            box_geo,
            THREE
        )

        for mesh in new_meshes:
            scene.add(mesh)

        chunk_meshes.extend(new_meshes)
        mesh_blocks.update(new_mesh_blocks)


def add_block(x, y, z, b_type):
    position = (int(x), int(y), int(z))

    if position in world_blocks:
        return

    world_blocks[position] = b_type

    # Update the column height.
    column_key = (position[0], position[2])

    current_top = column_tops.get(column_key)

    if current_top is None or position[1] > current_top:
        column_tops[column_key] = position[1]

    cx, cz = chunk_coords(
        position[0],
        position[2],
        CONFIG["chunk_size"]
    )

    rebuild_chunk(cx, cz)


def remove_block(x, y, z):
    position = (int(x), int(y), int(z))

    if position not in world_blocks:
        return

    del world_blocks[position]

    # Update the column height if the top block was removed.
    column_key = (position[0], position[2])

    if column_tops.get(column_key) == position[1]:
        new_top = None

        # Search downwards for the next remaining block.
        for check_y in range(position[1] - 1, -129, -1):
            if (position[0], check_y, position[2]) in world_blocks:
                new_top = check_y
                break

        if new_top is None:
            column_tops.pop(column_key, None)
        else:
            column_tops[column_key] = new_top

    cx, cz = chunk_coords(
        position[0],
        position[2],
        CONFIG["chunk_size"]
    )

    rebuild_chunk(cx, cz)


# Generate terrain.
block_radius = (
    CONFIG["world_chunk_radius"]
    * CONFIG["chunk_size"]
)

for x, y, z, block_type in generate_world_blocks(
    block_radius
):
    world_blocks[(x, y, z)] = block_type


# Build the height map once after terrain generation.
for (x, y, z) in world_blocks:
    key = (x, z)

    if key not in column_tops or y > column_tops[key]:
        column_tops[key] = y


# Build initial chunks.
rebuild_chunks()


# Block selection outline.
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
# 7. FAST SAFE SPAWN SEARCH
# ==========================================


def find_safe_spawn(target_x, target_y, target_z):
    best = None
    best_distance = float("inf")

    # Search around the target, including half-block positions.
    for dx in range(-12, 13):
        for dz in range(-12, 13):
            x = target_x + dx * 0.5
            z = target_z + dz * 0.5

            min_x = x - PLAYER_HALF_W
            max_x = x + PLAYER_HALF_W
            min_z = z - PLAYER_HALF_W
            max_z = z + PLAYER_HALF_W

            # Find possible floor blocks under the player's footprint.
            possible_floors = set()

            for bx in range(
                math.floor(min_x + 0.5),
                math.floor(max_x + 0.5) + 1
            ):
                for bz in range(
                    math.floor(min_z + 0.5),
                    math.floor(max_z + 0.5) + 1
                ):
                    top = column_tops.get((bx, bz))

                    if top is not None:
                        possible_floors.add(top)

            # Check candidate floors, not just the highest one.
            for floor_y in range(-128, 129):
                if not any(
                    (bx, floor_y, bz) in world_blocks
                    for bx in range(
                        math.floor(min_x + 0.5),
                        math.floor(max_x + 0.5) + 1
                    )
                    for bz in range(
                        math.floor(min_z + 0.5),
                        math.floor(max_z + 0.5) + 1
                    )
                ):
                    continue

                y = floor_y + 0.501 + EYE_HEIGHT

                if collides_with_world(x, y, z):
                    continue

                distance = (
                    (x - target_x) ** 2
                    + (y - target_y) ** 2
                    + (z - target_z) ** 2
                )

                if distance < best_distance:
                    best_distance = distance
                    best = (x, y, z)

    if best is None:
        return target_x, target_y + 10.0, target_z

    return best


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
    "Hold Left-Click Break • Hold Right-Click Place • F Full Screen",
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

    if e.key.lower() == "f" and not e.repeat:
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


# ==========================================
# 10. BLOCK TARGETING & ACTIONS
# ==========================================

def get_targeted_block():
    raycaster.setFromCamera(center, camera)

    hits = raycaster.intersectObjects(to_js(chunk_meshes))

    if hits.length == 0:
        return None

    hit = hits[0]

    if hit.distance > CONFIG["reach_distance"]:
        return None

    mesh_id = str(hit.object.uuid)
    positions = mesh_blocks.get(mesh_id)

    if positions is None:
        return None

    instance_id = int(hit.instanceId)

    if instance_id < 0 or instance_id >= len(positions):
        return None

    bx, by, bz = positions[instance_id]

    return hit, bx, by, bz


def perform_block_action(button):
    target = get_targeted_block()

    if target is None:
        return

    hit, bx, by, bz = target

    if button == 0:
        remove_block(bx, by, bz)

    elif button == 2:
        nx = bx + round(hit.face.normal.x)
        ny = by + round(hit.face.normal.y)
        nz = bz + round(hit.face.normal.z)

        player_box = get_player_aabb(
            player["x"],
            player["y"],
            player["z"]
        )

        if not box_intersects_block(
            player_box, nx, ny, nz
        ):
            add_block(
                nx,
                ny,
                nz,
                player["selected_block"]
            )


def on_mousedown(e):
    global block_action_timer

    if document.pointerLockElement != renderer.domElement:
        renderer.domElement.requestPointerLock()
        return

    if e.button not in (0, 2):
        return

    held_buttons.add(e.button)

    if block_action_timer <= 0:
        perform_block_action(e.button)
        block_action_timer = Block_Action_delay


def on_mouseup(e):
    held_buttons.discard(e.button)


def on_window_blur(e):
    held_buttons.clear()
    keys.clear()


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
window.addEventListener("mouseup", create_proxy(on_mouseup))
window.addEventListener("blur", create_proxy(on_window_blur))

window.addEventListener(
    "contextmenu",
    create_proxy(lambda e: e.preventDefault())
)

window.addEventListener("resize", create_proxy(on_resize))


# ==========================================
# 11. PHYSICS
# ==========================================

def update_physics(dt):
    speed = CONFIG["walk_speed"] * 60 * dt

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

    # Horizontal collision.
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

    # Jump.
    if "Space" in keys and player["grounded"]:
        player["vy"] = CONFIG["jump_force"] * 60
        player["grounded"] = False

    gravity = CONFIG["gravity"] * 3600

    dy = (
        player["vy"] * dt
        - 0.5 * gravity * dt * dt
    )

    next_y = player["y"] + dy

    # Vertical collision.
    if not collides_with_world(
        player["x"],
        next_y,
        player["z"]
    ):
        player["y"] = next_y
        player["vy"] -= gravity * dt
        player["grounded"] = False

    else:
        if player["vy"] < 0:
            feet_y = player["y"] - EYE_HEIGHT

            ground_block_y = math.floor(
                feet_y + dy + 0.5
            )

            player["y"] = (
                ground_block_y + 0.5 + EYE_HEIGHT
            )

            player["grounded"] = True

        player["vy"] = 0.0

    # Respawn.
    if player["y"] < -15:
        player["x"], player["y"], player["z"] = find_safe_spawn(
            0.0, 5.0, 0.0
        )

        player["vy"] = 0.0
        player["grounded"] = True


# ==========================================
# 12. GAME LOOP
# ==========================================

previous_timestamp = None


def animate(timestamp):
    global previous_timestamp, block_action_timer

    if previous_timestamp is None:
        dt = 1 / 60
    else:
        dt = (timestamp - previous_timestamp) / 1000

    previous_timestamp = timestamp
    dt = min(dt, 0.05)

    update_physics(dt)

    # Repeat held actions.
    if held_buttons:
        block_action_timer -= dt

        if block_action_timer <= 0:
            button = 0 if 0 in held_buttons else 2
            perform_block_action(button)
            block_action_timer = Block_Action_delay
    else:
        block_action_timer = 0.0

    camera.position.set(
        player["x"],
        player["y"],
        player["z"]
    )

    camera.rotation.y = player["yaw"]
    camera.rotation.x = player["pitch"]

    target = get_targeted_block()

    if target is not None:
        hit, bx, by, bz = target
        outline.position.set(bx, by, bz)
        outline.visible = True
    else:
        outline.visible = False

    renderer.render(scene, camera)
    window.requestAnimationFrame(animate_proxy)


animate_proxy = create_proxy(animate)
window.requestAnimationFrame(animate_proxy)
