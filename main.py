"""
main.py
-------
Program utama untuk deteksi gestur tangan via webcam.
Alur kerja:
  1. Buka webcam dan tampilkan feed real-time
  2. Deteksi tangan dan hitung jari terbuka
  3. Jika 5 jari terbuka (open palm) selama >= 1 detik, tampilkan video kucing kecil overlay
  4. Cooldown setelah trigger agar tidak re-trigger berulang
  5. Tekan 'q' atau ESC untuk keluar
"""

import cv2
import time
from hand_detector import HandDetector
from video_player import VideoOverlay


# ============================================================
# PARAMETER KONFIGURASI (ubah sesuai kebutuhan)
# ============================================================

CAT_VIDEO_PATH = "videos/cat_small.mp4"  # Path video kucing kecil (dari make_cat_video.py)
CAMERA_INDEX = 0                         # Index webcam (0 = default)
FINGER_THRESHOLD = 5                     # Jumlah jari minimum untuk trigger
STABLE_DURATION = 1.0                    # Durasi minimal gestur stabil (detik)
COOLDOWN_DURATION = 3.0                  # Durasi cooldown setelah trigger (detik)
WINDOW_NAME = "Kicaumania - Deteksi Gestur Tangan"  # Nama window kamera

# Ukuran overlay video kucing kecil (pixel)
# Video asli sudah di-resize 20% (216x384), bisa diperkecil lagi jika mau
CAT_WIDTH = 180
CAT_HEIGHT = 320


