"""
Unreal Engine 5.8 Editor Python script — Option 1: Multi-Panorama 360° Projection Shader
Imports the 6 equirectangular 360° photos from `temp/`, builds an Unlit UE5 shader
(`M_Corridor_360Projection`) + live-tweakable Material Instance (`MI_Corridor_360Projection`)
that projects all 6 real 360° photos onto `SM_Corridor_B2` (keeping all hitboxes intact!)
with smooth distance-based overlap blending, and applies it to `CorridorMap`.

How to run inside Unreal Editor 5.8:
  Narzędzia -> Wykonaj skrypt Pythona...
  select: IgnitiusKebab 5.8/Scripts/setup_360_projection.py
"""

import os
import json
import unreal

PROJECT_DIR = unreal.Paths.project_dir()
TEMP_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "temp"))
CALIB_JSON = os.path.join(TEMP_DIR, "cameras_calibrated.json")
DEST_TEX_DIR = "/Game/Corridor/Textures"
DEST_MAT_DIR = "/Game/Corridor/Materials"
MAP_PATH = "/Game/Corridor/Maps/CorridorMap"

DEFAULT_BLEND_RADIUS = 285.0
DEFAULT_BLEND_SHARPNESS = 4.0

PANOS = [
    # Fallback defaults if temp/cameras_calibrated.json is missing
    ("T_Pano_01_002", "Flow_IMG_20251023_133518_10_002.jpg", (240.0,  0.0, 155.0), -180.0, 0.90),
    ("T_Pano_02_003", "Flow_IMG_20251023_133906_10_003.jpg", (900.0,  0.0, 155.0),    0.0, 1.55),
    ("T_Pano_03_004", "Flow_IMG_20251023_134228_10_004.jpg", (1500.0, 0.0, 155.0),    0.0, 1.15),
    ("T_Pano_04_005", "Flow_IMG_20251023_134722_10_005.jpg", (2100.0, 0.0, 155.0),    0.0, 1.15),
    ("T_Pano_05_007", "Flow_IMG_20251023_135321_10_007.jpg", (2700.0, 0.0, 155.0),  -32.0, 0.95),
    ("T_Pano_06_008", "Flow_IMG_20251023_135544_10_008.jpg", (3340.0, 0.0, 155.0),    0.0, 0.90),
]


