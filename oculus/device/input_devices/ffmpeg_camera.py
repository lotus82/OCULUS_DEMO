"""
Модуль записи видео с камеры через FFmpeg (Windows dshow, Linux v4l2).
Поддерживает параллельный просмотр видеопотока во время записи без влияния на качество.
"""

import subprocess as sp
import queue
import cv2
import numpy as np
import sys
import platform
import threading
import time
from typing import Optional

# Параметры по умолчанию
DEFAULT_VIDEO_DEVICE_WIN = "Miracle 3D Camera"
DEFAULT_VIDEO_DEVICE_WIN_2 = "Miracle 3D Camera #2"  # вторая камера той же модели
DEFAULT_VIDEO_DEVICE_LINUX = "/dev/video0"
DEFAULT_VIDEO_DEVICE_LINUX_2 = "/dev/video1"
DEFAULT_WIDTH = 640
DEFAULT_HEIGHT = 480
DEFAULT_FPS = 120
DEFAULT_BITRATE = "20M"
# Минимальный rtbufsize для FFmpeg — лучше sync (реал-тайм), но может давать потери при высоком FPS
DEFAULT_RTBUFSIZE_DUAL = "1M"


def _get_platform_config():
    """Возвращает конфигурацию для текущей платформы."""
    if platform.system() == "Windows":
        return {
            "input_format": "dshow",
            "video_input": f"video={DEFAULT_VIDEO_DEVICE_WIN}",
            "codec": "libx264",
            "preset": "ultrafast",
            "extra_args": ["-tune", "zerolatency"],
        }
    elif platform.system() == "Linux":
        return {
            "input_format": "v4l2",
            "video_input": DEFAULT_VIDEO_DEVICE_LINUX,
            "codec": "libx264",
            "preset": "ultrafast",
            "extra_args": ["-tune", "zerolatency"],
        }
    else:
        raise RuntimeError(f"Неподдерживаемая ОС: {platform.system()}")


def record_via_ffmpeg(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    video_device: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
) -> None:
    """
    Запись видео с камеры через FFmpeg (без предпросмотра).
    Для Windows: dshow, libx264.
    """
    cfg = _get_platform_config()
    vid_in = video_device or cfg["video_input"]
    if platform.system() == "Windows" and vid_in and not vid_in.startswith("video="):
        vid_in = f"video={vid_in}"

    command = [
        "ffmpeg", "-y",
        "-f", cfg["input_format"],
        "-video_size", f"{width}x{height}",
        "-framerate", str(fps),
        "-i", vid_in,
        "-c:v", cfg["codec"],
        "-b:v", bitrate,
        "-preset", cfg["preset"],
        "-movflags", "+faststart",
    ] + cfg["extra_args"] + [
        "-f", "mp4",
        output_file,
    ]

    print(f"Запуск: {' '.join(command)}")
    try:
        process = sp.Popen(command)
        process.wait()
    except KeyboardInterrupt:
        print("Запись остановлена пользователем.")
        process.terminate()
        process.wait()
    except Exception as e:
        print(f"Ошибка при записи: {e}")


