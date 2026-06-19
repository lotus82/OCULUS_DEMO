"""
Модуль работы с камерой через GStreamer с выводом в системное окно.

Особенности:
- **Кроссплатформенность**: поддерживаются Linux и Windows.
- **Отображение**: через autovideosink, OpenCV не используется.
- **Запись в файл**: функция record_to_file().
"""

import os
import signal
import sys
import subprocess
from typing import List, Optional

# Путь к gst-launch-1.0 (или переменная окружения GST_LAUNCH_PATH).
GST_LAUNCH_PATH_DEFAULT = r"C:\Program Files\gstreamer\1.0\msvc_x86_64\bin\gst-launch-1.0.exe"


# === Просмотр ===
DEFAULT_WIDTH = 1920
DEFAULT_HEIGHT = 1080
DEFAULT_FPS = 120
DEFAULT_VIDEO_TYPE = "MJPEG"


# === Запись в файл ===
# Цель: запись зрачковых реакций — микродвижения глаза, колебания диаметра зрачка.
# Критично: 120 fps (скорость первична), затем качество для различения деталей.
# Если FPS падает — отключить RECORD_SHOW_PREVIEW или понизить разрешение (напр. 1280x720).
RECORD_OUTPUT_PATH = "recording.mp4"
RECORD_WIDTH = 800
RECORD_HEIGHT = 600
RECORD_FPS = 120
RECORD_VIDEO_CODEC = "x264enc"  # На Linux можно mpph264enc
RECORD_BITRATE_KBPS = 20000  # Высокий bitrate для 120 fps и микродеталей зрачка
RECORD_QUALITY = 23  # qp для constant quality (если используется)
RECORD_SPEED_PRESET = "ultrafast"  # Важно для удержания 120 fps; качество через bitrate
RECORD_TUNE = "zerolatency"  # Минимальная задержка, минимум буферизации
RECORD_KEYFRAME_INTERVAL = 120  # Ключевой кадр раз в секунду при 120 fps
RECORD_SHOW_PREVIEW = False  # False — все ресурсы на кодирование (больше шансов 120 fps)
RECORD_MUX = "mp4mux"


def build_linux_pipeline(
    width: int, height: int, fps: int, device: str, video_type: str = "MJPEG"
) -> str:
    """Linux‑пайплайн."""
    if video_type.upper() == "MJPEG":
        caps = f"image/jpeg,width={width},height={height},framerate={fps}/1"
        decode = "jpegparse ! mppjpegdec ! "
    else:
        caps = f"video/x-raw,width={width},height={height},framerate={fps}/1"
        decode = ""
    return (
        f"v4l2src device={device} num-buffers=-1 io-mode=4 ! "
        f"{caps} ! {decode}"
        f"videoconvert n-threads=4 ! autovideosink sync=false"
    )


def build_windows_pipeline(
    width: int, height: int, fps: int, device_index: int, video_type: str
) -> str:
    """Windows‑пайплайн (ksvideosrc)."""
    if video_type.upper() == "MJPEG":
        return (
            f"ksvideosrc device-index={device_index} ! "
            f"image/jpeg,width={width},height={height},framerate={fps}/1 ! "
            f"jpegdec ! videoconvert ! autovideosink sync=false"
        )
    else:
        return (
            f"ksvideosrc device-index={device_index} ! "
            f"video/x-raw,width={width},height={height},framerate={fps}/1,format=YUY2 ! "
            f"videoconvert ! autovideosink sync=false"
        )


def _get_gst_launch_path() -> str:
    path = os.environ.get("GST_LAUNCH_PATH", GST_LAUNCH_PATH_DEFAULT).strip()
    if path.endswith(os.sep) or (sys.platform == "win32" and path.endswith("/")):
        exe = "gst-launch-1.0.exe" if sys.platform.startswith("win") else "gst-launch-1.0"
        path = os.path.join(path.rstrip("/\\"), exe)
    return path


def _popen_creationflags() -> int:
    """Флаги для Popen: на Windows — новая группа процессов, чтобы graceful shutdown (Ctrl+Break) работал."""
    if sys.platform == "win32":
        return subprocess.CREATE_NEW_PROCESS_GROUP
    return 0


