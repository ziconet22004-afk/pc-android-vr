import socket
import time
import cv2
import mss
import numpy as np

# ================= НАСТРОЙКИ ПОД WI-FI 2.4 ГГц =================
VIDEO_PORT = 5000
STREAM_WIDTH = 960
STREAM_HEIGHT = 540
JPEG_QUALITY = 45
TARGET_FPS = 30
# ===============================================================

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def video_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", VIDEO_PORT))
    server.listen(1)
    print(f"[ВИДЕО] TCP {VIDEO_PORT} готов...")

    frame_interval = 1.0 / TARGET_FPS
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]

    with mss.mss() as sct:
        monitor = sct.monitors[1]
        while True:
            conn, addr = server.accept()
            print(f"[ПОДКЛЮЧЕНО] {addr[0]}")
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            try:
                while True:
                    t0 = time.time()
                    img = np.array(sct.grab(monitor))
                    frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    if (frame.shape[1], frame.shape[0]) != (STREAM_WIDTH, STREAM_HEIGHT):
                        frame = cv2.resize(
                            frame,
                            (STREAM_WIDTH, STREAM_HEIGHT),
                            interpolation=cv2.INTER_LINEAR,
                        )

                    ok, buf = cv2.imencode(".jpg", frame, encode_param)
                    if not ok:
                        continue
                    payload = buf.tobytes()
                    conn.sendall(len(payload).to_bytes(4, "big") + payload)

                    dt = time.time() - t0
                    if dt < frame_interval:
                        time.sleep(frame_interval - dt)
            except Exception:
                print("[ОТКЛЮЧЕНО] Ожидание клиента...")
                conn.close()

if __name__ == "__main__":
    print("=" * 45)
    print(f"  ВВЕДИТЕ ЭТОТ IP В ТЕЛЕФОНЕ: {get_local_ip()}")
    print("=" * 45)
    video_server()
