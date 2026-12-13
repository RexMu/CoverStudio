"""Unit tests for Phase 1 fixes and AudioBackend abstraction."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from saxstudio import audio_backend, recorder, styles, theme
from saxstudio.model import Clip, Project, Punch, PunchUndo, Track


class ModelPhase1Tests(unittest.TestCase):
    def test_mix_duration_extends_past_track1(self):
        p = Project(mode="record", recording="t1.wav", duration=10.0, offset=2.0, clips=[Clip(0, 10.0)])
        p.tracks.append(Track(name="Tenor", recording="t2.wav", duration=15.0, backing_offset=1.0))
        # Track 2 shift is offset - backing_offset = 1.0 -> ends at 16.0 s.
        self.assertAlmostEqual(p.mix_duration, 16.0)
        p.clips = [Clip(0, 16.0)]
        p.validate()  # clip extending to mix_duration must be valid

    def test_load_resolves_relative_paths_for_tracks_punches_and_folder(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            proj_path = root / "project.saxproj"
            data = {
                "version": 1,
                "mode": "record",
                "video": "",
                "backing": "media/back.mp3",
                "recording": "rec/t1.wav",
                "duration": 10.0,
                "offset": 1.0,
                "video_db": 0.0,
                "backing_db": -6.0,
                "video_muted": False,
                "backing_muted": False,
                "effects": {
                    "eq_enabled": False,
                    "bands": [
                        {"frequency": 100, "gain": 0.0, "q": 1.0},
                        {"frequency": 350, "gain": 0.0, "q": 1.0},
                        {"frequency": 2500, "gain": 0.0, "q": 1.0},
                        {"frequency": 8000, "gain": 0.0, "q": 1.0},
                    ],
                    "highpass": 60.0,
                    "compressor_enabled": False,
                    "threshold": -18.0,
                    "ratio": 3.0,
                    "attack": 15.0,
                    "release": 120.0,
                    "makeup": 0.0,
                    "reverb_enabled": False,
                    "mix": 0.18,
                    "decay": 1.6,
                    "predelay": 20.0,
                    "limiter_enabled": True,
                },
                "clips": [{"start": 0.0, "end": 10.0}],
                "punches": [{"start": 4.0, "number": 1, "take": "rec/重錄片段/p1.wav"}],
                "punch_undo": [{"recording": "rec/t1_orig.wav", "duration": 10.0, "clips": []}],
                "track1_name": "Alto",
                "video_pan": 0.0,
                "backing_pan": 0.0,
                "folder": "rec",
                "tracks": [{
                    "name": "Tenor",
                    "recording": "rec/t2.wav",
                    "duration": 9.0,
                    "backing_offset": 0.8,
                    "db": 0.0,
                    "muted": False,
                    "pan": 0.2,
                    "effects": {
                        "eq_enabled": False,
                        "bands": [
                            {"frequency": 100, "gain": 0.0, "q": 1.0},
                            {"frequency": 350, "gain": 0.0, "q": 1.0},
                            {"frequency": 2500, "gain": 0.0, "q": 1.0},
                            {"frequency": 8000, "gain": 0.0, "q": 1.0},
                        ],
                        "highpass": 60.0,
                        "compressor_enabled": False,
                        "threshold": -18.0,
                        "ratio": 3.0,
                        "attack": 15.0,
                        "release": 120.0,
                        "makeup": 0.0,
                        "reverb_enabled": False,
                        "mix": 0.18,
                        "decay": 1.6,
                        "predelay": 20.0,
                        "limiter_enabled": True,
                    },
                    "punches": [{"start": 2.0, "number": 1, "take": "rec/重錄片段/t2_p1.wav"}],
                    "punch_undo": [{"recording": "rec/t2_orig.wav", "duration": 9.0, "clips": []}],
                }],
            }
            proj_path.write_text(json.dumps(data), encoding="utf-8")
            loaded = Project.load(proj_path)
            self.assertEqual(loaded.folder, str((root / "rec").resolve()))
            self.assertEqual(loaded.punches[0].take, str((root / "rec/重錄片段/p1.wav").resolve()))
            self.assertEqual(loaded.punch_undo[0].recording, str((root / "rec/t1_orig.wav").resolve()))
            self.assertEqual(loaded.tracks[0].recording, str((root / "rec/t2.wav").resolve()))
            self.assertEqual(loaded.tracks[0].punches[0].take, str((root / "rec/重錄片段/t2_p1.wav").resolve()))
            self.assertEqual(loaded.tracks[0].punch_undo[0].recording, str((root / "rec/t2_orig.wav").resolve()))


class RecorderPhase1Tests(unittest.TestCase):
    def test_soft_limit_is_transparent_under_unity_and_smooth_above(self):
        clean = np.array([-1.0, -0.5, 0.0, 0.5, 1.0], np.float32)
        np.testing.assert_array_equal(recorder.soft_limit(clean), clean)
        hot = np.array([-1.5, -1.05, 0.0, 1.05, 1.5], np.float32)
        limited = recorder.soft_limit(hot)
        self.assertLessEqual(float(np.max(np.abs(limited))), 0.991)
        self.assertGreater(float(limited[-1]), float(limited[-2]))  # strictly monotonic, not flat-clipped

    def test_punch_playback_applies_track_gain_pan_and_backing_mute(self):
        r = 48000
        backing = np.full((6 * r, 2), 0.4, np.float32)
        recording = np.full(8 * r, 0.5, np.float32)
        mix, _ = recorder.punch_playback(
            backing, recording, offset=1.0, start=5.0,
            backing_gain=0.0, track_gain=0.5, track_pan=-1.0,
        )
        # Backing muted (0.0); old take panned hard left at 0.5 * 0.5 = 0.25.
        self.assertAlmostEqual(float(mix[0, 0]), 0.25, places=5)
        self.assertAlmostEqual(float(mix[0, 1]), 0.0, places=5)
        # After punch start (3 s into preroll), both backing and old take are silent.
        self.assertAlmostEqual(float(mix[3 * r + 100, 0]), 0.0, places=5)

    def test_take_result_clipped_flag_and_unaligned_byte_drain(self):
        import tests.test_recorder as tr

        saved = (tr.qt.QtCore, tr.qt.QtMultimedia, tr.qt.Signal, recorder._SESSION)
        try:
            tr.qt.QtCore, tr.qt.QtMultimedia = tr.fake_qt()
            tr.qt.Signal = tr.Signal
            recorder._SESSION = None
            tr.SIM = tr.Sim(0.02)
            s = recorder.AudioSession()
            done = []
            s.take_finished.connect(done.append)

            # Build a stereo float32 stream delivered in unaligned byte chunks (3, 7, ... bytes).
            frames = np.zeros((200, 2), np.float32)
            frames[:, 0] = 0.1
            frames[:, 1] = 0.25
            frames[50:53, 1] = 1.0  # 3 consecutive full-scale samples -> real clipping
            raw_bytes = frames.astype("<f4").tobytes()
            chunks = [raw_bytes[:5], raw_bytes[5:13], raw_bytes[13:600], raw_bytes[600:]]

            class ChunkedIO:
                def readAll(self_io):
                    return tr.QByteArray(chunks.pop(0) if chunks else b"")

            s.in_format, s.in_channels, s.channel, s.rate = "float", 2, 1, 48000
            s.source = object()
            s.source_io = ChunkedIO()
            s.recording = True
            s.mode = "take"
            s.start_offset = 0.0
            with tempfile.TemporaryDirectory() as d:
                out = Path(d) / "chunked.wav"
                s.writer = recorder.WavWriter(out, 48000, 1)
                for _ in range(4):
                    s._drain()
                s.stop_take()
                self.assertEqual(len(done), 1)
                self.assertTrue(done[0].clipped)
                self.assertEqual(s.recorded, 200)
                from scipy.io import wavfile
                _, written = wavfile.read(out)
                self.assertEqual(len(written), 200)
                self.assertAlmostEqual(float(written[0]), 0.25, places=5)
                self.assertAlmostEqual(float(written[51]), 1.0, places=5)
        finally:
            tr.qt.QtCore, tr.qt.QtMultimedia, tr.qt.Signal, recorder._SESSION = saved


class UIPhase1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from saxstudio.qt import QtWidgets
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_styles_module_reexported(self):
        from saxstudio.app import STYLE, style_sheet
        self.assertIs(STYLE, styles.STYLE)
        self.assertEqual(style_sheet(), styles.style_sheet())

    def test_timeline_caches_static_waveform_across_playhead_moves(self):
        from saxstudio.widgets import Timeline
        tl = Timeline()
        tl.resize(600, 200)
        tl.project = Project(mode="record", recording="a.wav", duration=10.0, clips=[Clip(0, 10.0)])
        tl.video_wave = np.linspace(0.1, 0.9, 500)
        tl.back_wave = np.linspace(0.2, 0.6, 500)
        tl.back_duration = 10.0

        calls = 0
        orig = tl._render_static_cache

        def spy(*args, **kwargs):
            nonlocal calls
            calls += 1
            return orig(*args, **kwargs)

        tl._render_static_cache = spy
        tl.show()
        try:
            self.app.processEvents()
            tl.repaint()
            self.assertEqual(calls, 1)
            # Moving only the playhead must hit the pixmap cache.
            for pos in (1.0, 2.5, 5.0, 7.2):
                tl.position = pos
                tl.repaint()
            self.assertEqual(calls, 1)
            # Switching theme invalidates the cache.
            prev_theme = theme.current()
            try:
                theme.set_theme(theme.LIGHT if prev_theme == theme.DARK else theme.DARK)
                tl.repaint()
                self.assertEqual(calls, 2)
            finally:
                theme.set_theme(prev_theme)
        finally:
            tl.close()

    def test_level_meter_clip_latch_and_click_reset(self):
        from saxstudio.qt import QtCore, QtGui
        from saxstudio.record_panel import LevelMeter
        m = LevelMeter()
        m.resize(300, 18)
        m.show()
        try:
            m.clipped = True
            m.repaint()
            self.assertTrue(m.clipped)
            pos = QtCore.QPointF(10, 8)
            ev = QtGui.QMouseEvent(
                QtCore.QEvent.Type.MouseButtonPress,
                pos, pos,
                QtCore.Qt.MouseButton.LeftButton,
                QtCore.Qt.MouseButton.LeftButton,
                QtCore.Qt.KeyboardModifier.NoModifier,
            )
            m.mousePressEvent(ev)
            self.assertFalse(m.clipped)
        finally:
            m.close()

    def test_saved_project_old_take_not_trashed_until_save(self):
        from saxstudio.app import MainWindow
        from saxstudio.qt import QtCore
        with patch("saxstudio.app.source"), patch("saxstudio.recorder.audio_available", return_value=False):
            w = MainWindow()
            try:
                with tempfile.TemporaryDirectory() as d:
                    root = Path(d)
                    first = root / "first.wav"
                    second = root / "second.wav"
                    first.write_bytes(b"RIFF")
                    second.write_bytes(b"RIFF")
                    w.project = Project(mode="record", recording=str(first), duration=3.0, clips=[Clip(0, 3.0)])
                    w._record_saved_files()
                    # Re-recording replaces `first` with `second`, but since `first` belongs to
                    # the saved project, it must NOT be trashed before the user saves.
                    with patch.object(QtCore.QFile, "moveToTrash", return_value=True) as trash:
                        w.trash_replaced_files([str(first)], keep={str(second)})
                        trash.assert_not_called()
                        self.assertIn(str(first), w.pending_trash)
                        # Now user commits by switching recording and saving.
                        w.project.recording = str(second)
                        proj_file = root / "p.saxproj"
                        w.project_path = str(proj_file)
                        w.save_project()
                        trash.assert_called_once_with(str(first))
                        self.assertEqual(w.pending_trash, set())
            finally:
                w.dirty = False
                w.close()

    def test_audio_backend_wrapper_interface(self):
        with patch.object(recorder, "audio_available", return_value=True):
            self.assertTrue(audio_backend.audio_available())
        fake_dev = MagicMock()
        fake_dev.description.return_value = "AG03"
        fake_dev.maximumChannelCount.return_value = 2
        fake_dev.id.return_value.data.return_value = b"ag03-id"
        info = audio_backend._wrap_qt_device(fake_dev)
        self.assertEqual(info.name, "AG03")
        self.assertEqual(info.max_channels, 2)
        self.assertIs(audio_backend._unwrap_device(info), fake_dev)


if __name__ == "__main__":
    unittest.main()
