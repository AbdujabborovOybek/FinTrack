"""Звуки FinTrack: короткие WAV-файлы синтезируются один раз модулями
wave, struct и math и проигрываются без ожидания (программа не замирает).

Файлы лежат во временной папке системы (FinTrack_sounds), а не рядом с программой.
"""

import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

RATE = 22050          # частота дискретизации, Гц
VOLUME = 0.32         # общая громкость (1.0 — максимум), звуки должны быть тихими

# Моменты, когда монеты заставки падают на стопки, секунды.
# splash.py использует те же числа: 15 монет, каждая следующая на 0.07 с позже,
# падение длится 0.35 с.
COIN_COUNT = 15
COIN_DELAY = 0.07
COIN_FALL = 0.35


# ---------- синтез ----------
def _silence(seconds):
    return [0.0] * int(RATE * seconds)


def _mix_into(samples, sound, start_seconds, gain=1.0):
    """Добавляет звук sound в список samples, начиная с момента start_seconds."""
    offset = int(start_seconds * RATE)
    for i, value in enumerate(sound):
        if offset + i < len(samples):
            samples[offset + i] += value * gain


def _tone(partials, seconds, decay, attack=0.004):
    """Сумма синусоид partials = [(частота, громкость), ...] с огибающей:
    короткая атака и затухание по экспоненте (decay — скорость затухания)."""
    result = []
    for i in range(int(RATE * seconds)):
        t = i / RATE
        envelope = min(1.0, t / attack) * math.exp(-decay * t)
        value = sum(gain * math.sin(2 * math.pi * freq * t) for freq, gain in partials)
        result.append(value * envelope)
    return result


def _noise(seconds, smooth, rise, rand):
    """Шум, сглаженный простым фильтром нижних частот (smooth от 0 до 1),
    с огибающей «нарастание за rise секунд, затем плавное затухание»."""
    result, low = [], 0.0
    total = int(RATE * seconds)
    for i in range(total):
        t = i / RATE
        low += (rand.uniform(-1, 1) - low) * (1 - smooth)
        if t < rise:
            envelope = t / rise
        else:
            envelope = max(0.0, 1 - (t - rise) / (seconds - rise)) ** 2
        result.append(low * envelope * 3)
    return result


def _coin(pitch=1.0):
    """Звон монеты: высокие негармонические обертоны и быстрое затухание."""
    return _tone([(2093 * pitch, 0.5), (2637 * pitch, 0.35), (4180 * pitch, 0.15)], 0.35, 14)


def build_income():
    samples = _silence(0.45)
    _mix_into(samples, _coin(1.0), 0.0, 0.8)
    _mix_into(samples, _coin(1.33), 0.08, 0.9)
    return samples


def build_expense():
    samples = _silence(0.2)
    _mix_into(samples, _tone([(196, 0.7), (392, 0.2)], 0.2, 30, attack=0.002), 0.0)
    _mix_into(samples, _noise(0.03, 0.5, 0.002, random.Random(2)), 0.0, 0.25)
    return samples


def build_delete():
    return _noise(0.32, 0.86, 0.12, random.Random(7))


def build_error():
    samples = _silence(0.42)
    _mix_into(samples, _tone([(330, 0.6), (660, 0.15)], 0.18, 16), 0.0)
    _mix_into(samples, _tone([(262, 0.6), (524, 0.15)], 0.24, 14), 0.16)
    return samples


def build_export():
    samples = _silence(0.6)
    for i, freq in enumerate((523, 659, 784)):          # до-ми-соль
        _mix_into(samples, _tone([(freq, 0.6), (freq * 2, 0.12)], 0.35, 9), i * 0.09, 0.7)
    return samples


def build_cascade():
    """Каскад звонов для заставки: по одному на каждую упавшую монету."""
    samples = _silence(COIN_DELAY * COIN_COUNT + COIN_FALL + 0.4)
    rand = random.Random(5)
    for i in range(COIN_COUNT):
        landing = i * COIN_DELAY + COIN_FALL
        _mix_into(samples, _coin(rand.uniform(0.9, 1.15)), landing, 0.45)
    return samples


def write_wav(path, samples):
    """Записывает список чисел от -1 до 1 в 16-битный моно WAV."""
    peak = max(1.0, max(abs(v) for v in samples))       # защита от перегрузки
    with wave.open(path, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        frames = b"".join(struct.pack("<h", int(v / peak * VOLUME * 32767)) for v in samples)
        file.writeframes(frames)


# ---------- проигрывание ----------
class SoundPlayer:
    """Готовит звуковые файлы и проигрывает их. Любая ошибка звука
    молча игнорируется: без звука программа работает так же."""

    BUILDERS = {
        "income": build_income,
        "expense": build_expense,
        "delete": build_delete,
        "error": build_error,
        "export": build_export,
        "cascade": build_cascade,
    }

    def __init__(self, enabled=True):
        self.enabled = enabled     # False — звук выключен совсем (тесты, скриншоты)
        self.muted = False         # выключатель в шапке
        self.folder = os.path.join(tempfile.gettempdir(), "FinTrack_sounds")
        if enabled:
            self._prepare()

    def _prepare(self):
        """Создаёт недостающие WAV-файлы (один раз, дальше берутся готовые)."""
        try:
            os.makedirs(self.folder, exist_ok=True)
            for name, build in self.BUILDERS.items():
                path = self._path(name)
                if not os.path.exists(path):
                    write_wav(path, build())
        except OSError:
            self.enabled = False

    def _path(self, name):
        return os.path.join(self.folder, name + ".wav")

    def toggle_mute(self):
        """Переключает «без звука». Возвращает новое состояние muted."""
        self.muted = not self.muted
        return self.muted

    def play(self, name):
        """Запускает звук и сразу возвращается, не дожидаясь конца."""
        if not self.enabled or self.muted:
            return
        path = self._path(name)
        try:
            if sys.platform.startswith("win"):
                import winsound   # модуль есть только в Windows
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            elif sys.platform == "darwin":
                subprocess.Popen(["afplay", path], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            else:
                for program in ("paplay", "aplay"):
                    if shutil.which(program):
                        subprocess.Popen([program, path], stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL)
                        break
        except Exception:
            pass   # звук — украшение: если не получилось, просто молчим
