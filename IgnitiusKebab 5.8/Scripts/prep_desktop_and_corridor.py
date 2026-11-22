"""
Prep script for IgnitiusKebab 5.8 (Option A-Hybrid + Desktop Non-VR Fallback).

How to run inside Unreal Editor 5.8:
  Narzędzia -> Wykonaj skrypt Pythona...  (Tools -> Execute Python Script...)
  and pick: IgnitiusKebab 5.8/Scripts/prep_desktop_and_corridor.py

What this script does (safe to re-run, idempotent):
  1. Adds keyboard fallback mappings (WASD + Arrows + Q/E) to
     /Game/VRTemplate/Input/IMC_Default alongside existing Oculus Touch bindings.
  2. Creates folder structure under /Game/Corridor/ for Option A-Hybrid assets.
  3. Generates starter PBR materials matched to the 6 corridor 360 photos.
  4. Creates a starter /Game/Corridor/Maps/CorridorMap level with PlayerStart,
     NavMeshBoundsVolume, lighting, and a temporary floor.
"""

import unreal


def _make_key(key_name: str) -> unreal.Key:
    try:
        return unreal.Key(key_name)
    except Exception:
        k = unreal.Key()
        k.set_editor_property("key_name", key_name)
        return k


def _get_key_name(key_obj) -> str:
    try:
        return str(key_obj.get_editor_property("key_name"))
    except Exception:
        return str(key_obj)


def setup_desktop_input_fallback():
    """Add WASD / Arrow / Q-E desktop bindings to IMC_Default without removing VR bindings."""
    imc_path = "/Game/VRTemplate/Input/IMC_Default"
    imc = unreal.EditorAssetLibrary.load_asset(imc_path)
    if not imc:
        unreal.log_error(f"[Prep] Could not load {imc_path}")
        return

    action_move_x = unreal.EditorAssetLibrary.load_asset("/Game/VRTemplate/Input/Actions/MoveX")
    action_move_y = unreal.EditorAssetLibrary.load_asset("/Game/VRTemplate/Input/Actions/MoveY")
    action_turn = unreal.EditorAssetLibrary.load_asset("/Game/VRTemplate/Input/Actions/Turn")
    action_ia_turn = unreal.EditorAssetLibrary.load_asset("/Game/VRTemplate/Input/Actions/IA_Turn")

    # (InputAction, KeyName, negate)
    # OculusTouch_Left_Thumbstick_Y -> MoveY (Forward/Back)
    # OculusTouch_Left_Thumbstick_X -> MoveX (Right/Left)
    # OculusTouch_Right_Thumbstick_X -> Turn / IA_Turn (Turn Right/Left)
    desired = [
        (action_move_y, "W", False),
        (action_move_y, "S", True),
        (action_move_y, "Up", False),
        (action_move_y, "Down", True),
        (action_move_x, "D", False),
        (action_move_x, "A", True),
        (action_move_x, "Right", False),
        (action_move_x, "Left", True),
    ]
    if action_turn:
        desired.extend([
            (action_turn, "E", False),
            (action_turn, "Q", True),
        ])
    if action_ia_turn:
        desired.extend([
            (action_ia_turn, "E", False),
            (action_ia_turn, "Q", True),
        ])

    existing_mappings = list(imc.get_editor_property("mappings"))
    existing_pairs = set()
    for m in existing_mappings:
        act = m.get_editor_property("action")
        key = _get_key_name(m.get_editor_property("key"))
        if act:
            existing_pairs.add((act.get_path_name(), key))

    added = 0
    for action, key_name, negate in desired:
        if not action:
            continue
        pair = (action.get_path_name(), key_name)
        if pair in existing_pairs:
            continue

        mapping = unreal.EnhancedActionKeyMapping()
        mapping.set_editor_property("action", action)
        mapping.set_editor_property("key", _make_key(key_name))
        if negate:
            neg_mod = unreal.InputModifierNegate(imc)
            mapping.set_editor_property("modifiers", [neg_mod])

        existing_mappings.append(mapping)
        existing_pairs.add(pair)
        added += 1

    if added > 0:
        imc.set_editor_property("mappings", existing_mappings)
        unreal.EditorAssetLibrary.save_loaded_asset(imc)
        unreal.log(f"[Prep] Added {added} desktop keyboard mappings to {imc_path}.")
    else:
        unreal.log(f"[Prep] Desktop keyboard mappings already present in {imc_path}.")


def setup_corridor_folders():
    folders = [
        "/Game/Corridor",
        "/Game/Corridor/Maps",
        "/Game/Corridor/Meshes",
        "/Game/Corridor/Materials",
        "/Game/Corridor/Textures",
        "/Game/Corridor/Decals",
    ]
    for folder in folders:
        if not unreal.EditorAssetLibrary.does_directory_exist(folder):
            unreal.EditorAssetLibrary.make_directory(folder)
    unreal.log("[Prep] Verified /Game/Corridor/ folder structure.")


