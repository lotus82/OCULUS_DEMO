"""
Синхронная запись с двух камер через FFmpeg.
Использует один процесс ffmpeg с двумя входами dshow — кадры получают общий таймлайн.
"""

import platform
import subprocess as sp
import threading
import time
from datetime import datetime
from typing import Iterator, Optional, Tuple, Union

try:
    import cv2
    import numpy as np
    _HAS_CV2 = True
except ImportError:
    _HAS_CV2 = False

# --- Глобальные переменные для управления записью и отображением (из консоли или UI) ---
# Установите .set() для запуска/остановки из любого кода
RECORD_START_EVENT = threading.Event()   # set() — начать запись (аналог r)
RECORD_STOP_EVENT = threading.Event()    # set() — остановить запись (аналог s)
VIEW_START_EVENT = threading.Event()     # set() — начать отображение кадров (аналог v)
VIEW_STOP_EVENT = threading.Event()     # set() — остановить отображение (аналог p)
DISPLAY_STOPPED_EVENT = threading.Event()  # set() когда отображение освободило камеры
DISPLAY_STOPPED_EVENT.set()  # изначально камеры свободны

# FPS отображения: меньше = ниже задержка (камеры 120 fps, отображение 30 — типичные значения)
DISPLAY_FPS: int = 30

# При записи VIEW_START_EVENT обрабатывается pipe_reader, view_controller не запускает standalone
RECORDING_ACTIVE: bool = False

# Состояние: когда произошли события (заполняются автоматически)
RECORDING_STARTED_AT: Optional[datetime] = None   # когда процесс начал запись
RECORDING_STOP_REQUESTED_AT: Optional[datetime] = None   # когда нажали остановку
RECORDING_FINISHED_AT: Optional[datetime] = None   # когда процесс завершил запись в файл
RECORDING_FINISHED_OK: Optional[bool] = None   # True — корректное завершение, False — нет


def record_sync_two_cameras_ffmpeg(
    camera1: str,
    camera2: str,
    output1: str = "cam1.mp4",
    output2: str = "cam2.mp4",
    width: int = 640,
    height: int = 480,
    fps: int = 120,
    duration_sec: Optional[float] = None,
    stop_event: Optional[threading.Event] = None,
) -> sp.Popen:
    """
    Синхронная запись с двух камер в один процесс FFmpeg.

    Оба потока захватываются в одном вызове ffmpeg, поэтому получают общий таймлайн
    и минимальное расхождение по времени между камерами.

    Параметры:
        camera1, camera2: имена устройств (напр. "Miracle 3D Camera", "USB 12MP HD Camera")
        output1, output2: пути к выходным MP4-файлам
        width, height: разрешение
        fps: частота кадров
        duration_sec: ограничение длины записи в секундах (None = до Ctrl+C/stop_event)
        stop_event: при set() ffmpeg завершается (graceful через SIGINT)

    Возвращает процесс subprocess.Popen. Для остановки: stop_event.set() (graceful).
    Важно: не вызывать proc.terminate() — FFmpeg не успеет записать moov, файлы будут пустыми.

    Платформа: Windows (dshow).
    """
    if platform.system() != "Windows":
        raise RuntimeError("record_sync_two_cameras_ffmpeg поддерживает только Windows (dshow)")

    dev1 = camera1 if camera1.startswith("video=") else f"video={camera1}"
    dev2 = camera2 if camera2.startswith("video=") else f"video={camera2}"

    # -copyts/-start_at_zero с dshow могут приводить к пустым файлам (см. video.stackexchange)
    out_opts = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
                "-movflags", "+faststart", "-f", "mp4"]
    duration_args = ["-t", str(duration_sec)] if duration_sec is not None else []

    dshow_opts = ["-f", "dshow", "-rtbufsize", "256M", "-video_size", f"{width}x{height}", "-framerate", str(fps)]
    cmd = [
        "ffmpeg", "-y",
        *dshow_opts, "-i", dev1,
        *dshow_opts, "-i", dev2,
        "-map", "0:v", *out_opts, *duration_args, output1,
        "-map", "1:v", *out_opts, *duration_args, output2,
    ]

    proc = sp.Popen(
        cmd,
        stdin=sp.PIPE,
        stdout=sp.DEVNULL,
        stderr=sp.DEVNULL,  # PIPE без чтения блокирует ffmpeg при заполнении буфера
    )

    if stop_event is not None:

        def wait_stop():
            stop_event.wait()
            try:
                proc.stdin.write(b"q")
                proc.stdin.flush()
            except (BrokenPipeError, OSError):
                pass
            # Не вызывать terminate() — ffmpeg должен сам завершиться по "q",
            # иначе MP4 не успевает записать moov и файлы остаются пустыми

        threading.Thread(target=wait_stop, daemon=True).start()

    return proc


