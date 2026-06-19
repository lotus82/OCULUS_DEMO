#!/usr/bin/env python3
import gi
gi.require_version('Gst', '1.0')
gi.require_version('GLib', '2.0')
from gi.repository import Gst, GLib
import numpy as np
import threading
import time
from datetime import datetime
import os
import textwrap
import queue

Gst.init(None)


class CameraRecorder:
    def __init__(self, width=800, height=600, fps=120, device='/dev/video0'):
        self.width = width
        self.height = height
        self.fps = fps
        self.device = device
        self.recording = False
        self.pipeline = None
        self.loop = None
        self.thread = None

        self.frame_queue = queue.Queue(maxsize=2)      # для возможной обработки
        self.current_record_filename = None
        self.running = True

        os.environ['GST_RGA_FORCE'] = '1'              # аппаратное ускорение конвертации
        self.build_pipeline()

    def build_pipeline(self):
        encoder_chain = self._get_encoder_pipeline()
        pipeline_desc = textwrap.dedent(f"""\
                v4l2src device={self.device} io-mode=4 !
                image/jpeg, width={self.width}, height={self.height}, framerate={self.fps}/1 !
                jpegparse ! mppjpegdec !
                videoconvert n-threads=4 !
                tee name=t

                # Ветка для получения кадров в Python (appsink)
                t. ! queue leaky=downstream max-size-buffers=1 !
                    videoconvert n-threads=2 !
                    video/x-raw, format=BGR !
                    appsink name=display_sink emit-signals=true drop=true max-buffers=1 sync=false

                # Ветка для записи в файл с valve
                t. ! queue name=record_queue leaky=downstream max-size-buffers=1 !
                    valve name=record_valve drop=true !
                    videoconvert n-threads=4 !
                    {encoder_chain}
            """)
        pipeline_desc = '\n'.join(line.strip() for line in pipeline_desc.splitlines() if line.strip())
        print("Пайплайн:\n", pipeline_desc)

        try:
            self.pipeline = Gst.parse_launch(pipeline_desc)
        except GLib.GError as e:
            print(f"Ошибка парсинга пайплайна: {e}")
            raise

        self.display_sink = self.pipeline.get_by_name('display_sink')
        self.record_valve = self.pipeline.get_by_name('record_valve')
        self.record_queue = self.pipeline.get_by_name('record_queue')
        self.record_mux = self.pipeline.get_by_name('record_mux')

        if not self.display_sink:
            raise RuntimeError("Не удалось найти display_sink")
        if not self.record_valve or not self.record_queue or not self.record_mux:
            raise RuntimeError("Не удалось найти элементы для записи")

        self.display_sink.connect('new-sample', self.on_new_sample)

        self.bus = self.pipeline.get_bus()
        self.bus.add_signal_watch()
        self.bus.connect('message', self.on_bus_message)

    def _get_encoder_pipeline(self):
        if self._element_exists('mpph264enc'):
            return "mpph264enc ! h264parse ! mp4mux name=record_mux ! filesink name=record_sink location=temp_record.mp4"
        else:
            return "x264enc tune=zerolatency speed-preset=ultrafast bitrate=8000 ! h264parse ! mp4mux name=record_mux ! filesink name=record_sink location=temp_record.mp4"

    def _element_exists(self, name):
        registry = Gst.Registry.get()
        return registry.find_feature(name, Gst.ElementFactory) is not None

    def on_bus_message(self, bus, message):
        t = message.type
        if t == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"ОШИБКА GStreamer: {err}, {debug}")
        elif t == Gst.MessageType.WARNING:
            err, debug = message.parse_warning()
            print(f"ПРЕДУПРЕЖДЕНИЕ GStreamer: {err}, {debug}")
        elif t == Gst.MessageType.EOS:
            if message.src == self.record_mux:
                print("EOS получен от record_mux")
                if self.current_record_filename and os.path.exists("temp_record.mp4"):
                    os.rename("temp_record.mp4", self.current_record_filename)
                    print(f"Файл сохранён как {self.current_record_filename}")
                    self.current_record_filename = None
        return True

    def on_new_sample(self, sink):
        sample = sink.emit('pull-sample')
        if sample:
            buffer = sample.get_buffer()
            caps = sample.get_caps()
            structure = caps.get_structure(0)
            width = structure.get_value('width')
            height = structure.get_value('height')

            success, map_info = buffer.map(Gst.MapFlags.READ)
            if success:
                frame = np.ndarray(
                    shape=(height, width, 3),
                    dtype=np.uint8,
                    buffer=map_info.data
                ).copy()
                buffer.unmap(map_info)

                try:
                    self.frame_queue.put_nowait(frame)   # можно использовать для YOLO
                except queue.Full:
                    pass
        return Gst.FlowReturn.OK

    def start_recording(self, filename=None):
        if self.recording:
            print("Запись уже идёт")
            return
        if filename is None:
            filename = f"record_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        if os.path.exists("temp_record.mp4"):
            os.remove("temp_record.mp4")
        self.current_record_filename = filename
        print(f"Начинаю запись: {filename}")
        self.record_valve.set_property('drop', False)
        self.recording = True

    def stop_recording(self):
        if not self.recording:
            print("Запись не активна")
            return
        print("Останавливаю запись...")
        self.record_valve.set_property('drop', True)
        queue_pad = self.record_queue.get_static_pad('sink')
        if queue_pad:
            queue_pad.send_event(Gst.Event.new_eos())
            print("EOS отправлен в ветку записи")
        self.recording = False

    def run(self):
        self.loop = GLib.MainLoop()

        ret = self.pipeline.set_state(Gst.State.PLAYING)
        if ret == Gst.StateChangeReturn.FAILURE:
            print("Не удалось запустить пайплайн")
            return
        elif ret == Gst.StateChangeReturn.ASYNC:
            print("Асинхронный переход, ждём...")
            self.pipeline.get_state(5 * Gst.SECOND)

        self.thread = threading.Thread(target=self.loop.run, name="GLibMainLoop")
        self.thread.daemon = True
        self.thread.start()

        print("\nПайплайн запущен. Управление через консоль:")
        print("  r - начать запись")
        print("  s - остановить запись")
        print("  q - выход\n")

        try:
            while self.running:
                cmd = input("> ").strip().lower()
                if cmd == 'r':
                    self.start_recording()
                elif cmd == 's':
                    self.stop_recording()
                elif cmd == 'q':
                    self.quit()
                    break
                else:
                    print("Неизвестная команда. Используйте r, s, q.")
        except EOFError:
            pass
        except KeyboardInterrupt:
            self.quit()

    def quit(self):
        print("Завершение работы...")
        self.running = False
        if self.recording:
            self.stop_recording()
            time.sleep(0.5)  # даём время на EOS
        self.pipeline.set_state(Gst.State.NULL)
        if self.loop:
            self.loop.quit()


if __name__ == "__main__":
    recorder = CameraRecorder(width=800, height=600, fps=120)
    recorder.run()