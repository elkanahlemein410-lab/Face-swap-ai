import os
from typing import List, Dict

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKFLOW_DIR = os.path.join(ROOT_DIR, 'workflow')

file_types = [
    ('Image', ('*.png', '*.jpg', '*.jpeg', '*.gif', '*.bmp')),
    ('Video', ('*.mp4', '*.mkv', '*.mov', '*.webm'))
]

source_path = None
target_path = None
output_path = None

frame_processors: List[str] = []

keep_fps = False
keep_audio = True
keep_frames = False
many_faces = False

video_encoder = 'libx264'
video_quality = 18

max_memory = 4

execution_providers: List[str] = ['CPUExecutionProvider']
execution_threads = 2

headless = True

log_level = 'error'

fp_ui: Dict[str, bool] = {
    'face_enhancer': False
}

nsfw = False

camera_input_combobox = None
webcam_preview_running = False
