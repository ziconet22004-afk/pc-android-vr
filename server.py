import socket
import threading
import time
import ctypes
import cv2
import mss
import numpy as np

# ================= НАСТРОЙКИ ПОД WI-FI 2.4 ГГц =================
VIDEO_PORT = 5000
GYRO_PORT = 5001
STREAM_WIDTH = 960
STREAM_HEIGHT = 540
JPEG_QUALITY = 45
TARGET_FPS = 30
GYRO_SENSITIVITY = 18.0
DEADZONE = 0.08
# ===============================================================

MOUSEEVENTF_MOVE = 0x0001
def move_mouse_relative(dx, dy):
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_MOVE, int(dx), int(dy), 0, 0)

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def gyro_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", GYRO_PORT))
    print(f"[ГИРОСКОП] Слушаю UDP порт {GYRO_PORT}...")

    while True:
        try:
            data, _ = sock.recvfrom(1024)
            text = data.decode('utf-8').strip()
            parts = text.split(',')
            if len(parts) == 2:
                d_yaw = float(parts[0])   # поворот влево/вправо
                d_pitch = float(parts[1]) # наклон вверх/вниз

                if abs(d_yaw) < DEADZONE:
                    d_yaw = 0
                if abs(d_pitch) < DEADZONE:
                    d_pitch = 0

                if d_yaw != 0 or d_pitch != 0:
                    move_mouse_relative(-d_yaw * GYRO_SENSITIVITY, d_pitch * GYRO_SENSITIVITY)
        except Exception as e:
            print("Ошибка гироскопа:", e)

def video_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", VIDEO_PORT))
    server.listen(1)
    print(f"[ВИДЕО] Жду подключения телефона на TCP порт {VIDEO_PORT}...")

    frame_interval = 1.0 / TARGET_FPS
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]

    with mss.mss() as sct:
        monitor = sct.monitors[1]
        while True:
            conn, addr = server.accept()
            print(f"[ПОДКЛЮЧЕНО] Телефон: {addr[0]}")
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            try:
                while True:
                    start = time.time()
                    img = np.array(sct.grab(monitor))
                    frame = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                    frame = cv2.resize(frame, (STREAM_WIDTH, STREAM_HEIGHT))
                    _, buf = cv2.imencode('.jpg', frame, encode_param)
                    data = buf.tobytes()

                    # Отправляем 4 байта (длина кадра) + сам JPEG
                    length = len(data).to_bytes(4, byteorder='big')
                    conn.sendall(length + data)

                    elapsed = time.time() - start
                    if elapsed < frame_interval:
                        time.sleep(frame_interval - elapsed)
            except Exception:
                print("[ОТКЛЮЧЕНО] Жду новое подключение...")
                conn.close()

if __name__ == '__main__':
    print("=" * 45)
    print(f"  ВВЕДИТЕ ЭТОТ IP В ТЕЛЕФОНЕ: {get_local_ip()}")
    print("=" * 45)
    threading.Thread(target=gyro_server, daemon=True).start()
    video_server()
