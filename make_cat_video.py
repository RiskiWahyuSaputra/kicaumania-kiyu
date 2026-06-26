"""
make_cat_video.py
-----------------
Membuat video kucing kecil dari video kicaumania.mp4 asli.
Video diperkecil (resize) dan disimpan sebagai overlay.

Cara jalanakan:
    python make_cat_video.py

Input : videos/kicaumania.mp4 (1080x1920)
Output: videos/cat_small.mp4 (216x384, 20% ukuran asli)
"""

import cv2

# ============================================================
# KONFIGURASI
# ============================================================
INPUT_PATH = "videos/kicaumania.mp4"
OUTPUT_PATH = "videos/cat_small.mp4"
SCALE_PERCENT = 20  # Persentase ukuran output dari asli (20% = 1/5 ukuran)


def main():
    """Resize video asli menjadi kecil untuk overlay."""

    # Buka video asli
    cap = cv2.VideoCapture(INPUT_PATH)
    if not cap.isOpened():
        print(f"[ERROR] Gagal membuka video: {INPUT_PATH}")
        return

    # Dapatkan properti video asli
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width_orig = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height_orig = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Hitung ukuran output
    width_out = int(width_orig * SCALE_PERCENT / 100)
    height_out = int(height_orig * SCALE_PERCENT / 100)

    print(f"Video asli : {INPUT_PATH}")
    print(f"Ukuran    : {width_orig}x{height_orig} -> {width_out}x{height_out}")
    print(f"FPS       : {fps}")
    print(f"Frames    : {total_frames}")
    print(f"Scale     : {SCALE_PERCENT}%")

    # Buat video writer
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(OUTPUT_PATH, fourcc, fps, (width_out, height_out))

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Resize frame
        small_frame = cv2.resize(frame, (width_out, height_out),
                                 interpolation=cv2.INTER_AREA)
        out.write(small_frame)
        frame_count += 1

        # Progress setiap 30 frame
        if frame_count % 30 == 0:
            print(f"  Processing frame {frame_count}/{total_frames}...", end="\r")

    cap.release()
    out.release()

    print(f"\nSelesai! Video kecil tersimpan di: {OUTPUT_PATH}")
    print(f"Output: {width_out}x{height_out}, {frame_count} frames, {fps:.1f} fps")


if __name__ == "__main__":
    main()