def record_sync_two_cameras_with_display_ffmpeg(
    camera1: str,
    camera2: str,
    output1: str = "cam1.mp4",
    output2: str = "cam2.mp4",
    width: int = 640,
    height: int = 480,
    fps: int = 120,
    display_fps: int = 30,
    duration_sec: Optional[float] = None,
    stop_event: Optional[threading.Event] = None,
) -> Tuple[sp.Popen, int]:
    """
    Запись в файлы (120 fps) + вывод в pipe для отображения (30 fps) в одном процессе.

    Фильтр split дублирует поток: одна ветвь — в файл (полное качество), другая — в pipe.
    Запись приоритетнее, pipe нужно читать, иначе ffmpeg заблокируется.

    Возвращает (proc, display_frame_size) — размер кадра для pipe в байтах (width*2 x height x 3).
    """
    if platform.system() != "Windows":
        raise RuntimeError("Поддерживается только Windows (dshow)")

    dev1 = camera1 if camera1.startswith("video=") else f"video={camera1}"
    dev2 = camera2 if camera2.startswith("video=") else f"video={camera2}"

    out_opts = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
                "-b:v", "20M", "-movflags", "+faststart", "-f", "mp4"]
    duration_args = ["-t", str(duration_sec)] if duration_sec is not None else []
    dshow_opts = ["-f", "dshow", "-rtbufsize", "256M", "-video_size", f"{width}x{height}", "-framerate", str(fps)]

    # split: [0a],[1a] в файлы (120fps), [0b],[1b] -> fps=30 -> hstack -> pipe
    filt = (
        f"[0:v]split=2[0a][0b];[1:v]split=2[1a][1b];"
        f"[0b]fps=fps={display_fps},format=bgr24[0d];[1b]fps=fps={display_fps},format=bgr24[1d];"
        f"[0d][1d]hstack=inputs=2[v]"
    )
    display_width = width * 2
    display_frame_size = display_width * height * 3

    cmd = [
        "ffmpeg", "-y",
        *dshow_opts, "-i", dev1,
        *dshow_opts, "-i", dev2,
        "-filter_complex", filt,
        "-map", "[0a]", *out_opts, *duration_args, output1,
        "-map", "[1a]", *out_opts, *duration_args, output2,
        "-map", "[v]", "-f", "rawvideo", "-pix_fmt", "bgr24", "-an",
        "-",
    ]

    proc = sp.Popen(
        cmd,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        bufsize=display_frame_size * 4,
    )

    if stop_event is not None:

        def wait_stop():
            stop_event.wait()
            try:
                proc.stdin.write(b"q")
                proc.stdin.flush()
            except (BrokenPipeError, OSError):
                pass

        threading.Thread(target=wait_stop, daemon=True).start()

    return proc, display_frame_size


