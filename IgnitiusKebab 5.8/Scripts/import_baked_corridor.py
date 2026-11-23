"""
Unreal Engine 5.8 Editor Python script — 1-Click Importer for Baked 4K Corridor
Imports:
  - `temp/corridor_b2_baked.fbx` -> `/Game/Corridor/Meshes/SM_Corridor_B2_Baked`
  - `temp/T_Corridor_Baked_4K.png` -> `/Game/Corridor/Textures/T_Corridor_Baked_4K`
Creates 1 ultra-lightweight Unlit material (`M_Corridor_Baked4K`), enables exact
`UseComplexAsSimple` hitboxes, and places it in `/Game/Corridor/Maps/CorridorMap`.

How to run in UE 5.8:
  Narzędzia -> Wykonaj skrypt Pythona...
  select: IgnitiusKebab 5.8/Scripts/import_baked_corridor.py
"""

import os
import unreal

PROJECT_DIR = unreal.Paths.project_dir()
TEMP_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "temp"))
FBX_PATH = os.path.join(TEMP_DIR, "corridor_b2_baked.fbx")
TEX_PATH = os.path.join(TEMP_DIR, "T_Corridor_Baked_4K.png")

DEST_MESH_DIR = "/Game/Corridor/Meshes"
DEST_TEX_DIR = "/Game/Corridor/Textures"
DEST_MAT_DIR = "/Game/Corridor/Materials"
MAP_PATH = "/Game/Corridor/Maps/CorridorMap"


def import_baked_texture():
    if not os.path.exists(TEX_PATH):
        unreal.log_error(f"[BakedImport] Missing baked texture: {TEX_PATH}")
        return None
    task = unreal.AssetImportTask()
    task.filename = TEX_PATH
    task.destination_path = DEST_TEX_DIR
    task.destination_name = "T_Corridor_Baked_4K"
    task.replace_existing = True
    task.automated = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    tex = unreal.EditorAssetLibrary.load_asset(f"{DEST_TEX_DIR}/T_Corridor_Baked_4K")
    if tex:
        tex.set_editor_property("srgb", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
    return tex


def create_baked_unlit_material(tex):
    mat_name = "M_Corridor_Baked4K"
    mat_path = f"{DEST_MAT_DIR}/{mat_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        unreal.EditorAssetLibrary.delete_asset(mat_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary
    mat = asset_tools.create_asset(mat_name, DEST_MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)

    tex_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -300, 0)
    tex_node.set_editor_property("texture", tex)
    mel.connect_material_property(tex_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def import_baked_mesh(mat):
    if not os.path.exists(FBX_PATH):
        unreal.log_error(f"[BakedImport] Missing baked FBX: {FBX_PATH}")
        return None

    task = unreal.AssetImportTask()
    task.filename = FBX_PATH
    task.destination_path = DEST_MESH_DIR
    task.destination_name = "SM_Corridor_B2_Baked"
    task.replace_existing = True
    task.automated = True
    task.save = True

    options = unreal.FbxImportUI()
    options.import_mesh = True
    options.import_textures = False
    options.import_materials = False
    options.automated_import_should_detect_type = False
    options.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH

    sm_data = options.static_mesh_import_data
    sm_data.combine_meshes = True
    sm_data.auto_generate_collision = False
    sm_data.convert_scene = True
    sm_data.convert_scene_unit = True

    task.options = options
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = unreal.EditorAssetLibrary.load_asset(f"{DEST_MESH_DIR}/SM_Corridor_B2_Baked")
    if not mesh:
        return None

    mesh.set_material(0, mat)
    body_setup = mesh.get_editor_property("body_setup")
    if body_setup:
        body_setup.set_editor_property(
            "collision_trace_flag",
            unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE,
        )
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return mesh


def place_in_corridor_map(mesh):
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        level_sub.load_level(MAP_PATH)
    else:
        level_sub.new_level(MAP_PATH)

    for act in actor_sub.get_all_level_actors():
        label = act.get_actor_label()
        if label in ("Temp_PlaceholderFloor", "Corridor_B2_Mesh", "Corridor_B2_Baked_Mesh") or label.startswith("Corridor_LEDLight_") or label.startswith("Hitbox_"):
            actor_sub.destroy_actor(act)

    actor = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    actor.set_actor_label("Corridor_B2_Baked_Mesh")
    smc = actor.static_mesh_component
    smc.set_static_mesh(mesh)
    smc.set_collision_profile_name("BlockAll")

    level_sub.save_current_level()
    unreal.log(f"[BakedImport] Placed SM_Corridor_B2_Baked in {MAP_PATH}! (1 mesh, 1 Unlit 4K texture, exact hitboxes)")


def main():
    unreal.log("=== IgnitiusKebab 5.8: Importing Baked 4K Corridor ===")
    tex = import_baked_texture()
    if not tex:
        return
    mat = create_baked_unlit_material(tex)
    mesh = import_baked_mesh(mat)
    if mesh:
        place_in_corridor_map(mesh)
    unreal.log("=== Baked 4K Corridor Import DONE! ===")


if __name__ == "__main__":
    main()