def build_command(
    width: int, height: int, fps: int, device: str, device_index: int, video_type: str
) -> List[str]:
    """Строит команду gst-launch-1.0 для просмотра."""
    if sys.platform.startswith("linux"):
        pipeline = build_linux_pipeline(width, height, fps, device, video_type)
    elif sys.platform.startswith("win"):
        pipeline = build_windows_pipeline(width, height, fps, device_index, video_type)
    else:
        raise RuntimeError(f"Платформа не поддерживается: {sys.platform}")

    cmd = [_get_gst_launch_path()] + pipeline.split()
    print("Команда GStreamer:\n", " ".join(cmd))
    return cmd


def build_record_pipeline(
    width: int,
    height: int,
    fps: int,
    device: str,
    device_index: int,
    video_type: str,
    output_path: str,
    show_preview: bool = True,
) -> str:
    """
    Строит пайплайн для записи в файл (с опциональным выводом).
    tee разводит поток на файл и при необходимости на autovideosink.
    """
    if sys.platform.startswith("linux"):
        if video_type.upper() == "MJPEG":
            caps = f"image/jpeg,width={width},height={height},framerate={fps}/1"
            src = (
                f"v4l2src device={device} num-buffers=-1 io-mode=4 ! {caps} ! "
                f"jpegparse ! mppjpegdec ! videoconvert ! "
            )
        else:
            caps = f"video/x-raw,width={width},height={height},framerate={fps}/1"
            src = f"v4l2src device={device} num-buffers=-1 io-mode=4 ! {caps} ! videoconvert ! "
    elif sys.platform.startswith("win"):
        if video_type.upper() == "MJPEG":
            src = (
                f"ksvideosrc device-index={device_index} ! "
                f"image/jpeg,width={width},height={height},framerate={fps}/1 ! "
                f"jpegdec ! videoconvert ! "
            )
        else:
            src = (
                f"ksvideosrc device-index={device_index} ! "
                f"video/x-raw,width={width},height={height},framerate={fps}/1,format=YUY2 ! "
                f"videoconvert ! "
            )
    else:
        raise RuntimeError(f"Платформа не поддерживается: {sys.platform}")

    enc = (
        f"{RECORD_VIDEO_CODEC} bitrate={RECORD_BITRATE_KBPS} "
        f"speed-preset={RECORD_SPEED_PRESET} tune={RECORD_TUNE} "
        f"key-int-max={RECORD_KEYFRAME_INTERVAL} ! "
    )
    mux = f"{RECORD_MUX} ! filesink location={output_path}"

    if show_preview:
        # tee разводит поток: одна ветка в файл, другая на экран
        pipeline = f"{src} tee name=t t. ! queue ! {enc} {mux} t. ! queue ! autovideosink sync=false"
    else:
        pipeline = f"{src} {enc} {mux}"

    return pipeline


def record_to_file(
    output_path: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    fps: Optional[int] = None,
    device: Optional[str] = None,
    device_index: Optional[int] = None,
    video_type: Optional[str] = None,
    show_preview: Optional[bool] = None,
) -> subprocess.Popen:
    """
    Запускает запись в файл. Возвращает процесс Popen.
    Остановка: process.terminate() или Ctrl+C.
    """
    out = output_path or RECORD_OUTPUT_PATH
    w = width if width is not None else RECORD_WIDTH
    h = height if height is not None else RECORD_HEIGHT
    f = fps if fps is not None else RECORD_FPS
    dev = device or "/dev/video0"
    idx = device_index if device_index is not None else 0
    vt = video_type or DEFAULT_VIDEO_TYPE
    preview = show_preview if show_preview is not None else RECORD_SHOW_PREVIEW

    pipeline = build_record_pipeline(w, h, f, dev, idx, vt, out, preview)
    # -e: при остановке отправить EOS в пайплайн, чтобы mp4mux корректно финализировал файл
    cmd = [_get_gst_launch_path(), "-e"] + pipeline.split()
    print("Запись GStreamer:\n", " ".join(cmd))
    return subprocess.Popen(cmd, creationflags=_popen_creationflags())


def _stop_proc(proc: Optional[subprocess.Popen]) -> None:
    """Корректная остановка процесса. Для записи — graceful shutdown (EOS), чтобы MP4 финализировался."""
    if proc is None or proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            proc.send_signal(signal.SIGINT)
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()


