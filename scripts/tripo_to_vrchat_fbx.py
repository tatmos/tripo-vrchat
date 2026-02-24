# SPDX-License-Identifier: MIT
"""
Tripo rig to VRChat FBX - Blender script.
Renames armature bones to Unity Humanoid names and exports FBX with VRChat-recommended settings.
Run from Blender Scripting workspace or register as addon and use Search (F3) / menu.
"""

import bpy
import math
import json
import os


# --- Unity Humanoid bone names (target) ---
# Mapping: source name (lowercase for match) -> Unity Humanoid name (PascalCase)
# Add Tripo/Mixamo/other variants as keys; values must be Unity standard names.
DEFAULT_BONE_MAPPING = {
    # Body / Spine
    "hips": "Hips",
    "pelvis": "Hips",
    "hip": "Hips",
    "spine": "Spine",
    "spine1": "Spine",
    "spine_1": "Spine",
    "spine 1": "Spine",
    "chest": "Chest",
    "spine2": "Chest",
    "spine_2": "Chest",
    "spine 2": "Chest",
    "spine3": "Chest",
    "upperchest": "UpperChest",
    "upper chest": "UpperChest",
    "neck": "Neck",
    "head": "Head",
    # Left arm
    "leftshoulder": "LeftShoulder",
    "left shoulder": "LeftShoulder",
    "shoulder_l": "LeftShoulder",
    "leftupperarm": "LeftUpperArm",
    "left upper arm": "LeftUpperArm",
    "upper arm l": "LeftUpperArm",
    "leftarm": "LeftUpperArm",
    "leftlowerarm": "LeftLowerArm",
    "left lower arm": "LeftLowerArm",
    "lower arm l": "LeftLowerArm",
    "leftforearm": "LeftLowerArm",
    "leftarmroll": "LeftLowerArm",
    "lefthand": "LeftHand",
    "left hand": "LeftHand",
    "hand_l": "LeftHand",
    "leftwrist": "LeftHand",
    # Right arm
    "rightshoulder": "RightShoulder",
    "right shoulder": "RightShoulder",
    "shoulder_r": "RightShoulder",
    "rightupperarm": "RightUpperArm",
    "right upper arm": "RightUpperArm",
    "upper arm r": "RightUpperArm",
    "rightarm": "RightUpperArm",
    "rightlowerarm": "RightLowerArm",
    "right lower arm": "RightLowerArm",
    "lower arm r": "RightLowerArm",
    "rightforearm": "RightLowerArm",
    "rightarmroll": "RightLowerArm",
    "righthand": "RightHand",
    "right hand": "RightHand",
    "hand_r": "RightHand",
    "rightwrist": "RightHand",
    # Left leg
    "leftupperleg": "LeftUpperLeg",
    "left upper leg": "LeftUpperLeg",
    "upper leg l": "LeftUpperLeg",
    "leftthigh": "LeftUpperLeg",
    "leftleg": "LeftUpperLeg",
    "leftlowerleg": "LeftLowerLeg",
    "left lower leg": "LeftLowerLeg",
    "lower leg l": "LeftLowerLeg",
    "leftshin": "LeftLowerLeg",
    "leftfoot": "LeftFoot",
    "left foot": "LeftFoot",
    "foot_l": "LeftFoot",
    "leftankle": "LeftFoot",
    "lefttoes": "LeftToes",
    "left toes": "LeftToes",
    "toes_l": "LeftToes",
    # Right leg
    "rightupperleg": "RightUpperLeg",
    "right upper leg": "RightUpperLeg",
    "upper leg r": "RightUpperLeg",
    "rightthigh": "RightUpperLeg",
    "rightleg": "RightUpperLeg",
    "rightlowerleg": "RightLowerLeg",
    "right lower leg": "RightLowerLeg",
    "lower leg r": "RightLowerLeg",
    "rightshin": "RightLowerLeg",
    "rightfoot": "RightFoot",
    "right foot": "RightFoot",
    "foot_r": "RightFoot",
    "rightankle": "RightFoot",
    "righttoes": "RightToes",
    "right toes": "RightToes",
    "toes_r": "RightToes",
    # Fingers (common for Full-Body IK)
    "leftthumbproximal": "LeftThumbProximal",
    "leftthumbintermediate": "LeftThumbIntermediate",
    "leftthumbdistal": "LeftThumbDistal",
    "leftindexproximal": "LeftIndexProximal",
    "leftindexintermediate": "LeftIndexIntermediate",
    "leftindexdistal": "LeftIndexDistal",
    "leftmiddleproximal": "LeftMiddleProximal",
    "leftmiddleintermediate": "LeftMiddleIntermediate",
    "leftmiddledistal": "LeftMiddleDistal",
    "leftringproximal": "LeftRingProximal",
    "leftringintermediate": "LeftRingIntermediate",
    "leftringdistal": "LeftRingDistal",
    "leftlittleproximal": "LeftLittleProximal",
    "leftlittleintermediate": "LeftLittleIntermediate",
    "leftlittledistal": "LeftLittleDistal",
    "rightthumbproximal": "RightThumbProximal",
    "rightthumbintermediate": "RightThumbIntermediate",
    "rightthumbdistal": "RightThumbDistal",
    "rightindexproximal": "RightIndexProximal",
    "rightindexintermediate": "RightIndexIntermediate",
    "rightindexdistal": "RightIndexDistal",
    "rightmiddleproximal": "RightMiddleProximal",
    "rightmiddleintermediate": "RightMiddleIntermediate",
    "rightmiddledistal": "RightMiddleDistal",
    "rightringproximal": "RightRingProximal",
    "rightringintermediate": "RightRingIntermediate",
    "rightringdistal": "RightRingDistal",
    "rightlittleproximal": "RightLittleProximal",
    "rightlittleintermediate": "RightLittleIntermediate",
    "rightlittledistal": "RightLittleDistal",
}


