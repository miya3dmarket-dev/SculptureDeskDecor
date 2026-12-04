
import bpy
import os
import sys
import traceback
import math
from mathutils import Vector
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

EXTRA_PHOTO_ANGLES = [45, 90]
EXTRA_PHOTO_DISTANCE_MULTIPLIER = 1.0
EXTRA_PHOTO_TARGET_OFFSET = (0, 0, 0)

# ------------------------------------------------------------
def render_extra_photos(scene, obj, output_folder, filename):

    original_camera = scene.camera
    original_filepath = scene.render.filepath

    if original_camera is None:
        raise RuntimeError("Scene camera not found.")

    # Ürünün gerçek geometrik merkezini hesapla
    corners = [
        obj.matrix_world @ Vector(corner)
        for corner in obj.bound_box
    ]

    target = sum(corners, Vector((0, 0, 0))) / 8

    target += Vector(EXTRA_PHOTO_TARGET_OFFSET)

    # İlk kameranın gerçek konumunu al
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated_camera = original_camera.evaluated_get(depsgraph)

    camera_position = evaluated_camera.matrix_world.translation.copy()

    direction = camera_position - target

    # İlk kameranın ürüne olan uzaklığı
    distance = direction.length

    distance *= EXTRA_PHOTO_DISTANCE_MULTIPLIER

    # İlk kameranın yatay bakış yönünü koru
    azimuth = math.atan2(direction.y, direction.x)

    # Geçici kamera oluştur
    temp_camera_data = original_camera.data.copy()
    temp_camera_data.animation_data_clear()

    temp_camera = bpy.data.objects.new(
        "ExtraPhotoCamera",
        temp_camera_data
    )

    scene.collection.objects.link(temp_camera)

    scene.camera = temp_camera

    try:

        for angle in EXTRA_PHOTO_ANGLES:

            elevation = math.radians(angle)

            horizontal_distance = distance * math.cos(elevation)
            vertical_distance = distance * math.sin(elevation)

            # Yeni kamera konumu
            temp_camera.location = target + Vector((

                horizontal_distance * math.cos(azimuth),

                horizontal_distance * math.sin(azimuth),

                vertical_distance

            ))

            # Kamerayı ürüne yönlendir
            # Tam üstten çekimde de ilk yatay yönü koru
            temp_camera.rotation_mode = "XYZ"

            temp_camera.rotation_euler = (

                math.radians(90 - angle),

                0,

                azimuth + math.radians(90)

            )

            # Fotoğraf dosyası
            photo_file = os.path.join(
                output_folder,
                f"{filename}_render_{angle}deg.jpg"
            )

            setup_photo_render(scene, photo_file)

            bpy.context.view_layer.update()

            print("\n" + "=" * 60)
            print(f"STARTING {angle} DEGREE PHOTO RENDER")
            print("=" * 60)

            bpy.ops.render.render(write_still=True)

            print(f"PHOTO FINISHED: {photo_file}")

    finally:

        # Orijinal kamerayı geri yükle
        scene.camera = original_camera
        scene.render.filepath = original_filepath

        # Geçici kamerayı temizle
        bpy.data.objects.remove(
            temp_camera,
            do_unlink=True
        )

        bpy.data.cameras.remove(temp_camera_data)

        bpy.context.view_layer.update()
        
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

        print("\nSTARTING PHOTO RENDER")

        setup_photo_render(scene, photo_file)

        scene.frame_set(61)
        bpy.context.view_layer.update()

        bpy.ops.render.render(write_still=True)

        print(f"PHOTO FINISHED: {photo_file}")

        # EXTRA PHOTO RENDERS
        render_extra_photos(
            scene,
            obj,
            output_folder,
            filename
        )
        
        # VIDEO RENDER
        """print("\nSTARTING VIDEO RENDER")

        setup_render(scene, video_file)

        scene.frame_set(scene.frame_start)
        bpy.context.view_layer.update()

        bpy.ops.render.render(animation=True)

        # Blender'ın oluşturduğu dosyayı yeniden adlandır
        temp_video = os.path.splitext(video_file)[0] + "0001-" + str(scene.frame_end).zfill(4) + ".mp4"

        if os.path.exists(temp_video):
            os.replace(temp_video, video_file)

        print(f"VIDEO FINISHED: {video_file}")"""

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
