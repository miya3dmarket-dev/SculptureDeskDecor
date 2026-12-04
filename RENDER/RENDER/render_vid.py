
import bpy
import os
import sys
import traceback

# ------------------------------------------------------------
# SETTINGS
# ------------------------------------------------------------

FPS = 60
DURATION_SECONDS = 12

RESOLUTION_X = 1080
RESOLUTION_Y = 1350
RESOLUTION_PERCENT = 100

RENDER_ENGINE = "BLENDER_EEVEE"
#RENDER_ENGINE = "CYCLES"

MODEL_LOCATION = (0, 0, 0.35)
SCALE_MULTIPLIER = 10.0

# ------------------------------------------------------------

def get_fbx_files():

    if "--" not in sys.argv:
        raise RuntimeError("FBX selection file argument missing.")

    selection_file = sys.argv[sys.argv.index("--") + 1]

    with open(selection_file, "r", encoding="utf-8-sig") as f:
        files = [line.strip() for line in f if line.strip()]

    if not files:
        raise RuntimeError("No FBX files selected.")

    for path in files:
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    return files


def import_fbx(fbx_path):

    objects_before = set(bpy.data.objects)

    bpy.ops.import_scene.fbx(filepath=fbx_path)

    imported_objects = [
        obj for obj in bpy.data.objects
        if obj not in objects_before
    ]

    mesh_objects = [
        obj for obj in imported_objects
        if obj.type == 'MESH'
    ]

    if len(mesh_objects) != 1:
        raise RuntimeError(
            f"{os.path.basename(fbx_path)}: "
            f"Expected 1 mesh, found {len(mesh_objects)}"
        )

    obj = mesh_objects[0]

    # Position
    obj.location = MODEL_LOCATION

    # Existing scale x 10
    obj.scale.x *= SCALE_MULTIPLIER
    obj.scale.y *= SCALE_MULTIPLIER
    obj.scale.z *= SCALE_MULTIPLIER

    bpy.context.view_layer.update()

    print(f"Imported: {obj.name}")
    print(f"Location: {tuple(obj.location)}")
    print(f"Scale: {tuple(obj.scale)}")

    return obj, imported_objects


def remove_imported_objects(imported_objects):

    for obj in imported_objects:
        if obj.name in bpy.data.objects:
            bpy.data.objects.remove(obj, do_unlink=True)

def setup_photo_render(scene, output_file):

    scene.render.engine = RENDER_ENGINE

    scene.render.resolution_x = 2160
    scene.render.resolution_y = 2160
    scene.render.resolution_percentage = 100

    # 4K samples
    scene.eevee.taa_render_samples = 512

    # JPEG settings
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 90

    scene.render.filepath = os.path.splitext(output_file)[0]
    scene.render.use_file_extension = True


def setup_render(scene, output_file):

    scene.render.engine = RENDER_ENGINE

    scene.render.resolution_x = RESOLUTION_X
    scene.render.resolution_y = RESOLUTION_Y
    scene.render.resolution_percentage = RESOLUTION_PERCENT

    scene.eevee.taa_render_samples = 64
    scene.eevee.taa_samples = 32

    scene.render.fps = FPS
    scene.render.fps_base = 1.0

    scene.frame_start = 1
    scene.frame_end = FPS * DURATION_SECONDS

    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = FPS

    scene.render.filepath = os.path.splitext(output_file)[0]
    scene.render.use_file_extension = True



def render_fbx(fbx_path, scene, blend_dir):

    print("\n" + "=" * 60)
    print(f"PROCESSING: {os.path.basename(fbx_path)}")
    print("=" * 60)

    obj, imported_objects = import_fbx(fbx_path)

    try:
        filename = os.path.splitext(os.path.basename(fbx_path))[0]

        # Model klasörü
        output_folder = os.path.join(blend_dir, filename)
        os.makedirs(output_folder, exist_ok=True)

        # Output paths
        photo_file = os.path.join(
            output_folder,
            filename + "_render.jpg"
        )

        video_file = os.path.join(
            output_folder,
            filename + "_render.mp4"
        )

        # ------------------------------------------------
        # 1. PHOTO RENDER
        # ------------------------------------------------
        """
        print("\nSTARTING PHOTO RENDER")

        setup_photo_render(scene, photo_file)

        scene.frame_set(61)
        bpy.context.view_layer.update()

        bpy.ops.render.render(write_still=True)

        print(f"PHOTO FINISHED: {photo_file}")
        """
        # VIDEO RENDER
        print("\nSTARTING VIDEO RENDER")

        setup_render(scene, video_file)

        scene.frame_set(scene.frame_start)
        bpy.context.view_layer.update()

        bpy.ops.render.render(animation=True)

        # Blender'ın oluşturduğu dosyayı yeniden adlandır
        temp_video = os.path.splitext(video_file)[0] + "0001-" + str(scene.frame_end).zfill(4) + ".mp4"

        if os.path.exists(temp_video):
            os.replace(temp_video, video_file)

        print(f"VIDEO FINISHED: {video_file}")

    finally:

        # Modeli sil, sonraki FBX için temizle
        remove_imported_objects(imported_objects)

        bpy.context.view_layer.update()


def main():

    scene = bpy.context.scene

    blend_dir = os.path.dirname(bpy.data.filepath)

    if not blend_dir:
        raise RuntimeError("Save render.blend first.")

    fbx_files = get_fbx_files()

    print(f"\nTotal FBX files: {len(fbx_files)}")

    for index, fbx_path in enumerate(fbx_files, start=1):

        print(f"\nMODEL {index}/{len(fbx_files)}")

        try:
            render_fbx(fbx_path, scene, blend_dir)

        except Exception:
            print(f"ERROR: {fbx_path}")
            traceback.print_exc()
            continue

    print("\n" + "=" * 60)
    print("ALL FBX FILES PROCESSED")
    print("=" * 60)


try:
    main()

except Exception:
    traceback.print_exc()
    raise
