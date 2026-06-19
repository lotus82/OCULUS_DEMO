"""
Синхронизация и склейка видео с двух камер.
Использует PyAV для чтения кадров с PTS и точной синхронизации по общему таймлайну.
"""

import platform
import subprocess as sp
import threading
import time
from fractions import Fraction
from typing import List, Optional, Tuple
import numpy as np

try:
    import av
    HAS_AV = True
except ImportError:
    HAS_AV = False

# Единая шкала времени — микросекунды
US_PER_SEC = 1_000_000


def _pts_to_us(frame) -> Optional[int]:
    """Приводит PTS кадра к микросекундам (общий таймлайн)."""
    try:
        # frame.time — секунды (pts * time_base)
        t = frame.time
        if t is None:
            return None
        return int(float(t) * US_PER_SEC)
    except (TypeError, ValueError):
        return None


def _load_frames_with_pts(
    path: str, width: int, height: int
) -> List[Tuple[int, np.ndarray]]:
    """
    Загружает все кадры видео с PyAV и возвращает список (pts_us, frame_bgr).
    Кадры масштабируются до width x height.
    """
    result = []
    with av.open(path) as container:
        for frame in container.decode(video=0):
            pts_us = _pts_to_us(frame)
            if pts_us is None:
                continue
            img = frame.reformat(width=width, height=height, format="bgr24")
            arr = np.array(img.to_ndarray())
            result.append((pts_us, arr))
    return result


class SyncVideoMerger:
    """
    Синхронизация двух видео по PTS с общим таймлайном.
    Использует PyAV: frame.pts и time_base для приведения к микросекундам.
    Сохраняется только пересечение: начало — по позднему видео, конец — по первому завершению.
    """

    def __init__(
        self,
        video1_path: str,
        video2_path: str,
        output_path: str,
        width: int = 640,
        height: int = 480,
        fps: int = 120,
        sync_threshold_us: int = 7000,
        ts1_path: Optional[str] = None,
        ts2_path: Optional[str] = None,
    ):
        """
        video1_path, video2_path: пути к видео
        output_path: выходной файл
        width, height: разрешение каждого кадра
        fps: частота выходного видео
        sync_threshold_us: макс. расхождение при сопоставлении (мкс). 7000 ≈ 7 мс.
        ts1_path, ts2_path: не используются при PTS-режиме (оставлены для совместимости)
        """
        if not HAS_AV:
            raise ImportError("PyAV требуется: pip install av")

        self.video1_path = video1_path
        self.video2_path = video2_path
        self.output_path = output_path
        self.width = width
        self.height = height
        self.fps = fps
        self.sync_threshold_us = sync_threshold_us
        self.frame_interval_us = US_PER_SEC // fps
        self.out_width = width * 2

    def _compute_intersection(
        self,
        frames1: List[Tuple[int, np.ndarray]],
        frames2: List[Tuple[int, np.ndarray]],
    ) -> Tuple[int, int]:
        """
        Пересечение таймлайнов: начало — по позднему видео, конец — по первому завершению.
        Возвращает (t_start_us, t_end_us).
        """
        if not frames1 or not frames2:
            return 0, 0

        t1_start = frames1[0][0]
        t1_end = frames1[-1][0]
        t2_start = frames2[0][0]
        t2_end = frames2[-1][0]

        t_start = max(t1_start, t2_start)
        t_end = min(t1_end, t2_end)

        if t_start >= t_end:
            t_end = t_start

        return t_start, t_end

    def _find_closest_frame(
        self,
        frames: List[Tuple[int, np.ndarray]],
        target_us: int,
    ) -> Optional[np.ndarray]:
        """Поиск кадра с PTS, ближайшим к target_us в пределах sync_threshold_us."""
        if not frames:
            return None

        best_idx = None
        best_diff = self.sync_threshold_us + 1

        for i, (pts_us, arr) in enumerate(frames):
            diff = abs(pts_us - target_us)
            if diff <= self.sync_threshold_us and diff < best_diff:
                best_diff = diff
                best_idx = i

        if best_idx is not None:
            return frames[best_idx][1].copy()
        return None

    def run(self) -> None:
        """Основной цикл: загрузка, пересечение, синхронизация, запись."""
        print("Загрузка видео 1...")
        frames1 = _load_frames_with_pts(self.video1_path, self.width, self.height)
        print(f"  Video 1: {len(frames1)} кадров")

        print("Загрузка видео 2...")
        frames2 = _load_frames_with_pts(self.video2_path, self.width, self.height)
        print(f"  Video 2: {len(frames2)} кадров")

        if not frames1 or not frames2:
            print("Ошибка: в одном из видео нет кадров")
            return

        t_start, t_end = self._compute_intersection(frames1, frames2)
        print(f"Пересечение: {t_start / US_PER_SEC:.3f} — {t_end / US_PER_SEC:.3f} с")

        if t_start >= t_end:
            print("Ошибка: нет пересечения видеопотоков")
            return

        # Запускаем writer (ffmpeg)
        cmd_write = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{self.out_width}x{self.height}",
            "-pix_fmt", "bgr24", "-r", str(self.fps),
            "-i", "-",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-tune", "zerolatency", "-movflags", "+faststart",
            self.output_path,
        ]
        proc = sp.Popen(cmd_write, stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL)

        frames_written = 0
        t = t_start

        while t <= t_end:
            f1 = self._find_closest_frame(frames1, t)
            f2 = self._find_closest_frame(frames2, t)

            if f1 is not None and f2 is not None:
                combined = np.hstack((f1, f2))
                proc.stdin.write(combined.tobytes())
                frames_written += 1

            t += self.frame_interval_us

            if frames_written > 0 and frames_written % 500 == 0:
                print(f"Записано {frames_written} кадров")

        try:
            proc.stdin.close()
            proc.wait(timeout=10)
        except Exception:
            proc.terminate()
            proc.wait(timeout=2)

        print(f"Готово. Записано {frames_written} кадров в {self.output_path}")