def record_with_preview(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    video_device: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
    window_name: str = "FFmpeg Camera Preview",
) -> None:
    """
    Запись видео с камеры через FFmpeg с параллельным отображением потока.
    Поток раздваивается (split): одна ветвь идёт в файл в полном качестве,
    другая — в pipe для отображения. Запись не зависит от скорости отрисовки.
    """
    cfg = _get_platform_config()
    vid_in = video_device or cfg["video_input"]
    if platform.system() == "Windows" and vid_in and not vid_in.startswith("video="):
        vid_in = f"video={vid_in}"

    # filter_complex: decode -> bgr24 -> split на запись и на превью
    # [a] — в файл (h264), [b] — rawvideo в pipe
    filter_complex = "[0:v]format=bgr24,split=2[a][b]"

    # Первый выход: запись в файл (без дополнительной обработки формата)
    # Второй выход: raw BGR24 в stdout для OpenCV
    file_args = [
        "-map", "[a]",
        "-c:v", cfg["codec"],
        "-b:v", bitrate,
        "-preset", cfg["preset"],
        "-movflags", "+faststart",
    ] + cfg["extra_args"] + [
        "-f", "mp4",
        output_file,
    ]
    pipe_args = [
        "-map", "[b]",
        "-f", "rawvideo",
        "-pix_fmt", "bgr24",
        "-an",
        "pipe:1",
    ]

    command = [
        "ffmpeg", "-y",
        "-f", cfg["input_format"],
        "-video_size", f"{width}x{height}",
        "-framerate", str(fps),
        "-i", vid_in,
        "-filter_complex", filter_complex,
    ] + file_args + pipe_args

    print(f"Запуск с превью: {' '.join(command)}")
    frame_size = width * height * 3
    latest_frame: Optional[np.ndarray] = None
    frame_lock = threading.Lock()
    stop_requested = threading.Event()
    reader_error: Optional[Exception] = None

    def read_frames():
        nonlocal latest_frame, reader_error
        process = None
        try:
            process = sp.Popen(
                command,
                stdout=sp.PIPE,
                stderr=sp.DEVNULL,
                bufsize=frame_size * 2,
            )
            while not stop_requested.is_set() and process.poll() is None:
                data = process.stdout.read(frame_size)
                if len(data) < frame_size:
                    break
                arr = np.frombuffer(data, dtype=np.uint8)
                frame = arr.reshape((height, width, 3)).copy()
                with frame_lock:
                    latest_frame = frame
        except Exception as e:
            reader_error = e
        finally:
            if process is not None:
                # Закрытие pipe подаёт FFmpeg сигнал к graceful shutdown и финализации MP4
                try:
                    process.stdout.close()
                except Exception:
                    pass
                if process.poll() is None:
                    process.wait(timeout=3)
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except sp.TimeoutExpired:
                        process.kill()

    reader = threading.Thread(target=read_frames, daemon=True)
    reader.start()

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    print("Запись идёт. Нажмите 'q' или ESC в окне для остановки.")

    try:
        while True:
            with frame_lock:
                frame = latest_frame
            if frame is not None:
                cv2.imshow(window_name, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):  # q или ESC
                break
    finally:
        stop_requested.set()
        cv2.destroyAllWindows()
        reader.join(timeout=3)
        if reader_error:
            print(f"Ошибка чтения потока: {reader_error}")


def _format_video_input(device: str, is_windows: bool) -> str:
    """Форматирует устройство для FFmpeg: Windows — video=X, Linux — как есть."""
    if is_windows and device and not device.startswith("video="):
        return f"video={device}"
    return device


