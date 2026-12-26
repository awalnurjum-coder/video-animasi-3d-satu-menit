# video-animasi-3d-satu-menit

Video animasi 3D gaya podcast, 60 detik (1920x1080): Awal dan Fatimah mengobrol di studio "Ngobrol Ilmu" tentang Al-Khawarizmi, Baitul Hikmah, dan kata "algoritma".

Tonton: [video/ngobrol-ilmu.mp4](video/ngobrol-ilmu.mp4)

## Isi

| Berkas | Fungsi |
| --- | --- |
| `script.txt` | Dialog. `N` = Fatimah, `R` = Awal |
| `tts.py`, `audio.py` | Membuat suara, musik, dan waktu tiap kalimat (`mix.wav`, `voice.wav`, `tl.json`) |
| `asr.py` | Opsional: memeriksa pelafalan dengan transkripsi otomatis |
| `scene.py` | Studio, karakter, perpustakaan, kota Baghdad, kamera, dan animasi (Blender) |
| `render.py` | Merender 720 gambar ke `fr/`; bisa dilanjutkan jika terhenti |
| `frames.py`, `post.py` | Menggabungkan gambar, zoom, nama, subtitle, dan suara menjadi MP4 |

## Cara membuat videonya

Perlu Linux, Python 3.13, ffmpeg, dan font Inter di `/usr/share/fonts/opentype/inter/`.

```bash
pip install -r requirements.txt
mkdir -p model
curl -L https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2 | tar xj -C model
python3 audio.py
python3 render.py full
python3 post.py video.mp4
```

Render memakan waktu sekitar 50 menit pada CPU 4 inti. Jika `script.txt` diubah, jalankan `audio.py` lagi dan hapus `fr/` sebelum merender ulang.

`asr.py` perlu model `sherpa-onnx-whisper-small` dari halaman rilis `asr-models` sherpa-onnx, diekstrak ke `asr/`.