def get_armature_from_context(context):
    """Get selected or active armature. Returns (armature_obj, None) or (None, error_message)."""
    ob = context.active_object
    if ob and ob.type == "ARMATURE":
        return ob, None
    for ob in context.selected_objects:
        if ob.type == "ARMATURE":
            return ob, None
    return None, "Select an Armature object (or make it active)."


def get_meshes_for_armature(armature_obj):
    """Return list of mesh objects that are deformed by this armature (parent or modifier)."""
    meshes = []
    arm = armature_obj.data
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if ob.parent == armature_obj:
            meshes.append(ob)
            continue
        for mod in ob.modifiers:
            if getattr(mod, "type", None) == "ARMATURE" and mod.object == armature_obj:
                meshes.append(ob)
                break
    return meshes


def load_mapping_from_json(filepath):
    """Load bone name mapping from JSON. Expected format: {"source_bone_name": "UnityBoneName", ...}. Keys are matched case-insensitive. Returns (dict, None) on success, (None, error_msg) on failure."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        out = {str(k).lower().strip(): str(v).strip() for k, v in data.items() if k and v}
        return out, None
    except Exception as e:
        return None, str(e)


# Bone names treated as "root" to remove (case-insensitive). Hips will become the new root.
ROOT_BONE_NAMES_TO_REMOVE = ("root", "bip001", "armature", "rig")

def apply_bone_mapping(armature_data, mapping):
    """Rename bones in armature according to mapping (source name lower -> Unity name). Returns count of renamed bones."""
    renamed = 0
    for bone in armature_data.bones:
        key = bone.name.lower().strip()
        if key not in mapping:
            continue
        target = mapping[key]
        if bone.name == target:
            continue
        bone.name = target
        renamed += 1
    return renamed


def remove_root_bone_make_hips_root(context, armature_obj):
    """
    Remove a top-level 'Root' (or similar) bone and make Hips the root of the armature.
    Root's children are reparented: Hips becomes root, any other children become children of Hips.
    Expects bone names already applied (Hips exists). Returns True if a root bone was removed.
    """
    arm = armature_obj.data
    root_names_lower = {n.strip().lower() for n in ROOT_BONE_NAMES_TO_REMOVE}
    root_bone_name = None
    for bone in arm.bones:
        if bone.parent is not None:
            continue
        if bone.name.lower().strip() in root_names_lower:
            root_bone_name = bone.name
            break
    if not root_bone_name:
        return False
    root_bone = arm.bones[root_bone_name]
    if not root_bone.children:
        return False
    # New root: prefer child named Hips, else first child
    hips_child_name = None
    for child in root_bone.children:
        if child.name == "Hips":
            hips_child_name = child.name
            break
    if not hips_child_name:
        hips_child_name = root_bone.children[0].name
    prev_mode = armature_obj.mode
    try:
        bpy.ops.object.mode_set(mode="EDIT")
        edit_bones = arm.edit_bones
        root_eb = edit_bones.get(root_bone_name)
        hips_eb = edit_bones.get(hips_child_name)
        if not root_eb or not hips_eb:
            return False
        # Reparent Root's other children under Hips so nothing is orphaned
        for child in list(root_eb.children):
            if child.name != hips_child_name:
                child.parent = hips_eb
        hips_eb.parent = None
        edit_bones.remove(root_eb)
        return True
    finally:
        bpy.ops.object.mode_set(mode=prev_mode)


def _get_pivot_world(context, armature_obj):
    """World-space position of armature root bone head (for rotation pivot)."""
    from mathutils import Vector
    arm = armature_obj.data
    prev = context.view_layer.objects.active
    context.view_layer.objects.active = armature_obj
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = arm.edit_bones
    root_eb = None
    for eb in edit_bones:
        if eb.parent is None:
            root_eb = eb
            break
    bpy.ops.object.mode_set(mode="OBJECT")
    context.view_layer.objects.active = prev
    if root_eb is None:
        return armature_obj.matrix_world.translation.copy()
    return armature_obj.matrix_world @ Vector(root_eb.head)


def rotate_armature_rest_pose_for_unity(context, armature_obj, meshes, angle_x_deg=90, angle_y_deg=90):
    """
    Rotate the entire armature rest pose and skinned meshes in Edit mode so the character
    stands upright (Y-up) and faces +Z in Unity. Blender is Z-up so we rotate by 90° around X
    to stand, then 90° around Y to face forward. Pivot at root bone (Hips).
    """
    from mathutils import Vector
    arm = armature_obj.data
    prev_active = context.view_layer.objects.active
    prev_selection = list(context.selected_objects)
    prev_pivot = getattr(context.scene.tool_settings, "transform_pivot_point", "MEDIAN_POINT")
    prev_cursor = context.scene.cursor.location.copy()
    pivot_world = _get_pivot_world(context, armature_obj)
    try:
        context.scene.cursor.location = pivot_world
        context.scene.tool_settings.transform_pivot_point = "CURSOR"
        # Rotate armature bones
        for ob in context.scene.objects:
            ob.select_set(ob == armature_obj)
        context.view_layer.objects.active = armature_obj
        bpy.ops.object.mode_set(mode="EDIT")
        edit_bones = arm.edit_bones
        for eb in edit_bones:
            eb.select = eb.select_head = eb.select_tail = True
        if angle_x_deg != 0:
            bpy.ops.transform.rotate(value=math.radians(angle_x_deg), orient_axis="X", orient_type="GLOBAL")
        if angle_y_deg != 0:
            bpy.ops.transform.rotate(value=math.radians(angle_y_deg), orient_axis="Y", orient_type="GLOBAL")
        bpy.ops.object.mode_set(mode="OBJECT")
        # Rotate skinned mesh geometry by the same angles so it matches the skeleton
        for mesh_ob in meshes:
            if mesh_ob.type != "MESH":
                continue
            for ob in context.scene.objects:
                ob.select_set(ob == mesh_ob)
            context.view_layer.objects.active = mesh_ob
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            if angle_x_deg != 0:
                bpy.ops.transform.rotate(value=math.radians(angle_x_deg), orient_axis="X", orient_type="GLOBAL")
            if angle_y_deg != 0:
                bpy.ops.transform.rotate(value=math.radians(angle_y_deg), orient_axis="Y", orient_type="GLOBAL")
            bpy.ops.object.mode_set(mode="OBJECT")
        return True
    finally:
        context.scene.cursor.location = prev_cursor
        try:
            context.scene.tool_settings.transform_pivot_point = prev_pivot
        except Exception:
            pass
        for ob in context.scene.objects:
            ob.select_set(ob in prev_selection)
        context.view_layer.objects.active = prev_active


def export_fbx(context, filepath, armature_obj, meshes, apply_scale_options="FBX_SCALE_ALL", embed_textures=True):
    """Export armature + meshes to FBX with VRChat-friendly settings."""
    prev_selection = list(context.selected_objects)
    prev_active = context.view_layer.objects.active
    try:
        to_select = [armature_obj] + meshes
        for ob in context.scene.objects:
            ob.select_set(ob in to_select)
        context.view_layer.objects.active = armature_obj
        kwargs = dict(
            filepath=filepath,
            use_selection=True,
            object_types={"ARMATURE", "MESH"},
            axis_forward="-Z",
            axis_up="Y",
            apply_unit_scale=True,
            apply_scale_options=apply_scale_options,
            use_armature_deform_only=True,
            mesh_smooth_type="FACE",
            bake_anim=False,
        )
        if embed_textures:
            kwargs["path_mode"] = "COPY"
            kwargs["embed_textures"] = True
        try:
            bpy.ops.export_scene.fbx(**kwargs)
        except TypeError:
            for key in ("path_mode", "embed_textures"):
                kwargs.pop(key, None)
            bpy.ops.export_scene.fbx(**kwargs)
    finally:
        for ob in context.scene.objects:
            ob.select_set(ob in prev_selection)
        context.view_layer.objects.active = prev_active


def dump_bone_names(armature_data, to_console=True):
    """Print all bone names to console (and return as list). Used to adjust mapping."""
    names = [b.name for b in armature_data.bones]
    if to_console:
        print("[Tripo->VRChat] Armature bone names:")
        for n in names:
            print("  ", n)
    return names


# --- Operators ---


class TRIPO_OT_dump_bone_names(bpy.types.Operator):
    """Dump selected armature bone names to System Console (for mapping adjustment)"""
    bl_idname = "tripo.dump_bone_names"
    bl_label = "Dump Armature Bone Names"
    bl_options = {"REGISTER"}

    def execute(self, context):
        arm, err = get_armature_from_context(context)
        if err:
            self.report({"ERROR"}, err)
            return {"CANCELLED"}
        dump_bone_names(arm.data, to_console=True)
        self.report({"INFO"}, "Bone names printed to System Console (Window > Toggle System Console)")
        return {"FINISHED"}


class TRIPO_OT_to_vrchat_fbx(bpy.types.Operator):
    """Convert Tripo rig to VRChat-ready FBX (rename bones + export)"""
    bl_idname = "tripo.to_vrchat_fbx"
    bl_label = "Tripo to VRChat FBX"
    bl_options = {"REGISTER"}

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    apply_rest_x90: bpy.props.BoolProperty(name="Apply Rest X 90°", default=False, description="Set armature X rotation to 90° (off: .blend を Unity に直接読ませる場合は不要)")
    apply_facing_y90: bpy.props.BoolProperty(name="Face Forward in Unity (Y +90°)", default=False, description="Set armature Y rotation to 90° (off: .blend 直接読込時は不要)")
    embed_textures: bpy.props.BoolProperty(name="Embed Textures", default=True, description="Embed textures in FBX (path_mode=COPY)")
    remove_root_bone: bpy.props.BoolProperty(name="Remove Root Bone (Hips as root)", default=True, description="Remove Root/root/Bip001 bone and make Hips the armature root for VRChat")
    use_custom_mapping: bpy.props.BoolProperty(name="Use Custom Mapping JSON", default=False)
    custom_mapping_path: bpy.props.StringProperty(name="Mapping JSON Path", subtype="FILE_PATH", default="")

    def invoke(self, context, event):
        arm, err = get_armature_from_context(context)
        if err:
            self.report({"ERROR"}, err)
            return {"CANCELLED"}
        if not self.filepath:
            blend_dir = os.path.dirname(bpy.data.filepath or "")
            if blend_dir:
                default_name = arm.name + "_vrchat.fbx"
                self.filepath = os.path.join(blend_dir, default_name)
            else:
                self.filepath = arm.name + "_vrchat.fbx"
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        arm, err = get_armature_from_context(context)
        if err:
            self.report({"ERROR"}, err)
            return {"CANCELLED"}

        mapping = DEFAULT_BONE_MAPPING.copy()
        # Optional: load custom mapping from JSON (explicit path or bone_mapping.json next to this script)
        custom_path = None
        if self.use_custom_mapping and self.custom_mapping_path and os.path.isfile(self.custom_mapping_path):
            custom_path = self.custom_mapping_path
        else:
            try:
                script_dir = os.path.dirname(os.path.realpath(__file__))
            except Exception:
                script_dir = ""
            if script_dir:
                auto_json = os.path.join(script_dir, "bone_mapping.json")
                if os.path.isfile(auto_json):
                    custom_path = auto_json
        if custom_path:
            custom, err = load_mapping_from_json(custom_path)
            if err:
                self.report({"ERROR"}, "Custom mapping load failed: " + err)
                return {"CANCELLED"}
            mapping.update(custom)

        renamed = apply_bone_mapping(arm.data, mapping)
        root_removed = False
        if self.remove_root_bone:
            root_removed = remove_root_bone_make_hips_root(context, arm)
        meshes = get_meshes_for_armature(arm)
        # Rotate entire armature rest pose and meshes in Edit mode so character stands (Y-up) and faces +Z in Unity
        if self.apply_rest_x90 or self.apply_facing_y90:
            rotate_armature_rest_pose_for_unity(
                context, arm, meshes,
                angle_x_deg=90 if self.apply_rest_x90 else 0,
                angle_y_deg=90 if self.apply_facing_y90 else 0,
            )
        export_fbx(context, self.filepath, arm, meshes, embed_textures=self.embed_textures)

        msg = "Exported %s (renamed %d bones)" % (self.filepath, renamed)
        if root_removed:
            msg += ", Root bone removed (Hips as root)"
        self.report({"INFO"}, msg)
        return {"FINISHED"}


def menu_export(self, context):
    self.layout.operator(TRIPO_OT_to_vrchat_fbx.bl_idname, text="Tripo to VRChat FBX")
    self.layout.operator(TRIPO_OT_dump_bone_names.bl_idname, text="Dump Armature Bone Names")


def register():
    bpy.utils.register_class(TRIPO_OT_dump_bone_names)
    bpy.utils.register_class(TRIPO_OT_to_vrchat_fbx)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.utils.unregister_class(TRIPO_OT_to_vrchat_fbx)
    bpy.utils.unregister_class(TRIPO_OT_dump_bone_names)


if __name__ == "__main__":
    register()
    arm, err = get_armature_from_context(bpy.context)
    if err:
        print("[Tripo->VRChat]", err)
        print("  -> Select an Armature in the 3D View, then run this script again, or use F3 and search 'Tripo to VRChat FBX'.")
    else:
        bpy.ops.tripo.to_vrchat_fbx("INVOKE_DEFAULT")
