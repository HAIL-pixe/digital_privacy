"""Video frame hashing stub for consented, user-supplied files only.
Optional dependency (opencv-python-headless). Telegram media is never
downloaded or passed here.
"""


def analyze_video_file(path, max_frames=5):
    try:
        import cv2  # noqa: F401
    except ImportError:
        return {"available": False, "reason": "opencv-python-headless not installed",
                "frames_sampled": 0}
    return {"available": True, "frames_sampled": 0,
            "note": "Hook: sample frames here and hash with models/image_matcher.py"}