def record_dual_cameras(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    video_device_1: Optional[str] = None,
    video_device_2: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
    rtbufsize: str = DEFAULT_RTBUFSIZE_DUAL,
) -> None:
    """
    Запись с двух камер в один файл (склейка по горизонтали).
    FFmpeg синхронизирует кадры: hstack объединяет пары кадров,
    полученных одновременно с обоих входов.
    """
    cfg = _get_platform_config()
    is_win = platform.system() == "Windows"
    dev1 = video_device_1 or (DEFAULT_VIDEO_DEVICE_WIN if is_win else DEFAULT_VIDEO_DEVICE_LINUX)
    dev2 = video_device_2 or (DEFAULT_VIDEO_DEVICE_WIN_2 if is_win else DEFAULT_VIDEO_DEVICE_LINUX_2)
    vid1 = _format_video_input(dev1, is_win)
    vid2 = _format_video_input(dev2, is_win)

    if is_win:
        # dshow: -f и параметры для каждого входа, rtbufsize для синхронизации
        input1 = ["-rtbufsize", rtbufsize, "-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid1]
        input2 = ["-rtbufsize", rtbufsize, "-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid2]
    else:
        input1 = ["-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid1]
        input2 = ["-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid2]

    # setpts=PTS-STARTPTS — выравнивание таймстемпов для синхронизации; scale, hstack
    filter_complex = (
        f"[0:v]setpts=PTS-STARTPTS,scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];"
        f"[1:v]setpts=PTS-STARTPTS,scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];"
        "[v0][v1]hstack=inputs=2[v]"
    )

    command = (
        ["ffmpeg", "-y"] + input1 + input2 +
        ["-filter_complex", filter_complex, "-map", "[v]",
         "-c:v", cfg["codec"], "-b:v", bitrate,
         "-preset", cfg["preset"], "-movflags", "+faststart"]
        + cfg["extra_args"] + ["-f", "mp4", output_file]
    )

    print(f"Запуск (2 камеры): {' '.join(command)}")
    try:
        process = sp.Popen(command)
        process.wait()
    except KeyboardInterrupt:
        print("Запись остановлена пользователем.")
        process.terminate()
        process.wait()
    except Exception as e:
        print(f"Ошибка при записи: {e}")


def record_dual_cameras_with_preview(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    video_device_1: Optional[str] = None,
    video_device_2: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
    rtbufsize: str = DEFAULT_RTBUFSIZE_DUAL,
    window_name: str = "FFmpeg Dual Camera Preview",
) -> None:
    """
    Запись с двух камер в один файл (склейка по горизонтали) с превью.
    Синхронизация кадров: FFmpeg hstack объединяет пары кадров с обоих входов.
    Размер превью: 2*width x height.
    """
    cfg = _get_platform_config()
    is_win = platform.system() == "Windows"
    dev1 = video_device_1 or (DEFAULT_VIDEO_DEVICE_WIN if is_win else DEFAULT_VIDEO_DEVICE_LINUX)
    dev2 = video_device_2 or (DEFAULT_VIDEO_DEVICE_WIN_2 if is_win else DEFAULT_VIDEO_DEVICE_LINUX_2)
    vid1 = _format_video_input(dev1, is_win)
    vid2 = _format_video_input(dev2, is_win)

    if is_win:
        input1 = ["-rtbufsize", rtbufsize, "-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid1]
        input2 = ["-rtbufsize", rtbufsize, "-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid2]
    else:
        input1 = ["-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid1]
        input2 = ["-f", cfg["input_format"], "-video_size", f"{width}x{height}",
                  "-framerate", str(fps), "-i", vid2]

    # setpts для выравнивания таймстемпов; scale -> pad -> hstack -> bgr24 -> split
    filter_complex = (
        f"[0:v]setpts=PTS-STARTPTS,scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];"
        f"[1:v]setpts=PTS-STARTPTS,scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];"
        "[v0][v1]hstack=inputs=2[stacked];[stacked]format=bgr24,split=2[a][b]"
    )

    out_width = width * 2
    file_args = [
        "-map", "[a]", "-c:v", cfg["codec"], "-b:v", bitrate,
        "-preset", cfg["preset"], "-movflags", "+faststart",
    ] + cfg["extra_args"] + ["-f", "mp4", output_file]
    pipe_args = ["-map", "[b]", "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "pipe:1"]

    command = (
        ["ffmpeg", "-y"] + input1 + input2 +
        ["-filter_complex", filter_complex] + file_args + pipe_args
    )

    print(f"Запуск с превью (2 камеры): {' '.join(command)}")
    frame_size = out_width * height * 3
    latest_frame: Optional[np.ndarray] = None
    frame_lock = threading.Lock()
    stop_requested = threading.Event()
    reader_error: Optional[Exception] = None

    def read_frames():
        nonlocal latest_frame, reader_error
        process = None
        try:
            process = sp.Popen(
                command,
                stdout=sp.PIPE,
                stderr=sp.DEVNULL,
                bufsize=frame_size * 2,
            )
            while not stop_requested.is_set() and process.poll() is None:
                data = process.stdout.read(frame_size)
                if len(data) < frame_size:
                    break
                arr = np.frombuffer(data, dtype=np.uint8)
                frame = arr.reshape((height, out_width, 3)).copy()
                with frame_lock:
                    latest_frame = frame
        except Exception as e:
            reader_error = e
        finally:
            if process is not None:
                try:
                    process.stdout.close()
                except Exception:
                    pass
                if process.poll() is None:
                    process.wait(timeout=3)
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except sp.TimeoutExpired:
                        process.kill()

    reader = threading.Thread(target=read_frames, daemon=True)
    reader.start()

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    print("Запись с 2 камер идёт. Нажмите 'q' или ESC для остановки.")

    try:
        while True:
            with frame_lock:
                frame = latest_frame
            if frame is not None:
                cv2.imshow(window_name, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
    finally:
        stop_requested.set()
        cv2.destroyAllWindows()
        reader.join(timeout=3)
        if reader_error:
            print(f"Ошибка чтения потока: {reader_error}")


def record_dual_cameras_synced_with_preview(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    camera_index_1: int = 0,
    camera_index_2: int = 1,
    video_device_1: Optional[str] = None,
    video_device_2: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
    window_name: str = "FFmpeg Dual Camera (Synced)",
) -> None:
    """
    Запись с двух камер с ПОЛНОЙ программной синхронизацией кадров.
    Оба кадра читаются одновременно по общему сигналу (threading.Barrier),
    затем склеиваются и записываются. Не зависит от буферов FFmpeg.
    Для Windows: camera_index_1/2 (0, 1 — типичный порядок). Для Linux: video_device_1/2.
    """
    cfg = _get_platform_config()
    is_win = platform.system() == "Windows"
    cap_backend = cv2.CAP_DSHOW if is_win else cv2.CAP_V4L2

    def open_cap(idx_or_path, backend):
        if is_win:
            cap = cv2.VideoCapture(int(idx_or_path), backend)
        else:
            cap = cv2.VideoCapture(idx_or_path, backend)
        if not cap.isOpened():
            raise RuntimeError(f"Не удалось открыть камеру: {idx_or_path}")
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        cap.set(cv2.CAP_PROP_FPS, fps)
        buf_size = getattr(cv2, "CAP_PROP_BUFFER_SIZE", None)
        if buf_size is not None:
            cap.set(buf_size, 1)  # минимальный буфер — свежие кадры (OpenCV 4.5.4+)
        return cap

    dev1 = camera_index_1 if is_win else (video_device_1 or DEFAULT_VIDEO_DEVICE_LINUX)
    dev2 = camera_index_2 if is_win else (video_device_2 or DEFAULT_VIDEO_DEVICE_LINUX_2)

    cap1 = open_cap(dev1, cap_backend)
    cap2 = open_cap(dev2, cap_backend)

    out_width = width * 2
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{out_width}x{height}", "-pix_fmt", "bgr24", "-r", str(fps),
        "-i", "-",
        "-c:v", cfg["codec"], "-b:v", bitrate,
        "-preset", cfg["preset"], "-movflags", "+faststart",
    ] + cfg["extra_args"] + ["-f", "mp4", output_file]

    proc = sp.Popen(ffmpeg_cmd, stdin=sp.PIPE, stderr=sp.DEVNULL)

    # Синхронный захват: capture_event отпускает оба потока, done1/done2 — готовность
    capture_event = threading.Event()
    done1 = threading.Event()
    done2 = threading.Event()
    frame1_ref: list = [None]
    frame2_ref: list = [None]
    stop_flag = threading.Event()
    exc_ref: list = [None]

    def capture_loop(cap, result_ref, done_ev):
        try:
            while not stop_flag.is_set():
                capture_event.wait()
                if stop_flag.is_set():
                    break
                capture_event.clear()
                ret, frame = cap.read()
                if ret and frame is not None:
                    f = cv2.resize(frame, (width, height))
                    result_ref[0] = f
                else:
                    result_ref[0] = None
                done_ev.set()
        except Exception as e:
            exc_ref[0] = e
            done_ev.set()

    t1 = threading.Thread(target=capture_loop, args=(cap1, frame1_ref, done1), daemon=True)
    t2 = threading.Thread(target=capture_loop, args=(cap2, frame2_ref, done2), daemon=True)
    t1.start()
    t2.start()

    frame_interval = 1.0 / fps
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    print("Синхронная запись с 2 камер. Нажмите 'q' или ESC для остановки.")

    # Жёсткое ограничение: один кадр раз в frame_interval, иначе FFmpeg получит >120 fps
    last_write_ts = time.perf_counter()
    try:
        while True:
            now = time.perf_counter()
            elapsed = now - last_write_ts
            if elapsed < frame_interval:
                time.sleep(frame_interval - elapsed)

            capture_event.set()
            done1.wait()
            done2.wait()
            done1.clear()
            done2.clear()

            if exc_ref[0]:
                raise exc_ref[0]

            f1, f2 = frame1_ref[0], frame2_ref[0]
            if f1 is not None and f2 is not None:
                stacked = np.hstack((f1, f2))
                proc.stdin.write(stacked.tobytes())
                last_write_ts = time.perf_counter()
                cv2.imshow(window_name, stacked)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
    finally:
        stop_flag.set()
        capture_event.set()
        t1.join(timeout=1)
        t2.join(timeout=1)
        cap1.release()
        cap2.release()
        try:
            proc.stdin.close()
            proc.wait(timeout=3)
        except Exception:
            proc.terminate()
            proc.wait(timeout=2)
        cv2.destroyAllWindows()


def record_dual_cameras_ffmpeg_synced_with_preview(
    output_file: str,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fps: int = DEFAULT_FPS,
    video_device_1: Optional[str] = None,
    video_device_2: Optional[str] = None,
    bitrate: str = DEFAULT_BITRATE,
    window_name: str = "FFmpeg Dual (Queue Sync)",
) -> None:
    """
    Синхронизация через очереди: два процесса FFmpeg захватывают свои камеры,
    главный поток читает кадры с временными метками, синхронизатор ждёт по одному
    кадру с каждой камеры и склеивает в пакет. Не теряет кадры в отличие от OpenCV-режима.
    """
    cfg = _get_platform_config()
    is_win = platform.system() == "Windows"
    dev1 = video_device_1 or (DEFAULT_VIDEO_DEVICE_WIN if is_win else DEFAULT_VIDEO_DEVICE_LINUX)
    dev2 = video_device_2 or (DEFAULT_VIDEO_DEVICE_WIN_2 if is_win else DEFAULT_VIDEO_DEVICE_LINUX_2)
    vid1 = dev1 if dev1.startswith("video=") or not is_win else f"video={dev1}"
    vid2 = dev2 if dev2.startswith("video=") or not is_win else f"video={dev2}"

    def build_capture_cmd(vid_in: str) -> list:
        if is_win:
            return [
                "ffmpeg", "-f", "dshow",
                "-video_size", f"{width}x{height}", "-framerate", str(fps),
                "-i", vid_in,
                "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "pipe:1",
            ]
        return [
            "ffmpeg", "-f", "v4l2",
            "-video_size", f"{width}x{height}", "-framerate", str(fps),
            "-i", vid_in,
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-an", "pipe:1",
        ]

    proc1 = sp.Popen(build_capture_cmd(vid1), stdout=sp.PIPE, stderr=sp.DEVNULL)
    proc2 = sp.Popen(build_capture_cmd(vid2), stdout=sp.PIPE, stderr=sp.DEVNULL)

    frame_size = width * height * 3
    q1: queue.Queue = queue.Queue()
    q2: queue.Queue = queue.Queue()
    stop_flag = threading.Event()

    def reader(proc: sp.Popen, q: queue.Queue) -> None:
        try:
            while not stop_flag.is_set() and proc.poll() is None:
                data = proc.stdout.read(frame_size)
                if len(data) < frame_size:
                    break
                ts = time.perf_counter()
                arr = np.frombuffer(data, dtype=np.uint8).reshape((height, width, 3)).copy()
                q.put((ts, arr))
        except Exception:
            pass
        finally:
            q.put(None)  # sentinel

    t1 = threading.Thread(target=reader, args=(proc1, q1), daemon=True)
    t2 = threading.Thread(target=reader, args=(proc2, q2), daemon=True)
    t1.start()
    t2.start()

    out_width = width * 2
    ffmpeg_write = sp.Popen([
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{out_width}x{height}", "-pix_fmt", "bgr24", "-r", str(fps),
        "-i", "-",
        "-c:v", cfg["codec"], "-b:v", bitrate,
        "-preset", cfg["preset"], "-movflags", "+faststart",
    ] + cfg["extra_args"] + ["-f", "mp4", output_file],
        stdin=sp.PIPE, stderr=sp.DEVNULL,
    )

    frame_interval = 1.0 / fps
    last_write_ts = time.perf_counter()
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    print("Синхронизация через очереди (2 FFmpeg). Нажмите 'q' или ESC.")

    try:
        while True:
            # Синхронизатор: ждём по одному кадру с каждой камеры
            v1 = q1.get()
            v2 = q2.get()
            if v1 is None or v2 is None:
                break

            _ts1, f1 = v1
            _ts2, f2 = v2

            now = time.perf_counter()
            if now - last_write_ts < frame_interval:
                time.sleep(frame_interval - (now - last_write_ts))

            stacked = np.hstack((f1, f2))
            ffmpeg_write.stdin.write(stacked.tobytes())
            last_write_ts = time.perf_counter()
            cv2.imshow(window_name, stacked)

            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
    finally:
        stop_flag.set()
        try:
            proc1.terminate()
            proc2.terminate()
            proc1.wait(timeout=2)
            proc2.wait(timeout=2)
        except Exception:
            proc1.kill()
            proc2.kill()
        try:
            ffmpeg_write.stdin.close()
            ffmpeg_write.wait(timeout=3)
        except Exception:
            ffmpeg_write.terminate()
            ffmpeg_write.wait(timeout=2)
        cv2.destroyAllWindows()


def list_dshow_cameras() -> None:
    """Выводит список камер DirectShow (Windows). Порядок может соответствовать индексам OpenCV."""
    if platform.system() != "Windows":
        print("Только для Windows. На Linux используйте: v4l2-ctl --list-devices")
        return
    try:
        result = sp.run(
            ["ffmpeg", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except FileNotFoundError:
        print("ffmpeg не найден")
        return
    for line in result.stderr.splitlines():
        if '"' in line:  # имена устройств в кавычках
            print(line.strip())


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="FFmpeg запись с камеры")
    p.add_argument("-o", "--output", default="test_recording_ffmpeg.mp4", help="Выходной файл")
    p.add_argument("-p", "--preview", action="store_true", help="Показывать превью во время записи")
    p.add_argument("-d", "--dual", action="store_true", help="Две камеры (склейка по горизонтали)")
    p.add_argument("-s", "--synced", action="store_true",
                   help="Синхронизация OpenCV (--dual). Использует --idx1/--idx2 на Windows.")
    p.add_argument("--ffmpeg-sync", action="store_true",
                   help="Синхронизация через очереди (2 FFmpeg, --dual). Не теряет кадры.")
    p.add_argument("--cam1", default=None, help="Камера 1 (dshow: имя, v4l2: путь)")
    p.add_argument("--cam2", default=None, help="Камера 2 (для режима --dual)")
    p.add_argument("--idx1", type=int, default=0, help="Индекс камеры 1 для --synced (Windows)")
    p.add_argument("--idx2", type=int, default=1, help="Индекс камеры 2 для --synced (Windows)")
    p.add_argument("-l", "--list-cameras", action="store_true", help="Список камер (Windows)")
    p.add_argument("-w", "--width", type=int, default=DEFAULT_WIDTH)
    p.add_argument("-H", "--height", type=int, default=DEFAULT_HEIGHT)
    p.add_argument("-f", "--fps", type=int, default=DEFAULT_FPS)
    args = p.parse_args()

    record_dual_cameras_ffmpeg_synced_with_preview(
        "output.mp4",
        width=640, height=480, fps=120,
        video_device_1="Miracle 3D Camera",
        video_device_2="USB 12MP HD Camera",
    )


    '''
    if args.ffmpeg_sync:
        args.dual = True

    if args.list_cameras:
        list_dshow_cameras()
    elif args.dual:
        if args.ffmpeg_sync:
            record_dual_cameras_ffmpeg_synced_with_preview(
                args.output, args.width, args.height, args.fps,
                video_device_1=args.cam1, video_device_2=args.cam2,
            )
        elif args.synced:
            record_dual_cameras_synced_with_preview(
                args.output, args.width, args.height, args.fps,
                camera_index_1=args.idx1, camera_index_2=args.idx2,
                video_device_1=args.cam1, video_device_2=args.cam2,
            )
        elif args.preview:
            record_dual_cameras_with_preview(
                args.output, args.width, args.height, args.fps,
                video_device_1=args.cam1, video_device_2=args.cam2,
            )
        else:
            record_dual_cameras(
                args.output, args.width, args.height, args.fps,
                video_device_1=args.cam1, video_device_2=args.cam2,
            )
    else:
        if args.preview:
            record_with_preview(args.output, args.width, args.height, args.fps, video_device=args.cam1)
        else:
            record_via_ffmpeg(args.output, args.width, args.height, args.fps, video_device=args.cam1)
    
    '''