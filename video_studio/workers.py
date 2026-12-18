from __future__ import annotations

import os
import subprocess
import time
from typing import Any

from PySide6.QtCore import QThread, Signal

from .core import VideoInfo, build_ffmpeg_command


class ExportWorker(QThread):
    progress = Signal(int, int, str, float)
    log = Signal(str)
    completed = Signal(bool, str)

    def __init__(self, jobs: list[dict[str, Any]], ffmpeg_path: str, settings: dict[str, Any]):
        super().__init__()
        self.jobs = jobs
        self.ffmpeg_path = ffmpeg_path
        self.settings = settings
        self._cancel_requested = False
        self._process: subprocess.Popen[str] | None = None

    def cancel(self) -> None:
        self._cancel_requested = True
        process = self._process
        if process and process.poll() is None:
            try:
                process.terminate()
            except Exception:
                pass

    def run(self) -> None:
        errors: list[str] = []
        total = len(self.jobs)
        cancelled = False
        for index, job in enumerate(self.jobs):
            if self._cancel_requested:
                cancelled = True
                break
            source = job["source"]
            replacement = job["replacement"]
            output = job["output"]
            info: VideoInfo = job["info"]
            self.log.emit(f"شروع: {source}")
            command = build_ffmpeg_command(
                self.ffmpeg_path, source, replacement, output, info, self.settings
            )
            try:
                self._process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1,
                )
                last_progress = -1.0
                assert self._process.stdout is not None
                while True:
                    if self._cancel_requested and self._process.poll() is None:
                        self._process.terminate()
                    line = self._process.stdout.readline()
                    if line:
                        line = line.strip()
                        if line.startswith("out_time_us="):
                            try:
                                elapsed = int(line.split("=", 1)[1]) / 1_000_000
                                percent = max(0.0, min(100.0, elapsed / max(info.duration, 0.001) * 100))
                                if percent - last_progress >= 0.5:
                                    last_progress = percent
                                    self.progress.emit(index, total, source, percent)
                            except ValueError:
                                pass
                    elif self._process.poll() is not None:
                        break
                    else:
                        time.sleep(0.05)
                stderr_text = self._process.stderr.read() if self._process.stderr else ""
                return_code = self._process.wait()
                if self._cancel_requested:
                    if os.path.exists(output):
                        try:
                            os.remove(output)
                        except OSError:
                            pass
                    cancelled = True
                    break
                if return_code != 0:
                    if os.path.exists(output):
                        try:
                            os.remove(output)
                        except OSError:
                            pass
                    message = stderr_text.strip() or f"FFmpeg با کد {return_code} متوقف شد."
                    errors.append(f"{source}: {message}")
                    self.log.emit(f"خطا: {source} — {message}")
                else:
                    self.progress.emit(index + 1, total, source, 100.0)
                    self.log.emit(f"ذخیره شد: {output}")
            except Exception as exc:
                if os.path.exists(output):
                    try:
                        os.remove(output)
                    except OSError:
                        pass
                errors.append(f"{source}: {exc}")
                self.log.emit(f"خطا: {source} — {exc}")
            finally:
                self._process = None
        if cancelled:
            self.completed.emit(False, "خروجی‌گیری لغو شد.")
        elif errors:
            self.completed.emit(False, "برخی فایل‌ها با خطا مواجه شدند:\n\n" + "\n\n".join(errors))
        else:
            self.completed.emit(True, f"خروجی‌گیری {total} ویدیو با موفقیت تمام شد.")