def run_console() -> None:
    """
    При запуске открывается просмотр. В консоли:
      r — начать запись (окно остаётся, идёт запись в файл)
      s — остановить запись (просмотр продолжается)
      q — выход
    """
    width = DEFAULT_WIDTH
    height = DEFAULT_HEIGHT
    fps = DEFAULT_FPS
    video_type = DEFAULT_VIDEO_TYPE
    device = "/dev/video0"
    device_index = 0

    current_proc: Optional[subprocess.Popen] = None
    is_recording = False

    def start_view_only() -> Optional[subprocess.Popen]:
        """Запуск только просмотра."""
        cmd = build_command(width, height, fps, device, device_index, video_type)
        return subprocess.Popen(cmd, creationflags=_popen_creationflags())

    def start_view_and_record() -> Optional[subprocess.Popen]:
        """Запуск просмотра с записью в файл (разрешение/FPS записи — из RECORD_*)."""
        pipeline = build_record_pipeline(
            RECORD_WIDTH, RECORD_HEIGHT, RECORD_FPS, device, device_index, video_type,
            RECORD_OUTPUT_PATH, show_preview=RECORD_SHOW_PREVIEW
        )
        cmd = [_get_gst_launch_path(), "-e"] + pipeline.split()
        print("Команда записи:", " ".join(cmd))
        return subprocess.Popen(cmd, creationflags=_popen_creationflags())

    print(
        "=== Просмотр + запись ===\n"
        "  r — начать запись\n"
        "  s — остановить запись\n"
        "  q — выход\n"
        f"Файл: {RECORD_OUTPUT_PATH}\n"
        f"Параметры записи: {RECORD_WIDTH}x{RECORD_HEIGHT} @ {RECORD_FPS} fps, "
        f"bitrate={RECORD_BITRATE_KBPS}k, preset={RECORD_SPEED_PRESET}, preview={RECORD_SHOW_PREVIEW}\n"
    )

    try:
        current_proc = start_view_only()
        print("Просмотр запущен.")
    except FileNotFoundError:
        print("Не найден gst-launch-1.0.")
        return
    except Exception as e:
        print(f"Ошибка: {e}")
        return

    while True:
        try:
            cmd = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break

        if cmd == "q":
            break
        elif cmd == "r":
            if is_recording:
                print("Запись уже идёт.")
                continue
            _stop_proc(current_proc)
            try:
                current_proc = start_view_and_record()
                is_recording = True
                print("Запись запущена. 's' — остановить.")
            except Exception as e:
                print(f"Ошибка: {e}")
                current_proc = start_view_only()
        elif cmd == "s":
            if not is_recording:
                print("Запись не запущена.")
                continue
            _stop_proc(current_proc)
            is_recording = False
            print(f"Запись остановлена. Файл: {RECORD_OUTPUT_PATH}")
            try:
                current_proc = start_view_only()
                print("Просмотр продолжен.")
            except Exception as e:
                print(f"Ошибка: {e}")
        elif cmd:
            print("Команды: r, s, q.")

    _stop_proc(current_proc)
    print("Выход.")


def main() -> None:
    """Запуск просмотра камеры."""
    width = DEFAULT_WIDTH
    height = DEFAULT_HEIGHT
    fps = DEFAULT_FPS
    video_type = DEFAULT_VIDEO_TYPE
    device = "/dev/video0"
    device_index = 0

    try:
        cmd = build_command(width, height, fps, device, device_index, video_type)
    except RuntimeError as e:
        print(e)
        return

    try:
        proc = subprocess.Popen(cmd, creationflags=_popen_creationflags())
        print("gst-launch-1.0 запущен. Закройте окно или Ctrl+C для остановки.")
        proc.wait()
    except FileNotFoundError:
        print("Не найден gst-launch-1.0. Установите GStreamer и добавьте в PATH.")
    except KeyboardInterrupt:
        try:
            proc.terminate()
        except Exception:
            pass


if __name__ == "__main__":
    run_console()
   # if len(sys.argv) > 1 and sys.argv[1].lower() in ("record", "rec", "r", "console"):
   #     run_console()
    #else:
    #    main()