def _create_pbr_material(name: str, rgba, roughness: float, metallic: float = 0.0, emissive=None):
    pkg_path = "/Game/Corridor/Materials"
    asset_path = f"{pkg_path}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return unreal.EditorAssetLibrary.load_asset(asset_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = asset_tools.create_asset(name, pkg_path, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        unreal.log_warning(f"[Prep] Failed to create material {name}")
        return None

    mel = unreal.MaterialEditingLibrary

    # Base Color
    c_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -350, -100)
    c_node.set_editor_property("constant", unreal.LinearColor(rgba[0], rgba[1], rgba[2], 1.0))
    mel.connect_material_property(c_node, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Roughness
    r_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -350, 100)
    r_node.set_editor_property("r", float(roughness))
    mel.connect_material_property(r_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Metallic
    if metallic > 0.0:
        m_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant, -350, 220)
        m_node.set_editor_property("r", float(metallic))
        mel.connect_material_property(m_node, "", unreal.MaterialProperty.MP_METALLIC)

    # Optional Emissive (for ceiling LEDs)
    if emissive is not None:
        e_node = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -350, 340)
        e_node.set_editor_property("constant", unreal.LinearColor(emissive[0], emissive[1], emissive[2], 1.0))
        mel.connect_material_property(e_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def setup_corridor_materials():
    """Create base PBR materials matched to the 6 university corridor photos."""
    palette = [
        # (Name, linear RGB, roughness, metallic, emissive)
        ("M_Corridor_WallWhite",      (0.76, 0.74, 0.69), 0.78, 0.0,  None),
        ("M_Corridor_WallBlack",      (0.03, 0.03, 0.035), 0.55, 0.0, None),
        ("M_Corridor_Ceiling",        (0.88, 0.88, 0.86), 0.85, 0.0,  None),
        ("M_Corridor_FloorLightTile", (0.42, 0.41, 0.39), 0.35, 0.0,  None),
        ("M_Corridor_FloorDarkTile",  (0.06, 0.06, 0.065), 0.32, 0.0, None),
        ("M_Corridor_WoodDoor",       (0.18, 0.12, 0.08), 0.55, 0.0,  None),
        ("M_Corridor_BlueSofa",       (0.01, 0.32, 0.68), 0.85, 0.0,  None),
        ("M_Corridor_MetalGray",      (0.45, 0.46, 0.48), 0.35, 0.75, None),
        ("M_Corridor_RedExtinguisher",(0.55, 0.03, 0.03), 0.30, 0.20, None),
        ("M_Corridor_LEDStrip",       (1.00, 0.99, 0.96), 0.20, 0.0,  (2.8, 2.8, 2.7)),
    ]
    for name, rgb, rough, metal, emis in palette:
        _create_pbr_material(name, rgb, rough, metal, emis)
    unreal.log(f"[Prep] Verified {len(palette)} starter PBR materials in /Game/Corridor/Materials/.")


def setup_corridor_map():
    """Create starter /Game/Corridor/Maps/CorridorMap ready for Blender FBX/GLB import."""
    map_path = "/Game/Corridor/Maps/CorridorMap"
    if unreal.EditorAssetLibrary.does_asset_exist(map_path):
        unreal.log(f"[Prep] Map already exists: {map_path} (skipping creation).")
        return

    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    created = level_sub.new_level(map_path)
    if not created:
        unreal.log_error(f"[Prep] Could not create {map_path}")
        return

    # Temporary placeholder floor (will be replaced/aligned with Blender corridor mesh)
    plane_mesh = unreal.EditorAssetLibrary.load_asset("/Engine/BasicShapes/Plane")
    floor_mat = unreal.EditorAssetLibrary.load_asset("/Game/Corridor/Materials/M_Corridor_FloorLightTile")
    if plane_mesh:
        floor_actor = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0))
        floor_actor.set_actor_label("Temp_PlaceholderFloor")
        smc = floor_actor.static_mesh_component
        smc.set_static_mesh(plane_mesh)
        if floor_mat:
            smc.set_material(0, floor_mat)
        floor_actor.set_actor_scale3d(unreal.Vector(40.0, 10.0, 1.0))

    # PlayerStart at standard Character capsule height
    ps = actor_sub.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, 0, 95))
    ps.set_actor_label("Corridor_PlayerStart")

    # Soft indoor ambient lighting (Quest-friendly)
    sky = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 300))
    sky.set_actor_label("Indoor_SkyLight")
    sky.light_component.set_editor_property("intensity", 1.4)

    sun = actor_sub.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 400), unreal.Rotator(-65, -30, 0)
    )
    sun.set_actor_label("Indoor_FillDirectionalLight")
    sun.light_component.set_editor_property("intensity", 2.0)

    # NavMeshBoundsVolume for VR teleport
    nav = actor_sub.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(0, 0, 150))
    nav.set_actor_label("Corridor_NavMesh")
    nav.set_actor_scale3d(unreal.Vector(30.0, 10.0, 3.0))

    level_sub.save_current_level()
    unreal.log(f"[Prep] Created and saved starter level {map_path}.")


def main():
    unreal.log("=== IgnitiusKebab 5.8: Starting Option A-Hybrid + Desktop Fallback Prep ===")
    setup_desktop_input_fallback()
    setup_corridor_folders()
    setup_corridor_materials()
    setup_corridor_map()
    unreal.log("=== Prep DONE! Remember to add the 3-node HMD camera height check in VRPawn BeginPlay. ===")


if __name__ == "__main__":
    main()
