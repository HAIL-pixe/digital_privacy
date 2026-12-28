"""Perceptual image hashing for user-supplied, consented files only.
Optional dependencies (Pillow + ImageHash); degrades gracefully if absent.
"""


def compute_image_hash(path):
    try:
        from PIL import Image
        import imagehash
    except ImportError:
        return {"available": False, "reason": "Pillow/ImageHash not installed"}
    with Image.open(path) as img:
        return {"available": True, "hash": str(imagehash.phash(img))}


def hash_distance(hash_a, hash_b):
    try:
        import imagehash
    except ImportError:
        return None
    return imagehash.hex2hash(hash_a) - imagehash.hex2hash(hash_b)
