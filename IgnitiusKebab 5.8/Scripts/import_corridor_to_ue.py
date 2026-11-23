"""
Unreal Engine 5.8 Editor Python script — Option A-Hybrid Importer
Imports `temp/corridor_b2.fbx`, assigns clean PBR materials, enables exact
wall/furniture hitboxes (UseComplexAsSimple), places the corridor in
`/Game/Corridor/Maps/CorridorMap`, sets up indoor ceiling lights + NavMesh +
PlayerStart, and saves the level.

How to run inside Unreal Editor 5.8:
  1. First run `temp/generate_corridor_blender.py` in Blender (produces `temp/corridor_b2.fbx`).
  2. In UE 5.8: Narzędzia -> Wykonaj skrypt Pythona...
     select: IgnitiusKebab 5.8/Scripts/import_corridor_to_ue.py
  3. Press Play in `/Game/Corridor/Maps/CorridorMap`!
"""

import os
import unreal

PROJECT_DIR = unreal.Paths.project_dir()
FBX_PATH = os.path.abspath(os.path.join(PROJECT_DIR, "..", "temp", "corridor_b2.fbx"))
DEST_MESH_DIR = "/Game/Corridor/Meshes"
DEST_MAT_DIR = "/Game/Corridor/Materials"
MESH_NAME = "SM_Corridor_B2"
MESH_ASSET_PATH = f"{DEST_MESH_DIR}/{MESH_NAME}"
MAP_PATH = "/Game/Corridor/Maps/CorridorMap"


def _ensure_extra_materials():
    """Ensure the extra detail materials used by the Blender script exist in /Game/Corridor/Materials/."""
    extras = [
        ("M_Corridor_Glass",       (0.55, 0.72, 0.80), 0.10, 0.10, None),
        ("M_Corridor_TabletBlue",  (0.02, 0.25, 0.85), 0.20, 0.00, (0.06, 0.40, 1.20)),
        ("M_Corridor_ExitGreen",   (0.02, 0.45, 0.12), 0.30, 0.00, (0.06, 0.85, 0.22)),
        ("M_Corridor_PosterWhite", (0.90, 0.90, 0.88), 0.65, 0.00, None),
        ("M_Corridor_TVScreen",    (0.04, 0.06, 0.10), 0.15, 0.00, (0.08, 0.14, 0.28)),
    ]
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary

    for name, rgb, rough, metal, emis in extras:
        asset_path = f"{DEST_MAT_DIR}/{name}"
        if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
            continue
        mat = asset_tools.create_asset(name, DEST_MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            continue
        c_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -350, -100)
        c_node.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        mel.connect_material_property(c_node, "", unreal.MaterialProperty.MP_BASE_COLOR)

        r_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -350, 100)
        r_node.set_editor_property("r", float(rough))
        mel.connect_material_property(r_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

        if metal > 0.0:
            m_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -350, 220)
            m_node.set_editor_property("r", float(metal))
            mel.connect_material_property(m_node, "", unreal.MaterialProperty.MP_METALLIC)

        if emis is not None:
            e_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -350, 340)
            e_node.set_editor_property("constant", unreal.LinearColor(emis[0], emis[1], emis[2], 1.0))
            mel.connect_material_property(e_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        mel.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)


def import_corridor_fbx():
    if not os.path.exists(FBX_PATH):
        unreal.log_error(f"[CorridorImport] FBX not found: {FBX_PATH}")
        unreal.log_error("[CorridorImport] Run temp/generate_corridor_blender.py in Blender first!")
        return None

    task = unreal.AssetImportTask()
    task.filename = FBX_PATH
    task.destination_path = DEST_MESH_DIR
    task.destination_name = MESH_NAME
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

    mesh = unreal.EditorAssetLibrary.load_asset(MESH_ASSET_PATH)
    if not mesh:
        unreal.log_error(f"[CorridorImport] Import finished but could not load {MESH_ASSET_PATH}")
        return None

    # Assign our clean PBR materials by matching slot names
    static_mats = list(mesh.get_editor_property("static_materials"))
    assigned = 0
    for idx, smat in enumerate(static_mats):
        slot_name = str(smat.get_editor_property("material_slot_name"))
        # Strip Blender suffix like ".001" if present
        clean_name = slot_name.split(".")[0]
        mat_path = f"{DEST_MAT_DIR}/{clean_name}"
        if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
            mat_asset = unreal.EditorAssetLibrary.load_asset(mat_path)
            if mat_asset:
                mesh.set_material(idx, mat_asset)
                assigned += 1
    unreal.log(f"[CorridorImport] Assigned {assigned}/{len(static_mats)} PBR materials on {MESH_NAME}.")

    # Enable exact per-triangle collision for static corridor architecture (UseComplexAsSimple)
    body_setup = mesh.get_editor_property("body_setup")
    if body_setup:
        body_setup.set_editor_property(
            "collision_trace_flag",
            unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE,
        )
        unreal.log("[CorridorImport] Enabled UseComplexAsSimple collision (exact wall/furniture hitboxes).")

    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return mesh