def iter_frames_ffmpeg(
    camera1: str,
    camera2: Optional[str] = None,
    width: int = 640,
    height: int = 480,
    fps: int = 120,
    stop_event: Optional[threading.Event] = None,
    display_fps: Optional[int] = None,
) -> Iterator[Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]]:
    """
    Итератор кадров из FFmpeg-процесса в формате OpenCV (BGR, numpy).

    Если camera2=None — одна камера, yield frame (np.ndarray BGR).
    Если camera2 задана — две камеры (sync), yield (frame1, frame2).

    Параметры:
        camera1, camera2: имена устройств dshow
        width, height, fps: параметры захвата
        stop_event: при set() чтение останавливается
        display_fps: при задании — режим низкой задержки: fps-фильтр + min буферы.
                     Рекомендуется 20–30 для отображения (меньше буфер = меньше лаг).

    Пример:
        for frame1, frame2 in iter_frames_ffmpeg("Cam1", "Cam2", stop_event=ev, display_fps=30):
            cv2.imshow("1", frame1)
            cv2.imshow("2", frame2)
            if cv2.waitKey(1) == ord("q"):
                ev.set()
                break
    """
    if not _HAS_CV2:
        raise ImportError("Требуется opencv-python и numpy: pip install opencv-python numpy")
    if platform.system() != "Windows":
        raise RuntimeError("iter_frames_ffmpeg поддерживает только Windows (dshow)")

    dev1 = camera1 if camera1.startswith("video=") else f"video={camera1}"
    dual = camera2 is not None
    if dual:
        dev2 = camera2 if camera2.startswith("video=") else f"video={camera2}"

    # Режим низкой задержки: fps-фильтр; rtbuf 8M — компромисс лаг/стабильность
    low_latency = display_fps is not None
    rtbuf = "8M" if low_latency else "256M"
    low_latency_opts = (
        ["-fflags", "nobuffer", "-flags", "low_delay", "-analyzeduration", "500000", "-probesize", "65536"]
        if low_latency
        else []
    )
    # Синхронизация двух камер: wallclock + минимальная очередь
    # -use_wallclock_as_timestamps 1 — общие метки времени для сопоставления кадров
    # -thread_queue_size 4 — малый буфер, чтобы кадры не отставали друг от друга (2 может блокировать)
    sync_opts = ["-use_wallclock_as_timestamps", "1", "-thread_queue_size", "4"]
    dshow_opts = ["-f", "dshow", "-rtbufsize", rtbuf] + sync_opts + ["-video_size", f"{width}x{height}", "-framerate", str(fps)]

    if dual:
        dfps = display_fps or fps
        # setpts=PTS-STARTPTS — нормализация таймлайна для hstack (сопоставление по PTS)
        filt = (
            f"[0:v]setpts=PTS-STARTPTS,fps=fps={dfps},format=bgr24[a];"
            f"[1:v]setpts=PTS-STARTPTS,fps=fps={dfps},format=bgr24[b];"
            f"[a][b]hstack=inputs=2[v]"
        )
        cmd = [
            "ffmpeg", "-y",
            *low_latency_opts,
            *dshow_opts, "-i", dev1,
            *dshow_opts, "-i", dev2,
            "-filter_complex", filt,
            "-map", "[v]",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-an",
            "-",
        ]
        frame_width = width * 2
    else:
        if low_latency:
            dfps = display_fps or fps
            filt = f"[0:v]fps=fps={dfps},format=bgr24[v]"
            cmd = ["ffmpeg", "-y", *low_latency_opts, *dshow_opts, "-i", dev1,
                   "-filter_complex", filt, "-map", "[v]",
                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "-"]
        else:
            cmd = ["ffmpeg", "-y", *dshow_opts, "-i", dev1,
                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "-"]
        frame_width = width

    frame_size = frame_width * height * 3
    pipe_buf = frame_size * 2 if low_latency else frame_size * 4
    proc = sp.Popen(
        cmd,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.DEVNULL,
        bufsize=pipe_buf,
    )

    def _stop_check() -> bool:
        return stop_event is not None and stop_event.is_set()

    try:
        frame_idx = 0
        while not _stop_check() and proc.poll() is None:
            raw = proc.stdout.read(frame_size)
            if len(raw) < frame_size:
                break
            arr = np.frombuffer(raw, dtype=np.uint8).reshape((height, frame_width, 3)).copy()
            if dual:
                frame1 = arr[:, :width, :].copy()
                frame2 = arr[:, width:, :].copy()
                yield frame1, frame2
            else:
                yield arr
            frame_idx += 1
    finally:
        try:
            proc.stdin.write(b"q")
            proc.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        try:
            proc.wait(timeout=2)
        except sp.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=2)


def _reset_recording_state() -> None:
    """Сброс глобального состояния записи перед новым стартом."""
    global RECORDING_STARTED_AT, RECORDING_STOP_REQUESTED_AT
    global RECORDING_FINISHED_AT, RECORDING_FINISHED_OK
    RECORDING_STARTED_AT = None
    RECORDING_STOP_REQUESTED_AT = None
    RECORDING_FINISHED_AT = None
    RECORDING_FINISHED_OK = None


