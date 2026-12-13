"""Audio I/O backend abstraction layer.

Decouples `MainWindow` from the underlying sound-card implementation so the
current Qt 6 Multimedia backend (`QtAudioBackend`) can later be replaced or
paired with a low-latency full-duplex backend (e.g. sounddevice / PortAudio)
and real-time DSP engine without rewriting UI state management.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import recorder


@dataclass(frozen=True)
class AudioDeviceInfo:
    """Backend-agnostic descriptor for an audio input or output device."""
    key: str
    name: str
    max_channels: int = 2
    raw: object = None


def _wrap_qt_device(device) -> AudioDeviceInfo:
    max_ch = 2
    if hasattr(device, "maximumChannelCount"):
        try:
            max_ch = max(1, int(device.maximumChannelCount() or 1))
        except Exception:
            max_ch = 2
    return AudioDeviceInfo(
        key=recorder.device_key(device),
        name=str(device.description()),
        max_channels=max_ch,
        raw=device,
    )


def _unwrap_device(device):
    return device.raw if isinstance(device, AudioDeviceInfo) else device


def audio_available() -> bool:
    """Whether at least one audio I/O backend is available."""
    return recorder.audio_available()


def _make_qt_backend_class():
    from .qt import QtCore, QtMultimedia, Signal

    class QtAudioBackend(QtCore.QObject):
        """AudioBackend implementation backed by Qt 6 Multimedia."""
        backend_name = "qt"

        level = Signal(float)
        clipped = Signal()
        progress = Signal(float, float)
        countdown = Signal(int)
        take_finished = Signal(object)
        calibration_finished = Signal(float, float, int)
        failed = Signal(str)
        outputs_changed = Signal()
        inputs_changed = Signal()

        def __init__(self, parent=None):
            super().__init__(parent)
            self._session = recorder.AudioSession(self)
            self._session.level.connect(self.level.emit)
            self._session.clipped.connect(self.clipped.emit)
            self._session.progress.connect(self.progress.emit)
            self._session.countdown.connect(self.countdown.emit)
            self._session.take_finished.connect(self.take_finished.emit)
            self._session.calibration_finished.connect(self.calibration_finished.emit)
            self._session.failed.connect(self.failed.emit)
            self._media_devices = None
            if hasattr(QtMultimedia, "QMediaDevices"):
                self._media_devices = QtMultimedia.QMediaDevices(self)
                if hasattr(self._media_devices, "audioOutputsChanged"):
                    self._media_devices.audioOutputsChanged.connect(self.outputs_changed.emit)
                if hasattr(self._media_devices, "audioInputsChanged"):
                    self._media_devices.audioInputsChanged.connect(self.inputs_changed.emit)

        # ---- device discovery
        def input_devices(self) -> list[AudioDeviceInfo]:
            return [_wrap_qt_device(d) for d in recorder.input_devices()]

        def output_devices(self) -> list[AudioDeviceInfo]:
            return [_wrap_qt_device(d) for d in recorder.output_devices()]

        # ---- state properties
        @property
        def input_open(self) -> bool:
            return self._session.input_open

        @property
        def rate(self) -> int:
            return self._session.rate

        @property
        def mode(self):
            return self._session.mode

        @property
        def sink(self):
            return self._session.sink

        # ---- capture & take lifecycle
        def open_input(self, device, channel: int = 0) -> bool:
            return self._session.open_input(_unwrap_device(device), channel)

        def close_input(self) -> None:
            self._session.close_input()

        def start_take(self, path, out_device, backing, volume: float, countdown: int) -> bool:
            return self._session.start_take(path, _unwrap_device(out_device), backing, volume, countdown)

        def stop_take(self) -> None:
            self._session.stop_take()

        def calibrate(self, out_device) -> bool:
            return self._session.calibrate(_unwrap_device(out_device))

        def cancel(self):
            return self._session.cancel()

        def set_monitor_volume(self, linear_gain: float) -> None:
            if self._session.sink is not None:
                self._session.sink.setVolume(max(0.0, min(1.0, float(linear_gain))))

        # ---- playback routing helper (Qt QMediaPlayer output)
        def apply_playback_device(self, audio_output, chosen_device) -> None:
            if audio_output is None or not hasattr(QtMultimedia, "QMediaDevices"):
                return
            devices = QtMultimedia.QMediaDevices
            raw = _unwrap_device(chosen_device) if chosen_device is not None else None
            if raw is not None:
                available = {recorder.device_key(d) for d in devices.audioOutputs()}
                if recorder.device_key(raw) not in available:
                    raw = None
            audio_output.setDevice(raw if raw is not None else devices.defaultAudioOutput())

    return QtAudioBackend


_QT_BACKEND_CLS = None


def create_audio_backend(parent=None, preferred: str = "auto"):
    """Instantiate the configured audio backend (Phase 1: Qt 6 Multimedia)."""
    global _QT_BACKEND_CLS
    if preferred not in ("auto", "qt"):
        raise ValueError(f"不支援的音訊後端：{preferred}")
    if _QT_BACKEND_CLS is None:
        _QT_BACKEND_CLS = _make_qt_backend_class()
    return _QT_BACKEND_CLS(parent)