def load_calibration():
    """Load exact Blender-calibrated camera positions, yaw angles, and blend settings."""
    global PANOS, DEFAULT_BLEND_RADIUS, DEFAULT_BLEND_SHARPNESS
    if not os.path.exists(CALIB_JSON):
        unreal.log_warning(f"[360Proj] No calibration JSON found at {CALIB_JSON}; using built-in defaults.")
        return
    with open(CALIB_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    DEFAULT_BLEND_RADIUS = float(data.get("blend_radius_cm", DEFAULT_BLEND_RADIUS))
    DEFAULT_BLEND_SHARPNESS = float(data.get("blend_sharpness", DEFAULT_BLEND_SHARPNESS))
    cams = data.get("cameras", [])
    if len(cams) == 6:
        PANOS = [
            (
                c["asset_name"],
                c["filename"],
                tuple(c["pos_cm"]),
                float(c["yaw_deg"]),
                float(c["exposure"]),
            )
            for c in cams
        ]
        unreal.log(f"[360Proj] Loaded 6 calibrated cameras from {CALIB_JSON} (BlendRadius={DEFAULT_BLEND_RADIUS}, Sharpness={DEFAULT_BLEND_SHARPNESS}).")

HLSL_PROJECTION_CODE = r"""
const float PI = 3.14159265;
const float TWO_PI = 6.28318530;
float rad = max(BlendRadius, 50.0);
float sharp = clamp(BlendSharpness, 1.0, 16.0);
float3 N = normalize(WorldNormal);

float3 accColor = float3(0.0, 0.0, 0.0);
float accWeight = 0.0;

{
    float3 d = WorldPos - C1;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y1)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C1.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T1, T1Sampler, uv).rgb * E1 * w;
    accWeight += w;
}
{
    float3 d = WorldPos - C2;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y2)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C2.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T2, T2Sampler, uv).rgb * E2 * w;
    accWeight += w;
}
{
    float3 d = WorldPos - C3;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y3)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C3.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T3, T3Sampler, uv).rgb * E3 * w;
    accWeight += w;
}
{
    float3 d = WorldPos - C4;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y4)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C4.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T4, T4Sampler, uv).rgb * E4 * w;
    accWeight += w;
}
{
    float3 d = WorldPos - C5;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y5)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C5.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T5, T5Sampler, uv).rgb * E5 * w;
    accWeight += w;
}
{
    float3 d = WorldPos - C6;
    float3 dir = normalize(d);
    float3 dp = normalize(d + float3(smoothstep(-0.935, -0.985, dir.z) * 45.0, 0.0, 0.0));
    float2 uv = float2(frac((atan2(dp.y, dp.x) + radians(Y6)) / TWO_PI + 0.5), clamp(0.5 - asin(clamp(dp.z, -1.0, 1.0)) / PI, 0.001, 0.999));
    float dx = abs(WorldPos.x - C6.x);
    float facing = pow(max(dot(N, -dir), 0.05), 1.5);
    float w = (exp(-min(pow(dx / rad, sharp), 40.0)) + 0.00005 / (1.0 + dx * 0.01)) * facing;
    accColor += Texture2DSample(T6, T6Sampler, uv).rgb * E6 * w;
    accWeight += w;
}

return accColor / max(accWeight, 0.0000001);
"""


def import_panoramas():
    """Import all 6 360° JPGs from temp/ with NoMipmaps to avoid UV wrap seams."""
    if not unreal.EditorAssetLibrary.does_directory_exist(DEST_TEX_DIR):
        unreal.EditorAssetLibrary.make_directory(DEST_TEX_DIR)

    tasks = []
    for asset_name, filename, _, _, _ in PANOS:
        full_path = os.path.join(TEMP_DIR, filename)
        if not os.path.exists(full_path):
            unreal.log_error(f"[360Proj] Missing photo: {full_path}")
            return None
        task = unreal.AssetImportTask()
        task.filename = full_path
        task.destination_path = DEST_TEX_DIR
        task.destination_name = asset_name
        task.replace_existing = True
        task.automated = True
        task.save = True
        tasks.append(task)

    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)

    textures = []
    for asset_name, _, _, _, _ in PANOS:
        tex_path = f"{DEST_TEX_DIR}/{asset_name}"
        tex = unreal.EditorAssetLibrary.load_asset(tex_path)
        if not tex:
            unreal.log_error(f"[360Proj] Could not load imported texture: {tex_path}")
            return None
        # Disable mipmaps & clamp V to eliminate any 1px equirectangular seam
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
        tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        tex.set_editor_property("srgb", True)
        unreal.EditorAssetLibrary.save_loaded_asset(tex)
        textures.append(tex)

    unreal.log(f"[360Proj] Imported and configured {len(textures)} 360° panorama textures.")
    return textures