def record_camera_with_timestamps(
    camera_name: str,
    output_video: str,
    output_timestamps: str,
    width: int = 640,
    height: int = 480,
    fps: int = 120,
    stop_event: Optional[threading.Event] = None,
) -> None:
    """
    Записывает видео с камеры через PyAV и сохраняет PTS-метки кадров.
    stop_event: при set() запись останавливается gracefully (корректное закрытие MP4).
    """
    if not HAS_AV:
        raise ImportError("PyAV требуется: pip install av")

    if platform.system() != "Windows":
        raise RuntimeError("record_camera_with_timestamps (PyAV) поддерживает только Windows (dshow)")

    device = camera_name if camera_name.startswith("video=") else f"video={camera_name}"
    options = {
        "video_size": f"{width}x{height}",
        "framerate": str(fps),
    }

    container = None
    output = None

    try:
        container = av.open(device, format="dshow", options=options)
        video_stream = container.streams.video[0]
        try:
            video_stream.framerate = fps
        except (AttributeError, TypeError):
            pass

        # Выходной контейнер (faststart — moov в начале для быстрого старта воспроизведения)
        output = av.open(output_video, "w", options={"movflags": "faststart"})
        out_stream = output.add_stream("libx264", rate=fps)
        out_stream.width = width
        out_stream.height = height
        out_stream.pix_fmt = "yuv420p"
        out_stream.time_base = Fraction(1, fps)
        out_stream.options = {"preset": "ultrafast", "tune": "zerolatency"}

        frame_count = 0
        with open(output_timestamps, "w", encoding="utf-8") as ts_file:
            ts_file.write("# frame_index pts_seconds time_base_num time_base_den\n")
            for packet in container.demux(video_stream):
                if stop_event and stop_event.is_set():
                    break
                for frame in packet.decode():
                    tb = video_stream.time_base
                    pts_seconds = (
                        float(frame.pts * tb) if frame.pts is not None and tb else 0.0
                    )
                    tb_num = getattr(tb, "numerator", 1)
                    tb_den = getattr(tb, "denominator", 1)
                    ts_file.write(
                        f"{frame_count} {pts_seconds:.6f} {tb_num} {tb_den}\n"
                    )
                    ts_file.flush()

                    arr = frame.to_ndarray(format="bgr24")
                    out_frame = av.VideoFrame.from_ndarray(arr, format="bgr24")
                    out_frame.pts = frame_count
                    out_frame.time_base = Fraction(1, fps)

                    for pkt in out_stream.encode(out_frame):
                        output.mux(pkt)

                    frame_count += 1
                    if frame_count % 100 == 0:
                        print(f"Камера {camera_name}: {frame_count} кадров")
                    if stop_event and stop_event.is_set():
                        break
                if stop_event and stop_event.is_set():
                    break

    except KeyboardInterrupt:
        print(f"\nОстановлено. Камера {camera_name}.")
    except Exception as e:
        print(f"Ошибка: {e}")

    finally:
        # Обязательная финализация — без неё MP4 не воспроизводится
        if output is not None:
            try:
                for pkt in out_stream.encode(None):
                    output.mux(pkt)
                output.close()
            except Exception as e:
                print(f"Ошибка при закрытии видео: {e}")
        if container is not None:
            try:
                container.close()
            except Exception:
                pass


