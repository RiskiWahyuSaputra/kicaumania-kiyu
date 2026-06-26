"""
hand_detector.py
----------------
Kelas untuk deteksi tangan menggunakan MediaPipe Hands.
Menyediakan fungsi untuk:
  - Mendeteksi landmark tangan dari frame kamera
  - Menghitung jumlah jari yang terbuka berdasarkan posisi landmark
  - Menggambar landmark tangan ke frame untuk debugging
"""

import cv2
import mediapipe as mp


class HandDetector:
    """
    Kelas untuk mendeteksi tangan dan menghitung jari terbuka
    menggunakan MediaPipe Hands.
    """

    def __init__(self, static_image_mode=False, max_num_hands=1,
                 min_detection_confidence=0.7, min_tracking_confidence=0.5):
        """
        Inisialisasi MediaPipe Hands.

        Parameter:
        - static_image_mode: True untuk gambar statis, False untuk video stream
        - max_num_hands: Jumlah maksimal tangan yang dideteksi
        - min_detection_confidence: Threshold confidence minimum deteksi tangan (0.0 - 1.0)
        - min_tracking_confidence: Threshold confidence minimum tracking tangan (0.0 - 1.0)
        """
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        # Buat objek hands dari MediaPipe
        self.hands = self.mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

        # ID landmark untuk setiap jari (tip dan pip/mcp)
        # Format: (tip_id, pip_id, mcp_id)
        # tip = ujung jari, pip = sendi tengah, mcp = sendi pangkal
        self.finger_landmarks = {
            'thumb':  (4, 3, 2),    # Jempol
            'index':  (8, 6, 5),    # Telunjuk
            'middle': (12, 10, 9),  # Tengah
            'ring':   (16, 14, 13),  # Manis
            'pinky':  (20, 18, 17),  # Kelingking
        }

    def detect(self, frame):
        """
        Proses frame kamera dan deteksi tangan.

        Parameter:
        - frame: Frame gambar dari kamera (BGR format)

        Return:
        - results: Hasil deteksi MediaPipe (berisi landmark tangan atau None)
        """
        # Konversi BGR ke RGB karena MediaPipe butuh RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        return results

    def count_fingers(self, results, frame):
        """
        Hitung jumlah jari yang terbuka dari hasil deteksi.

        Logika:
        - Untuk jempol (thumb): cek apakah tip lebih kiri dari pip
          (dengan mempertimbangkan apakah tangan menghadap kiri atau kanan)
        - Untuk jari lainnya: cek apakah tip lebih atas dari pip
          (koordinat Y lebih kecil = lebih atas di gambar)

        Parameter:
        - results: Hasil deteksi dari self.detect()
        - frame: Frame gambar (untuk mendapatkan ukuran frame)

        Return:
        - fingers_up: Dictionary {nama_jari: True/False}
        - total_fingers: Total jumlah jari terbuka (integer)
        - hand_landmarks: Objek landmark tangan (atau None jika tidak terdeteksi)
        """
        fingers_up = {
            'thumb': False,
            'index': False,
            'middle': False,
            'ring': False,
            'pinky': False
        }

        # Jika tidak ada tangan terdeteksi, return semua False
        if not results.multi_hand_landmarks:
            return fingers_up, 0, None

        # Ambil tangan pertama yang terdeteksi
        hand_landmarks = results.multi_hand_landmarks[0]
        h, w, _ = frame.shape

        # Tentukan apakah tangan menghadap kiri atau kanan
        # Dengan membandingkan posisi pergelangan (landmark 0) dan telapak (landmark 9)
        wrist_x = hand_landmarks.landmark[0].x
        middle_mcp_x = hand_landmarks.landmark[9].x
        is_right_hand = wrist_x < middle_mcp_x

        # Cek setiap jari
        for finger_name, (tip_id, pip_id, mcp_id) in self.finger_landmarks.items():
            tip = hand_landmarks.landmark[tip_id]
            pip = hand_landmarks.landmark[pip_id]
            mcp = hand_landmarks.landmark[mcp_id]

            if finger_name == 'thumb':
                # Khusus jempol: cek posisi horizontal (X)
                # Jempol terbuka jika tip lebih jauh dari pip secara horizontal
                # relatif terhadap arah tangan
                if is_right_hand:
                    fingers_up[finger_name] = tip.x < pip.x
                else:
                    fingers_up[finger_name] = tip.x > pip.x
            else:
                # Untuk jari lain: cek posisi vertikal (Y)
                # Jari terbuka jika tip lebih atas (Y lebih kecil) dari pip
                # Tambahkan sedikit toleransi (0.02) untuk toleransi noise
                fingers_up[finger_name] = tip.y < pip.y - 0.01

        total_fingers = sum(fingers_up.values())
        return fingers_up, total_fingers, hand_landmarks

    def draw_landmarks(self, frame, hand_landmarks):
        """
        Gambar landmark tangan ke frame untuk visualisasi/debugging.

        Parameter:
        - frame: Frame gambar (BGR)
        - hand_landmarks: Objek landmark tangan dari MediaPipe

        Return:
        - frame: Frame dengan landmark tergambar
        """
        if hand_landmarks is not None:
            self.mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_drawing_styles.get_default_hand_landmarks_style(),
                self.mp_drawing_styles.get_default_hand_connections_style()
            )
        return frame

    def get_finger_status_text(self, fingers_up):
        """
        Buat teks status jari untuk ditampilkan di frame.

        Parameter:
        - fingers_up: Dictionary status jari dari self.count_fingers()

        Return:
        - String dengan format "jempol-telunjuk-tengah-manis-kelingking"
          dengan huruf besar jika terbuka, huruf kecil jika tertutup
        """
        names = ['jempol', 'telunjuk', 'tengah', 'manis', 'kelingking']
        status = []
        for name in names:
            key = name if name != 'jempol' else 'thumb'
            key = name if name != 'telunjuk' else 'index'
            key = name if name != 'tengah' else 'middle'
            key = name if name != 'manis' else 'ring'
            key = name if name != 'kelingking' else 'pinky'

            # Map display name ke key yang benar
            key_map = {
                'jempol': 'thumb',
                'telunjuk': 'index',
                'tengah': 'middle',
                'manis': 'ring',
                'kelingking': 'pinky'
            }
            actual_key = key_map[name]
            status.append(name.upper() if fingers_up[actual_key] else name.lower())

        return "-".join(status)

    def release(self):
        """Bebaskan resource MediaPipe."""
        self.hands.close()