def run_console_loop(
    camera1: str = "Miracle 3D Camera",
    camera2: str = "USB 12MP HD Camera",
    output1: str = "cam1.mp4",
    output2: str = "cam2.mp4",
    **kwargs,
) -> None:
    """
    Цикл управления: r — начать, s — остановить, q — выйти.
    Клавиши устанавливают RECORD_START_EVENT / RECORD_STOP_EVENT,
    чтобы в будущем то же можно было делать из UI.
    """
    global RECORDING_STARTED_AT, RECORDING_STOP_REQUESTED_AT
    global RECORDING_FINISHED_AT, RECORDING_FINISHED_OK
    global RECORDING_ACTIVE

    quit_event = threading.Event()
    proc: Optional[sp.Popen] = None
    is_recording = False

    def keyboard_thread() -> None:
        nonlocal is_recording
        print("=== Синхронная запись с двух камер (ffmpeg) ===")
        print("  r — начать запись (120 fps в файл, v — показ во время записи) | s — остановить")
        print("  v — отображение (отдельно или во время записи) | p — остановить отображение")
        print("  q — выйти\n")
        while True:
            try:
                cmd = input("> ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                quit_event.set()
                break
            if cmd == "q":
                if is_recording:
                    RECORD_STOP_EVENT.set()
                VIEW_STOP_EVENT.set()
                quit_event.set()
                break
            elif cmd == "r":
                RECORD_START_EVENT.set()
            elif cmd == "s":
                RECORD_STOP_EVENT.set()
            elif cmd == "v":
                VIEW_START_EVENT.set()
                if is_recording:
                    print("[Отображение из записи]")
            elif cmd == "p":
                VIEW_STOP_EVENT.set()
            elif cmd:
                print("Команды: r, s, v, p, q.")

    kbd = threading.Thread(target=keyboard_thread, daemon=True)
    kbd.start()

    def view_controller_thread() -> None:
        """Запуск отображения по VIEW_START_EVENT (v), остановка по VIEW_STOP_EVENT (p)."""
        global RECORDING_ACTIVE
        while not quit_event.is_set():
            VIEW_STOP_EVENT.clear()
            if not VIEW_START_EVENT.wait(timeout=0.5):
                continue
            if RECORDING_ACTIVE:
                continue  # при записи отображение через pipe_reader, не запускаем standalone
            VIEW_START_EVENT.clear()
            if quit_event.is_set():
                break
            if not _HAS_CV2:
                print("Отображение недоступно: pip install opencv-python numpy")
                continue
            display_fps_val = kwargs.get("display_fps", DISPLAY_FPS)
            print(f"[Отображение кадров начато] display_fps={display_fps_val}")
            DISPLAY_STOPPED_EVENT.clear()

            width_v = kwargs.get("width", 640)
            height_v = kwargs.get("height", 480)
            placeholder = np.zeros((height_v, width_v, 3), dtype=np.uint8)
            cv2.putText(placeholder, "Connecting...", (width_v // 4, height_v // 2),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            cv2.namedWindow("cam1", cv2.WINDOW_NORMAL)
            cv2.namedWindow("cam2", cv2.WINDOW_NORMAL)
            cv2.imshow("cam1", placeholder)
            cv2.imshow("cam2", placeholder)
            cv2.waitKey(1)

            try:
                frame_interval = 1.0 / display_fps_val
                next_show = time.perf_counter()
                for frame1, frame2 in iter_frames_ffmpeg(
                    camera1, camera2,
                    stop_event=VIEW_STOP_EVENT,
                    width=width_v,
                    height=height_v,
                    fps=kwargs.get("fps", 120),
                    display_fps=display_fps_val,
                ):
                    if quit_event.is_set() or VIEW_STOP_EVENT.is_set():
                        break
                    now = time.perf_counter()
                    if now >= next_show:
                        cv2.imshow("cam1", frame1)
                        cv2.imshow("cam2", frame2)
                        next_show = now + frame_interval
                    key = cv2.waitKey(1) & 0xFF
                    if key in (ord("q"), 27):
                        VIEW_STOP_EVENT.set()
                        break
            except Exception as e:
                print(f"[Ошибка отображения] {e}")
            finally:
                cv2.destroyAllWindows()
                DISPLAY_STOPPED_EVENT.set()
                print("[Отображение кадров остановлено]")

    view_ctrl = threading.Thread(target=view_controller_thread, daemon=True)
    view_ctrl.start()

    while not quit_event.is_set():
        RECORD_START_EVENT.clear()
        RECORD_STOP_EVENT.clear()
        _reset_recording_state()

        if not RECORD_START_EVENT.wait(timeout=0.5):
            if quit_event.is_set():
                break
            continue

        RECORDING_ACTIVE = True  # сразу, чтобы view_controller не запустил standalone
        # Останавливаем отдельное отображение (если было) — комбинированный режим сам даст картинку
        VIEW_STOP_EVENT.set()
        if not DISPLAY_STOPPED_EVENT.wait(timeout=5):
            print("[Запись] Ожидание освобождения камер...")
        time.sleep(1.5)

        display_fps_val = kwargs.get("display_fps", DISPLAY_FPS)
        width_r = kwargs.get("width", 640)
        height_r = kwargs.get("height", 480)

        is_recording = True
        RECORD_START_EVENT.clear()
        RECORDING_STARTED_AT = datetime.now()
        print(f"[Запись начата] {RECORDING_STARTED_AT.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]} (запись 120 fps + отображение {display_fps_val} fps)")

        proc, pipe_frame_size = record_sync_two_cameras_with_display_ffmpeg(
            camera1=camera1,
            camera2=camera2,
            output1=output1,
            output2=output2,
            width=width_r,
            height=height_r,
            fps=kwargs.get("fps", 120),
            display_fps=display_fps_val,
            stop_event=RECORD_STOP_EVENT,
        )

        # Читаем pipe (обязательно, иначе ffmpeg блокируется); отображаем по v/p
        # Окна создаём только при первом показе — иначе пустые окна "зависают"
        latest_frames: Optional[Tuple[np.ndarray, np.ndarray]] = None
        frames_lock = threading.Lock()
        frame_interval = 1.0 / display_fps_val
        next_show = [time.perf_counter()]  # list для изменяемости в closure

        def pipe_reader() -> None:
            try:
                while proc.poll() is None:
                    raw = proc.stdout.read(pipe_frame_size)
                    if len(raw) < pipe_frame_size:
                        break
                    arr = np.frombuffer(raw, dtype=np.uint8).reshape((height_r, width_r * 2, 3)).copy()
                    f1, f2 = arr[:, :width_r, :].copy(), arr[:, width_r:, :].copy()
                    with frames_lock:
                        latest_frames = (f1, f2)
            except Exception:
                pass

        pipe_thread = threading.Thread(target=pipe_reader, daemon=True)
        pipe_thread.start()

        windows_created = False
        # Отображение в главном потоке (cv2 стабильнее из main)
        while not RECORD_STOP_EVENT.wait(timeout=0.05) and not quit_event.is_set():
            if _HAS_CV2 and VIEW_START_EVENT.is_set() and not VIEW_STOP_EVENT.is_set():
                with frames_lock:
                    f = latest_frames
                if f is not None:
                    if not windows_created:
                        cv2.namedWindow("cam1", cv2.WINDOW_NORMAL)
                        cv2.namedWindow("cam2", cv2.WINDOW_NORMAL)
                        windows_created = True
                    now = time.perf_counter()
                    if now >= next_show[0]:
                        cv2.imshow("cam1", f[0])
                        cv2.imshow("cam2", f[1])
                        next_show[0] = now + frame_interval
            if windows_created:
                cv2.waitKey(1)

        if _HAS_CV2 and windows_created:
            cv2.destroyAllWindows()
        pipe_thread.join(timeout=10)  # ждём освобождения pipe, иначе ffmpeg блокируется

        RECORDING_STOP_REQUESTED_AT = datetime.now()
        print(f"[Остановка запрошена] {RECORDING_STOP_REQUESTED_AT.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")

        try:
            proc.wait(timeout=60)  # финализация двух mp4 с faststart может быть долгой
        except sp.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
            RECORDING_FINISHED_OK = False
        else:
            RECORDING_FINISHED_OK = proc.returncode == 0

        RECORDING_FINISHED_AT = datetime.now()
        status = "корректно" if RECORDING_FINISHED_OK else "некорректно"
        print(f"[Запись завершена] {RECORDING_FINISHED_AT.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]} — {status}")

        is_recording = False
        RECORDING_ACTIVE = False
        VIEW_START_EVENT.clear()
        if quit_event.is_set():
            break

    print("Выход.")


if __name__ == "__main__":
    run_console_loop(
        camera1="Miracle 3D Camera",
        camera2="USB 12MP HD Camera",
        output1="cam1.mp4",
        output2="cam2.mp4",
        width=640,
        height=480,
        fps=120,
        display_fps=DISPLAY_FPS,  # 20–30 для низкой задержки
    )