def build_projection_material(textures):
    """Build Unlit master material M_Corridor_360Projection + live Material Instance."""
    mat_name = "M_Corridor_360Projection"
    mat_path = f"{DEST_MAT_DIR}/{mat_name}"

    if unreal.EditorAssetLibrary.does_asset_exist(mat_path):
        unreal.EditorAssetLibrary.delete_asset(mat_path)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary

    mat = asset_tools.create_asset(mat_name, DEST_MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)

    # Custom HLSL node
    custom = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, 200, 0)
    custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom.set_editor_property("description", "Project6Panoramas360")

    input_names = ["WorldPos", "WorldNormal", "BlendRadius", "BlendSharpness"]
    for i in range(1, 7):
        input_names.extend([f"T{i}", f"C{i}", f"Y{i}", f"E{i}"])

    custom_inputs = []
    for name in input_names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", name)
        custom_inputs.append(ci)
    custom.set_editor_property("inputs", custom_inputs)
    custom.set_editor_property("code", HLSL_PROJECTION_CODE)

    # WorldPosition & PixelNormalWS inputs
    wp_node = mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -350, -420)
    mel.connect_material_expressions(wp_node, "", custom, "WorldPos")

    wn_node = mel.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, -350, -330)
    mel.connect_material_expressions(wn_node, "", custom, "WorldNormal")

    # BlendRadius & BlendSharpness parameters (Super-Gaussian X-axis zone blending)
    rad_node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -350, -240)
    rad_node.set_editor_property("parameter_name", "BlendRadius")
    rad_node.set_editor_property("default_value", float(DEFAULT_BLEND_RADIUS))
    rad_node.set_editor_property("group", "00_Global")
    mel.connect_material_expressions(rad_node, "", custom, "BlendRadius")

    sharp_node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -350, -140)
    sharp_node.set_editor_property("parameter_name", "BlendSharpness")
    sharp_node.set_editor_property("default_value", float(DEFAULT_BLEND_SHARPNESS))
    sharp_node.set_editor_property("group", "00_Global")
    mel.connect_material_expressions(sharp_node, "", custom, "BlendSharpness")

    # Per-camera parameters (T1..6, CamPos_1..6, CamYaw_1..6, Exposure_1..6)
    for idx, (_, _, pos_cm, yaw_deg, exp_val) in enumerate(PANOS):
        i = idx + 1
        y_off = idx * 240
        grp = f"0{i}_Camera_{i}"

        t_node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureObjectParameter, -650, y_off)
        t_node.set_editor_property("parameter_name", f"Tex_Pano_{i}")
        t_node.set_editor_property("texture", textures[idx])
        t_node.set_editor_property("group", grp)
        mel.connect_material_expressions(t_node, "", custom, f"T{i}")

        c_node = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -450, y_off)
        c_node.set_editor_property("parameter_name", f"CamPos_{i}")
        c_node.set_editor_property("default_value", unreal.LinearColor(pos_cm[0], pos_cm[1], pos_cm[2], 1.0))
        c_node.set_editor_property("group", grp)
        mel.connect_material_expressions(c_node, "", custom, f"C{i}")

        yaw_node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -250, y_off)
        yaw_node.set_editor_property("parameter_name", f"CamYaw_{i}")
        yaw_node.set_editor_property("default_value", float(yaw_deg))
        yaw_node.set_editor_property("group", grp)
        mel.connect_material_expressions(yaw_node, "", custom, f"Y{i}")

        exp_node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -100, y_off)
        exp_node.set_editor_property("parameter_name", f"Exposure_{i}")
        exp_node.set_editor_property("default_value", float(exp_val))
        exp_node.set_editor_property("group", grp)
        mel.connect_material_expressions(exp_node, "", custom, f"E{i}")

    # Connect to Emissive Color (Unlit)
    mel.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    unreal.log(f"[360Proj] Built and compiled {mat_path}.")

    # Create / refresh MaterialInstanceConstant for easy live tweaking in UE Editor
    mi_name = "MI_Corridor_360Projection"
    mi_path = f"{DEST_MAT_DIR}/{mi_name}"
    if not unreal.EditorAssetLibrary.does_asset_exist(mi_path):
        mi = asset_tools.create_asset(
            mi_name,
            DEST_MAT_DIR,
            unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew(),
        )
    else:
        mi = unreal.EditorAssetLibrary.load_asset(mi_path)

    mi.set_editor_property("parent", mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    unreal.log(f"[360Proj] Ready Material Instance: {mi_path}.")
    return mi


def apply_projection_to_corridor_map(mi_asset):
    """Override materials on Corridor_B2_Mesh actor in CorridorMap (keeps PBR slots on mesh asset intact)."""
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    if unreal.EditorAssetLibrary.does_asset_exist(MAP_PATH):
        level_sub.load_level(MAP_PATH)

    applied = False
    for act in actor_sub.get_all_level_actors():
        if act.get_actor_label() == "Corridor_B2_Mesh":
            smc = act.static_mesh_component
            num_mats = smc.get_num_materials()
            for slot_idx in range(num_mats):
                smc.set_material(slot_idx, mi_asset)
            applied = True
            unreal.log(f"[360Proj] Applied {mi_asset.get_name()} to {num_mats} slots on Corridor_B2_Mesh.")

    if not applied:
        unreal.log_warning("[360Proj] Could not find actor 'Corridor_B2_Mesh' in CorridorMap! Run import_corridor_to_ue.py first.")
    else:
        level_sub.save_current_level()
        unreal.log(f"[360Proj] Saved {MAP_PATH}.")


def main():
    unreal.log("=== IgnitiusKebab 5.8: Setting up Calibrated 6x360° Multi-Panorama Projection ===")
    load_calibration()
    textures = import_panoramas()
    if not textures:
        return
    mi = build_projection_material(textures)
    if mi:
        apply_projection_to_corridor_map(mi)
    unreal.log("=== 360° Projection DONE! Open MI_Corridor_360Projection to fine-tune if needed. ===")


if __name__ == "__main__":
    main()