def record_camera_with_timestamps_(
    camera_name: str,
    output_video: str,
    output_timestamps: str,
    width: int = 640,
    height: int = 480,
    fps: int = 120,
) -> None:
    """
    [Устаревшая] Запись через FFmpeg subprocess. Метки — time.perf_counter().
    Для PTS-меток используйте record_camera_with_timestamps (PyAV).
    camera_name: имя устройства (например, "Miracle 3D Camera")
    output_video: имя выходного видеофайла (например, "cam1.mp4")
    output_timestamps: имя текстового файла для меток (например, "cam1_timestamps.txt")
    """
    cmd_read = [
        "ffmpeg",
        "-f", "dshow",
        "-video_size", f"{width}x{height}",
        "-framerate", str(fps),
        "-i", f"video={camera_name}",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
    ]
    cmd_encode = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-video_size", f"{width}x{height}",
        "-pix_fmt", "bgr24", "-framerate", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "ultrafast",
        "-tune", "zerolatency", "-movflags", "+faststart",
        output_video,
    ]

    reader = sp.Popen(cmd_read, stdout=sp.PIPE, stderr=sp.DEVNULL, bufsize=2**20)
    writer = sp.Popen(cmd_encode, stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL)

    frame_size = width * height * 3
    frame_count = 0

    with open(output_timestamps, "w", encoding="utf-8") as f:
        f.write("# frame_index timestamp_seconds\n")
        try:
            while True:
                raw_frame = reader.stdout.read(frame_size)
                if len(raw_frame) != frame_size:
                    break
                ts = time.perf_counter()
                f.write(f"{frame_count} {ts}\n")
                f.flush()
                writer.stdin.write(raw_frame)
                frame_count += 1
                if frame_count % 100 == 0:
                    print(f"Камера {camera_name}: {frame_count} кадров")
        except Exception as e:
            print(f"Ошибка: {e}")
        finally:
            reader.terminate()
            writer.stdin.close()
            writer.terminate()


def main() -> None:
    """Консольное управление: r — начать запись, s — остановить, q — выйти."""
    stop_event = threading.Event()
    cam1_thread: Optional[threading.Thread] = None
    cam2_thread: Optional[threading.Thread] = None
    is_recording = False

    cam1_name = "Miracle 3D Camera"
    cam2_name = "USB 12MP HD Camera"

    print(
        "=== Запись с двух камер ===\n"
        "  r — начать запись\n"
        "  s — остановить запись\n"
        "  q — выйти\n"
    )

    while True:
        try:
            cmd = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break

        if cmd == "q":
            if is_recording:
                stop_event.set()
                cam1_thread.join(timeout=10)
                cam2_thread.join(timeout=10)
                print("Запись остановлена.")
            print("Выход.")
            break

        elif cmd == "r":
            if is_recording:
                print("Запись уже идёт. 's' — остановить.")
                continue
            stop_event.clear()
            cam1_thread = threading.Thread(
                target=record_camera_with_timestamps,
                args=(cam1_name, "cam1.mp4", "cam1_timestamps.txt"),
                kwargs={"width": 640, "height": 480, "fps": 120, "stop_event": stop_event},
            )
            cam2_thread = threading.Thread(
                target=record_camera_with_timestamps,
                args=(cam2_name, "cam2.mp4", "cam2_timestamps.txt"),
                kwargs={"width": 640, "height": 480, "fps": 120, "stop_event": stop_event},
            )
            cam1_thread.start()
            cam2_thread.start()
            is_recording = True
            print("Запись запущена. 's' — остановить.")

        elif cmd == "s":
            if not is_recording:
                print("Запись не запущена. 'r' — начать.")
                continue
            stop_event.set()
            cam1_thread.join(timeout=10)
            cam2_thread.join(timeout=10)
            is_recording = False
            print("Запись остановлена. Файлы: cam1.mp4, cam2.mp4")

        elif cmd:
            print("Команды: r, s, q.")


def post_process() -> None:
    """Синхронизация по PTS (PyAV). Файлы ts1/ts2 не используются."""
    merger = SyncVideoMerger(
        video1_path="cam1.mp4",
        video2_path="cam2.mp4",
        output_path="synced_combined.mp4",
        width=640,
        height=480,
        fps=120,
        sync_threshold_us=7000,  # 7 мс
    )
    merger.run()


if __name__ == "__main__":
    #main()

    #post_process()

    merger = SyncVideoMerger(
        video1_path="cam1.mp4",
        video2_path="cam2.mp4",
        output_path="synced_combined.mp4",
        width=640, height=480, fps=120,
        sync_threshold_us=1000,
    )
    merger.run()
    ''''''