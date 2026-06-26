# Kicaumania - Deteksi Gestur Tangan

Program Python untuk mendeteksi gestur tangan "open palm" (5 jari terbuka) via webcam
dan menampilkan video kucing kecil sebagai overlay di dalam frame kamera.

## Cara Menjalankan

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Generate video kucing kecil dari video asli:
   ```
   python make_cat_video.py
   ```

3. Jalankan program utama:
   ```
   python main.py
   ```

4. Tunjukkan telapak tangan terbuka (5 jari) selama 1 detik di depan kamera
   untuk menampilkan video kucing kecil.

5. Tekan `q` atau `ESC` untuk keluar.

## Konfigurasi

Edit variabel di bagian atas `main.py`:

| Parameter | Default | Keterangan |
|-----------|---------|------------|
| CAT_VIDEO_PATH | videos/cat_small.mp4 | Path video kucing kecil |
| CAMERA_INDEX | 0 | Index webcam |
| FINGER_THRESHOLD | 5 | Jari minimum untuk trigger |
| STABLE_DURATION | 1.0 | Durasi stabil (detik) |
| COOLDOWN_DURATION | 3.0 | Cooldown setelah trigger (detik) |
| CAT_WIDTH | 180 | Lebar overlay (pixel) |
| CAT_HEIGHT | 320 | Tinggi overlay (pixel) |

## make_cat_video.py

Script ini mengambil video `videos/kicaumania.mp4` asli, memperkecil resolusinya
menjadi 20% (216x384), dan menyimpannya ke `videos/cat_small.mp4`.

Ubah `SCALE_PERCENT` di dalam `make_cat_video.py` untuk mengatur ukuran.

## Struktur File

```
main.py              - Loop utama
hand_detector.py     - Deteksi tangan & hitung jari (MediaPipe)
video_player.py      - Overlay video ke frame kamera
make_cat_video.py     - Resize video asli menjadi kecil
requirements.txt     - Dependencies
videos/
  ├── kicaumania.mp4  - Video asli (1080x1920)
  └── cat_small.mp4   - Video kecil hasil resize (216x384)
```

## Cara Kerja

1. Webcam membaca feed real-time
2. MediaPipe mendeteksi landmark tangan
3. Sistem menghitung jari terbuka
4. Jika 5 jari terbuka stabil >= 1 detik:
   - Video kucing kecil (180x320) muncul di tengah frame kamera
   - Overlay di atas feed kamera (bukan window terpisah)
5. Cooldown 3 detik (atau sampai tangan keluar frame)
6. Bisa trigger lagi setelah tangan hilang dan gestur baru
