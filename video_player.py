"""
video_player.py
---------------
Fungsi untuk memutar video menggunakan OpenCV.
Dua mode:
  1. play_video() - putar video di window terpisah
  2. VideoOverlay - kelas untuk overlay video ke frame kamera (looping)
     - support chroma key (hapus background hijau)
     - support tanpa chroma key (langsung blend biasa)
"""

import cv2
import numpy as np
import os


# ============================================================
# MODE 1: Video Player (window terpisah)
# ============================================================

def play_video(video_path, window_name="Video Player"):
    """
    Putar file video di window terpisah sampai selesai atau user tekan ESC/q.

    Parameter:
    - video_path: Path ke file video
    - window_name: Nama window
    """
    if not os.path.exists(video_path):
        print(f"[ERROR] File video tidak ditemukan: {video_path}")
        return False

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] Gagal membuka file video: {video_path}")
        return False

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        fps = 30.0
    frame_delay = int(1000 / fps)

    print(f"[INFO] Memutar video: {video_path}")
    print(f"[INFO] FPS: {fps:.1f}, Tekan ESC atau 'q' untuk menghentikan")

    cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow(window_name, frame)
        key = cv2.waitKey(frame_delay) & 0xFF

        if key == 27 or key == ord('q'):
            break

    cap.release()
    cv2.destroyWindow(window_name)
    cv2.waitKey(1)
    return True


# ============================================================
# MODE 2: Video Overlay (embed ke frame kamera)
# ============================================================

class VideoOverlay:
    """
    Kelas untuk menampilkan video sebagai overlay di frame kamera.
    Video dibaca sekali dan disimpan sebagai list frame (looping).

    Dua mode:
    - use_chroma_key=True  : hapus background hijau (0,255,0)
    - use_chroma_key=False : taruh langsung tanpa masking

    Penggunaan:
        overlay = VideoOverlay("videos/cat_small.mp4", 180, 320, use_chroma_key=False)
        frame = overlay.apply(frame, x=50, y=50)
    """

    def __init__(self, video_path, width, height, use_chroma_key=True):
        """
        Inisialisasi overlay.

        Parameter:
        - video_path: Path ke file video
        - width, height: Ukuran overlay yang diinginkan
        - use_chroma_key: True = hapus background hijau, False = tanpa masking
        """
        self.frames = []
        self.current_index = 0
        self.width = width
        self.height = height
        self.use_chroma_key = use_chroma_key

        if not os.path.exists(video_path):
            print(f"[WARNING] Video overlay tidak ditemukan: {video_path}")
            return

        # Baca semua frame dari video
        cap = cv2.VideoCapture(video_path)
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            self.frames.append(frame)
        cap.release()

        mode = "chroma key" if use_chroma_key else "direct"
        print(f"[INFO] Video overlay dimuat: {video_path} "
              f"({width}x{height}, {len(self.frames)} frame, mode: {mode})")

    def get_next_frame(self):
        """Ambil frame berikutnya (looping)."""
        if not self.frames:
            return None
        frame = self.frames[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.frames)
        return frame

    def apply(self, background, x, y):
        """
        Terapkan overlay ke background frame di posisi (x, y).

        Parameter:
        - background: Frame background (BGR)
        - x, y: Posisi kiri-atas overlay

        Return:
            Frame hasil overlay

        # Contoh:
        frame = overlay.apply(frame, x=100, y=100)
        """
        overlay_frame = self.get_next_frame()
        if overlay_frame is None:
            return background

        h_bg, w_bg = background.shape[:2]
        h_ov, w_ov = overlay_frame.shape[:2]

        # Pastikan overlay tidak melewati batas frame
        if x + w_ov > w_bg:
            w_ov = w_bg - x
            overlay_frame = overlay_frame[:, :w_ov]
        if y + h_ov > h_bg:
            h_ov = h_bg - y
            overlay_frame = overlay_frame[:h_ov, :]
        if x < 0 or y < 0 or w_ov <= 0 or h_ov <= 0:
            return background

        result = background.copy()
        roi = result[y:y+h_ov, x:x+w_ov]

        if self.use_chroma_key:
            # ----- CHROMA KEY: Hapus background hijau -----
            hsv = cv2.cvtColor(overlay_frame, cv2.COLOR_BGR2HSV)
            lower_green = np.array([35, 40, 40])
            upper_green = np.array([85, 255, 255])
            mask = cv2.inRange(hsv, lower_green, upper_green)

            # Morphological operations untuk bersihkan noise
            kernel = np.ones((3, 3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)

            mask_inv = cv2.bitwise_not(mask)

            bg_part = cv2.bitwise_and(roi, roi, mask=mask_inv)
            fg_part = cv2.bitwise_and(overlay_frame, overlay_frame, mask=mask_inv)
            combined = cv2.add(bg_part, fg_part)

            result[y:y+h_ov, x:x+w_ov] = combined
        else:
            # ----- DIRECT: Taruh overlay langsung -----
            alpha = 1.0
            beta = 1.0
            combined = cv2.addWeighted(roi, 1 - alpha, overlay_frame, beta, 0)
            result[y:y+h_ov, x:x+w_ov] = overlay_frame

        return result

    def reset(self):
        """Reset ke frame pertama."""
        self.current_index = 0

    def is_loaded(self):
        """Cek apakah video overlay berhasil dimuat."""
        return len(self.frames) > 0