def populate_corridor_map(corridor_mesh):
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    if not unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        level_sub.new_level(MAP_PATH)
    else:
        level_sub.load_level(MAP_PATH)

    # Clean up old placeholder floor / previous corridor imports, lights & old furniture hitboxes
    all_actors = actor_sub.get_all_level_actors()
    player_start = None
    nav_mesh = None
    sky_light = None
    for act in all_actors:
        label = act.get_actor_label()
        if (
            label in ("Temp_PlaceholderFloor", "Corridor_B2_Mesh", "Corridor_B2_Baked_Mesh", "Indoor_FillDirectionalLight")
            or label.startswith("Corridor_LEDLight_")
            or label.startswith("Hitbox_")
        ):
            actor_sub.destroy_actor(act)
        elif label == "Corridor_PlayerStart" or isinstance(act, unreal.PlayerStart):
            player_start = act
        elif label == "Corridor_NavMesh" or isinstance(act, unreal.NavMeshBoundsVolume):
            nav_mesh = act
        elif label == "Indoor_SkyLight" or isinstance(act, unreal.SkyLight):
            sky_light = act

    # Soft movable ambient fill (no "Rebuild Lighting" warning)
    if sky_light:
        sky_light.light_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        sky_light.light_component.set_editor_property("intensity", 0.25)

    # Spawn corridor mesh at world origin
    corridor_actor = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
    corridor_actor.set_actor_label("Corridor_B2_Mesh")
    smc = corridor_actor.static_mesh_component
    smc.set_static_mesh(corridor_mesh)
    smc.set_collision_profile_name("BlockAll")

    # Auto-reapply MI_Corridor_360Projection if already built (keeps 360° projection active!)
    mi_proj_path = f"{DEST_MAT_DIR}/MI_Corridor_360Projection"
    has_proj = unreal.EditorAssetLibrary.does_asset_exist(mi_proj_path)
    if has_proj:
        mi_proj = unreal.EditorAssetLibrary.load_asset(mi_proj_path)
        if mi_proj:
            for slot_idx in range(smc.get_num_materials()):
                smc.set_material(slot_idx, mi_proj)
            unreal.log("[CorridorImport] Auto-applied MI_Corridor_360Projection onto Corridor_B2_Mesh.")

    # Furniture proxies (sofas, ottoman, recycling bins) are now built directly into SM_Corridor_B2
    # with UseComplexAsSimple collision, so no separate invisible Hitbox_* boxes are needed!

    # Place PlayerStart inside Zone 1 (X = 2.0m = 200cm, facing +X down the 36m corridor)
    if not player_start:
        player_start = actor_sub.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(200, 0, 95))
        player_start.set_actor_label("Corridor_PlayerStart")
    else:
        player_start.set_actor_location(unreal.Vector(200, 0, 95), False, True)
        player_start.set_actor_rotation(unreal.Rotator(0, 0, 0), True)

    # Fit NavMeshBoundsVolume over entire 36m x 4m corridor
    if not nav_mesh:
        nav_mesh = actor_sub.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(1800, 0, 150))
        nav_mesh.set_actor_label("Corridor_NavMesh")
    else:
        nav_mesh.set_actor_location(unreal.Vector(1800, 0, 150), False, True)
    nav_mesh.set_actor_scale3d(unreal.Vector(22.0, 4.0, 3.0))

    # Only spawn PointLights if we are NOT using the Unlit 360° projection material
    if not has_proj:
        led_xs_cm = [250, 750, 1250, 1750, 2100, 2600, 3100, 3450]
        for i, x_cm in enumerate(led_xs_cm):
            pt = actor_sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x_cm, 0, 255))
            pt.set_actor_label(f"Corridor_LEDLight_{i+1}")
            lc = pt.light_component
            lc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            lc.set_editor_property("intensity_units", unreal.LightUnits.UNITLESS)
            lc.set_editor_property("use_inverse_squared_falloff", False)
            lc.set_editor_property("light_falloff_exponent", 2.0)
            lc.set_editor_property("intensity", 5.5)
            lc.set_editor_property("attenuation_radius", 650.0)
            lc.set_editor_property("cast_shadows", False)
            lc.set_editor_property("light_color", unreal.Color(255, 250, 242, 255))

    level_sub.save_current_level()
    unreal.log(f"[CorridorImport] Updated and saved {MAP_PATH}! Press Play to walk the corridor.")


def main():
    unreal.log("=== IgnitiusKebab 5.8: Importing Corridor B2 (Option A-Hybrid) ===")
    _ensure_extra_materials()
    mesh = import_corridor_fbx()
    if mesh:
        populate_corridor_map(mesh)
    unreal.log("=== Corridor Import DONE! ===")


if __name__ == "__main__":
    main()