def main():
    """
    Fungsi utama: loop untuk membaca webcam, mendeteksi gestur,
    dan menampilkan video kucing kecil overlay jika kondisi terpenuhi.
    """

    # ----------------------------------------------------------
    # 1. Inisialisasi
    # ----------------------------------------------------------

    # Buat objek deteksi tangan
    detector = HandDetector(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )

    # Buat objek overlay video kucing kecil (tanpa chroma key karena background asli)
    cat_overlay = VideoOverlay(CAT_VIDEO_PATH, CAT_WIDTH, CAT_HEIGHT, use_chroma_key=False)

    # Buka webcam
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print("[ERROR] Gagal membuka webcam. Pastikan kamera terhubung.")
        print(f"[ERROR] Camera index: {CAMERA_INDEX}")
        return

    # Set resolusi window (kecil)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # Buat window untuk menampilkan feed kamera
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_AUTOSIZE)

    # ----------------------------------------------------------
    # 2. Variabel state
    # ----------------------------------------------------------

    status = "STANDBY"          # Status saat ini: STANDBY, TRIGGERED, atau COOLDOWN
    stable_start_time = None    # Waktu saat gestur stabil mulai terdeteksi
    cooldown_start_time = None  # Waktu saat cooldown dimulai
    is_in_cooldown = False      # Apakah sedang dalam masa cooldown
    show_cat = False            # Apakah sedang menampilkan video kucing overlay

    print("=" * 50)
    print("  KICAUMANIA - Deteksi Gestur Tangan")
    print("=" * 50)
    print(f"  Video     : {CAT_VIDEO_PATH} ({CAT_WIDTH}x{CAT_HEIGHT})")
    print(f"  Threshold : {FINGER_THRESHOLD} jari")
    print(f"  Stable    : {STABLE_DURATION} detik")
    print(f"  Cooldown  : {COOLDOWN_DURATION} detik")
    print("=" * 50)
    print("  Tekan 'q' atau ESC untuk keluar")
    print("=" * 50)

    # ----------------------------------------------------------
    # 3. Loop utama
    # ----------------------------------------------------------

    while True:
        # Baca frame dari webcam
        ret, frame = cap.read()

        if not ret:
            print("[ERROR] Gagal membaca frame dari webcam.")
            break

        # Flip frame secara horizontal (mirror) agar lebih natural
        frame = cv2.flip(frame, 1)

        # ----------------------------------------------------------
        # 4. Deteksi tangan dan hitung jari
        # ----------------------------------------------------------

        # Proses frame untuk deteksi tangan
        results = detector.detect(frame)

        # Hitung jari terbuka
        fingers_up, total_fingers, hand_landmarks = detector.count_fingers(results, frame)

        # Gambar landmark tangan ke frame (untuk debugging/visualisasi)
        frame = detector.draw_landmarks(frame, hand_landmarks)

        # ----------------------------------------------------------
        # 5. Cek cooldown
        # ----------------------------------------------------------

        current_time = time.time()

        if is_in_cooldown:
            elapsed_cooldown = current_time - (cooldown_start_time or current_time)

            if elapsed_cooldown >= COOLDOWN_DURATION:
                # Cooldown selesai, kembali ke mode standby
                is_in_cooldown = False
                status = "STANDBY"
                show_cat = False
                stable_start_time = None
                print("[INFO] Cooldown selesai. Kembali ke mode STANDBY.")
            else:
                # Masih dalam cooldown, cek apakah tangan masih terdeteksi
                # Jika tangan KELUAR dari frame, reset cooldown lebih awal
                if total_fingers == 0 and hand_landmarks is None:
                    is_in_cooldown = False
                    status = "STANDBY"
                    show_cat = False
                    stable_start_time = None
                    print("[INFO] Tangan keluar dari frame. Kembali ke STANDBY.")

        # ----------------------------------------------------------
        # 6. Logika trigger (hanya jika tidak dalam cooldown)
        # ----------------------------------------------------------

        if not is_in_cooldown:
            # Reset timer jika jumlah jari berubah (gestur tidak stabil)
            if total_fingers != FINGER_THRESHOLD:
                stable_start_time = None
                if status == "TRIGGERED":
                    status = "STANDBY"
                    show_cat = False

            # Cek apakah gestur sudah stabil selama durasi yang ditentukan
            if total_fingers >= FINGER_THRESHOLD:
                if stable_start_time is None:
                    # Mulai hitung waktu stabil
                    stable_start_time = current_time
                else:
                    # Cek apakah sudah stabil cukup lama
                    elapsed_stable = current_time - stable_start_time
                    if elapsed_stable >= STABLE_DURATION:
                        # TRIGGER! Tampilkan video kucing kecil
                        status = "TRIGGERED"
                        show_cat = True
                        print(f"\n[TRIGGER] Terdeteksi {total_fingers} jari terbuka "
                              f"selama {elapsed_stable:.1f} detik!")
                        print(f"[TRIGGER] Menampilkan video kucing kecil overlay.\n")

                        # Set cooldown setelah trigger
                        is_in_cooldown = True
                        cooldown_start_time = time.time()
                        status = "COOLDOWN"
            else:
                # Tidak cukup jari, reset timer
                stable_start_time = None

        # ----------------------------------------------------------
        # 7. Overlay video kucing kecil (jika aktif)
        # ----------------------------------------------------------

        if show_cat and cat_overlay.is_loaded():
            # Posisi video kcing: kanan atas, sedikit dari tepi
            h, w = frame.shape[:2]
            cat_x = w - CAT_WIDTH - 10   # 10px dari tepi kanan
            cat_y = 10                   # 10px dari tepi atas
            frame = cat_overlay.apply(frame, cat_x, cat_y)

        # ----------------------------------------------------------
        # 8. Tampilkan informasi status di frame
        # ----------------------------------------------------------

        # Background rectangle untuk teks (agar mudah dibaca)
        cv2.rectangle(frame, (10, 10), (450, 130), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (450, 130), (255, 255, 255), 2)

        # Tampilkan jumlah jari terdeteksi
        finger_text = f"Jari terdeteksi: {total_fingers}"
        cv2.putText(frame, finger_text, (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

        # Tampilkan status
        status_color = (0, 255, 0) if status == "STANDBY" else \
                       (0, 165, 255) if status == "COOLDOWN" else \
                       (0, 0, 255)  # TRIGGERED = merah
        cv2.putText(frame, f"Status: {status}", (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)

        # Tampilkan detail jari (hanya jika tangan terdeteksi)
        if hand_landmarks is not None:
            finger_detail = detector.get_finger_status_text(fingers_up)
            cv2.putText(frame, f"Detail: {finger_detail}", (20, 100),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        # Tampilkan instruksi keluar
        cv2.putText(frame, "Tekan 'q' atau ESC untuk keluar", (20, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (150, 150, 150), 1)

        # ----------------------------------------------------------
        # 9. Tampilkan frame di window
        # ----------------------------------------------------------

        cv2.imshow(WINDOW_NAME, frame)

        # ----------------------------------------------------------
        # 10. Cek input keyboard
        # ----------------------------------------------------------

        key = cv2.waitKey(1) & 0xFF

        # Tekan 'q' (113) atau ESC (27) untuk keluar
        if key == ord('q') or key == 27:
            print("\n[INFO] Program dihentikan oleh user.")
            break

    # ----------------------------------------------------------
    # 11. Cleanup
    # ----------------------------------------------------------

    cap.release()
    cv2.destroyAllWindows()
    detector.release()
    print("[INFO] Program selesai. Resource dibersihkan.")


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":
    main()
