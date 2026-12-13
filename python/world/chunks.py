
import math


def chunk_coords(x, z, chunk_size):
    return (
        math.floor(x / chunk_size),
        math.floor(z / chunk_size)
    )


def build_chunks(
    world_blocks,
    chunk_size,
    materials,
    box_geo,
    THREE
):
    """
    Creates instanced meshes grouped by chunk and block type.

    world_blocks:
        {(x, y, z): block_type}

    Returns:
        chunk_meshes: list of Three.js meshes
        mesh_blocks: maps mesh UUIDs to their block positions
    """

    grouped = {}

    for (x, y, z), block_type in world_blocks.items():
        cx, cz = chunk_coords(x, z, chunk_size)

        key = (cx, cz, block_type)

        if key not in grouped:
            grouped[key] = []

        grouped[key].append((x, y, z))

    chunk_meshes = []
    mesh_blocks = {}

    dummy = THREE.Object3D.new()

    for key, positions in grouped.items():
        cx, cz, block_type = key

        mesh = THREE.InstancedMesh.new(
            box_geo,
            materials[block_type],
            len(positions)
        )

        for i, (x, y, z) in enumerate(positions):
            dummy.position.set(x, y, z)
            dummy.updateMatrix()
            mesh.setMatrixAt(i, dummy.matrix)

        mesh.instanceMatrix.needsUpdate = True

        scene_mesh = mesh
        chunk_meshes.append(scene_mesh)

        mesh_blocks[mesh.uuid] = positions

    return chunk_meshes, mesh_blocks
