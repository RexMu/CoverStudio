"""Widgets for record mode: input meter, recording panel and dialogs."""
from __future__ import annotations

import math

from .qt import QtCore, QtGui, QtWidgets as W, Signal
from . import theme


def db(value):
    return 20 * math.log10(max(value, 1e-6))


LEVEL_HINT = "試吹最大聲的段落，峰值落在黃色區（-12～-6 dB）最理想"


def short_device(name, limit=18):
    """Readable device name: drop the driver detail in brackets, then elide.

    "Microphone Array (Intel® Smart Sound …)" -> "Microphone Array".
    """
    text = (name or "").strip()
    depth, out = 0, []
    for ch in text:
        if ch in "(（":
            depth += 1
        elif ch in ")）":
            depth = max(0, depth - 1)
        elif depth == 0:
            out.append(ch)
    short = " ".join("".join(out).split()) or text
    return short if len(short) <= limit else short[:limit - 1].rstrip() + "…"


class ElidedLabel(W.QLabel):
    """One-line label that ends in "…" when too narrow; full text in the tooltip."""

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self._full = ""
        self.setMinimumWidth(40)
        self.setSizePolicy(W.QSizePolicy.Ignored, W.QSizePolicy.Fixed)
        self.setText(text)

    def setText(self, text):
        self._full = text or ""
        self.setToolTip(self._full)
        self._elide()

    def text(self):
        return self._full

    def _elide(self):
        metrics = self.fontMetrics()
        super().setText(metrics.elidedText(self._full, QtCore.Qt.ElideRight, max(10, self.width())))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide()


class LevelMeter(W.QWidget):
    """Segmented peak meter, -60 to 0 dBFS, with peak hold and clip latch."""
    SEGMENTS = 30

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(16)
        self.setMaximumHeight(18)
        self.value = 0.0
        self.hold = 0.0
        self.hold_time = 0.0
        self.clipped = False
        self.decay = QtCore.QElapsedTimer()
        self.decay.start()
        self.setAccessibleName("輸入音量表")

    def set_level(self, peak):
        now = self.decay.elapsed() / 1000
        # Smooth fall so the meter is readable at ~60 updates per second.
        self.value = max(peak, self.value * .85)
        if peak >= self.hold or now - self.hold_time > 1.5:
            self.hold, self.hold_time = peak, now
        self.update()

    def reset_clip(self):
        self.clipped = False
        self.update()

    def mousePressEvent(self, event):
        if self.clipped:
            self.reset_clip()
        super().mousePressEvent(event)

    @staticmethod
    def position(value):
        return max(0.0, min(1.0, (db(value) + 60) / 60))

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        n = self.SEGMENTS
        gap = 2
        width = (self.width() - gap * (n - 1)) / n
        lit = round(self.position(self.value) * n)
        hold = min(n - 1, round(self.position(self.hold) * n) - 1)
        for i in range(n):
            # 2 dB per segment: yellow from -12 dB, red from -4 dB.
            if i >= 28:
                color = "#ff5a4f"
            elif i >= 24:
                color = "#e9b853"
            else:
                color = "#2ac5bf"
            latched = self.clipped and i == n - 1
            on = i < lit or i == hold or latched
            rect = QtCore.QRectF(i * (width + gap), 0, width, self.height())
            p.setBrush(QtGui.QColor("#ff3b30" if latched else theme.c(color if on else "#22344a")))
            p.setPen(QtGui.QPen(QtGui.QColor("#ffd2cc"), 1) if latched else QtCore.Qt.NoPen)
            p.drawRoundedRect(rect, 2, 2)


def _labelled(text, widget):
    box = W.QVBoxLayout()
    box.setSpacing(4)
    label = W.QLabel(text)
    label.setObjectName("muted")
    label.setBuddy(widget)
    box.addWidget(label)
    box.addWidget(widget)
    return box


class RecordPanel(W.QFrame):
    """Right-hand panel in record mode (replaces the video preview)."""
    device_changed = Signal()
    record_requested = Signal()
    stop_requested = Signal()
    calibrate_requested = Signal()
    play_requested = Signal()
    volume_changed = Signal(float)
    punch_requested = Signal()
    undo_punch_requested = Signal()
    settings_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        head = W.QHBoxLayout()
        title = W.QLabel("● 錄音")
        theme.apply(title, "font-size: 15px; font-weight: 700; color: #ff8a7a;")
        head.addWidget(title)
        head.addStretch()
        self.format_label = W.QLabel("48 kHz · 32-bit 浮點 · 單聲道")
        self.format_label.setObjectName("muted")
        head.addWidget(self.format_label)
        layout.addLayout(head)
        # Multi-track: which track the next take goes to, and what is heard.
        self.target_box = W.QFrame()
        self.target_box.setObjectName("targetBox")
        target_layout = W.QVBoxLayout(self.target_box)
        target_layout.setContentsMargins(10, 6, 10, 6)
        target_layout.setSpacing(2)
        self.target_label = W.QLabel("")
        theme.apply(self.target_label, "font-weight: 700;")
        target_layout.addWidget(self.target_label)
        self.monitor_label = ElidedLabel("")
        self.monitor_label.setObjectName("muted")
        target_layout.addWidget(self.monitor_label)
        self.target_box.hide()
        layout.addWidget(self.target_box)

        # ---- settings fold: devices, countdown, headphone volume, latency
        self.fold = W.QFrame()
        self.fold.setObjectName("settingsFold")
        theme.apply(self.fold, "QFrame#settingsFold { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #1a2a3b; border-top-color: #050c14; border-bottom-color: #25384e; border-radius: 7px; }")
        fold_box = W.QVBoxLayout(self.fold)
        fold_box.setContentsMargins(10, 6, 10, 8)
        fold_box.setSpacing(4)
        fold_head = W.QHBoxLayout()
        fold_head.setSpacing(8)
        # The whole header row is one flat, transparent button (text + arrow).
        self.fold_button = W.QPushButton("⚙ 錄音設定")
        self.fold_button.setObjectName("foldButton")
        self.fold_button.setCheckable(True)
        self.fold_button.setFlat(True)
        self.fold_button.setCursor(QtCore.Qt.PointingHandCursor)
        self.fold_button.setSizePolicy(W.QSizePolicy.Expanding, W.QSizePolicy.Fixed)
        self.fold_button.setAccessibleName("展開或收合錄音設定")
        theme.apply(self.fold_button,
                    "QPushButton#foldButton, QPushButton#foldButton:checked, QPushButton#foldButton:hover,"
                    " QPushButton#foldButton:pressed { background: transparent; border: none;"
                    " font-weight: 600; text-align: left; padding: 2px 0; color: #dbe6f0; }"
                    " QPushButton#foldButton:hover { color: #75ded5; }")
        self.fold_button.toggled.connect(self.set_settings_expanded)
        fold_head.addWidget(self.fold_button, 1)
        self.fold_hint = W.QPushButton("點擊展開 ▸")
        self.fold_hint.setObjectName("foldHint")
        self.fold_hint.setFlat(True)
        self.fold_hint.setCursor(QtCore.Qt.PointingHandCursor)
        theme.apply(self.fold_hint, "QPushButton#foldHint { background: transparent; border: none;"
                                    " color: #91a4b9; font-size: 12px; padding: 2px 0; }"
                                    " QPushButton#foldHint:hover { color: #75ded5; }")
        self.fold_hint.clicked.connect(self.fold_button.toggle)
        fold_head.addWidget(self.fold_hint)
        fold_box.addLayout(fold_head)
        summary_row = W.QHBoxLayout()
        summary_row.setSpacing(8)
        self.latency_warn = W.QLabel("⚠ 延遲尚未校正")
        theme.apply(self.latency_warn, "color: #e9b853; font-size: 12px;")
        summary_row.addWidget(self.latency_warn)
        self.summary = ElidedLabel("")
        self.summary.setObjectName("muted")
        summary_row.addWidget(self.summary, 1)
        self.summary_row = W.QWidget()
        self.summary_row.setLayout(summary_row)
        summary_row.setContentsMargins(0, 0, 0, 0)
        fold_box.addWidget(self.summary_row)
        self.fold_body = W.QWidget()
        body = W.QVBoxLayout(self.fold_body)
        body.setContentsMargins(0, 4, 0, 0)
        body.setSpacing(8)
        fold_box.addWidget(self.fold_body)
        layout.addWidget(self.fold)

        grid = W.QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self.input_combo = W.QComboBox()
        self.channel_combo = W.QComboBox()
        self.output_combo = W.QComboBox()
        self.countdown_combo = W.QComboBox()
        for text, value in (("3 秒", 3), ("5 秒", 5), ("關閉", 0)):
            self.countdown_combo.addItem(text, value)
        for i, (text, combo) in enumerate((("輸入裝置", self.input_combo), ("輸入聲道", self.channel_combo),
                                           ("耳機輸出", self.output_combo), ("開始前倒數", self.countdown_combo))):
            grid.addLayout(_labelled(text, combo), i // 2, i % 2)
        body.addLayout(grid)
        self.input_combo.currentIndexChanged.connect(lambda *_: self.device_changed.emit())
        self.channel_combo.currentIndexChanged.connect(lambda *_: self.device_changed.emit())
        self.output_combo.currentIndexChanged.connect(lambda *_: self.device_changed.emit())

        meter_head = W.QHBoxLayout()
        label = W.QLabel("輸入音量")
        label.setObjectName("muted")
        meter_head.addWidget(label)
        meter_head.addStretch()
        self.level_text = W.QLabel("—")
        self.recent_peak, self.recent_time = 0.0, 0.0
        meter_head.addWidget(self.level_text)
        layout.addLayout(meter_head)
        self.meter = LevelMeter()
        layout.addWidget(self.meter)
        scale = W.QHBoxLayout()
        for i, text in enumerate(("-60", "-24", "-12", "-4", "0 dB")):
            if i:
                scale.addStretch()
            mark = W.QLabel(text)
            theme.apply(mark, "color: #6f8396; font-size: 10px;")
            scale.addWidget(mark)
        layout.addLayout(scale)
        self.clip_label = W.QLabel(LEVEL_HINT)
        self.clip_label.setWordWrap(True)
        self.clip_label.setObjectName("muted")
        layout.addWidget(self.clip_label)

        volume_row = W.QHBoxLayout()
        label = W.QLabel("耳機裡的伴奏音量")
        label.setObjectName("muted")
        volume_row.addWidget(label)
        self.volume_slider = W.QSlider(QtCore.Qt.Horizontal)
        self.volume_slider.setRange(-300, 0)
        self.volume_slider.setValue(-60)
        self.volume_slider.setAccessibleName("耳機裡的伴奏音量")
        volume_row.addWidget(self.volume_slider, 1)
        self.volume_text = W.QLabel("-6.0 dB")
        volume_row.addWidget(self.volume_text)
        body.addLayout(volume_row)
        self.volume_slider.valueChanged.connect(self._volume)

        latency = W.QFrame()
        latency.setObjectName("latencyBox")
        theme.apply(latency, "QFrame#latencyBox { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #1a2a3b; border-top-color: #050c14; border-bottom-color: #25384e; border-radius: 7px; }")
        row = W.QHBoxLayout(latency)
        row.setContentsMargins(10, 6, 10, 6)
        label = W.QLabel("延遲補償")
        label.setObjectName("muted")
        row.addWidget(label)
        self.latency_value = W.QLabel("尚未校正")
        theme.apply(self.latency_value, "font-weight: 600;")
        row.addWidget(self.latency_value)
        row.addStretch()
        self.calibrate_button = W.QPushButton("校正")
        self.calibrate_button.clicked.connect(self.calibrate_requested.emit)
        row.addWidget(self.calibrate_button)
        body.addWidget(latency)
        for combo in (self.input_combo, self.channel_combo, self.output_combo, self.countdown_combo):
            combo.currentIndexChanged.connect(lambda *_: self.update_summary())
        self.latency_ms = None
        self.fold_body.hide()

        self.states = W.QStackedWidget()
        ready = W.QWidget()
        box = W.QVBoxLayout(ready)
        box.setContentsMargins(0, 0, 0, 0)
        self.record_button = W.QPushButton("●  開始錄音")
        self.record_button.setObjectName("record")
        self.record_button.clicked.connect(self.record_requested.emit)
        box.addWidget(self.record_button)
        self.ready_hint = W.QLabel("按下後倒數，伴奏從頭播放；跟著伴奏吹完後按停止，伴奏播完也會自動停止。")
        self.ready_hint.setObjectName("muted")
        self.ready_hint.setWordWrap(True)
        box.addWidget(self.ready_hint)
        self.states.addWidget(ready)

        active = W.QWidget()
        box = W.QVBoxLayout(active)
        box.setContentsMargins(0, 0, 0, 0)
        status = W.QHBoxLayout()
        self.rec_state = W.QLabel("● 錄音中")
        theme.apply(self.rec_state, "color: #ff8a7a; font-weight: 700;")
        status.addWidget(self.rec_state)
        self.rec_time = W.QLabel("00:00.0")
        theme.apply(self.rec_time, "font-size: 18px; font-weight: 600;")
        status.addWidget(self.rec_time)
        status.addStretch()
        self.rec_left = W.QLabel("")
        self.rec_left.setObjectName("muted")
        status.addWidget(self.rec_left)
        box.addLayout(status)
        self.stop_button = W.QPushButton("■  停止錄音")
        self.stop_button.setObjectName("stopRecord")
        self.stop_button.clicked.connect(self.stop_requested.emit)
        box.addWidget(self.stop_button)
        hint = W.QLabel("錄音同時寫入硬碟，程式意外關閉也不會遺失已錄的部分。")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        box.addWidget(hint)
        self.states.addWidget(active)

        done = W.QWidget()
        box = W.QVBoxLayout(done)
        box.setContentsMargins(0, 0, 0, 0)
        self.done_label = W.QLabel("")
        theme.apply(self.done_label, "color: #32d4ce; font-weight: 700;")
        self.done_label.setWordWrap(True)
        box.addWidget(self.done_label)
        buttons = W.QHBoxLayout()
        self.play_button = W.QPushButton("▶  播放混音")
        self.play_button.setObjectName("primary")
        self.play_button.clicked.connect(self.play_requested.emit)
        buttons.addWidget(self.play_button)
        self.rerecord_button = W.QPushButton("重錄（取代整段）")
        self.rerecord_button.setToolTip("伴奏、EQ／壓縮／混響、音量與延遲校正都保留，只換掉錄音")
        self.rerecord_button.clicked.connect(self.record_requested.emit)
        buttons.addWidget(self.rerecord_button)
        box.addLayout(buttons)
        self.punch_button = W.QPushButton("●  從 00:00.0 重錄到結尾")
        self.punch_button.setObjectName("punch")
        theme.apply(self.punch_button, "QPushButton#punch { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4a3616, stop:1 #3a2a12); border: 1px solid #e9b853; "
                                       "color: #ffd88a; font-weight: 600; padding: 8px; border-radius: 6px; }"
                                       "QPushButton#punch:disabled { color: #7f6a45; border-color: #5a4a2a; }")
        self.punch_button.setToolTip("起點＝播放頭位置（點下方時間軸移動）。起點前 3 秒先播伴奏與目前錄音，"
                                     "到起點開始錄；按停止或伴奏播完結束，起點之後換成新錄音。")
        self.punch_button.clicked.connect(self.punch_requested.emit)
        punch_row = W.QHBoxLayout()
        punch_row.addWidget(self.punch_button, 3)
        self.undo_punch_button = W.QPushButton("↶  復原上一次重錄")
        self.undo_punch_button.clicked.connect(self.undo_punch_requested.emit)
        punch_row.addWidget(self.undo_punch_button, 2)
        box.addLayout(punch_row)
        self.undo_hint = W.QLabel("")
        self.undo_hint.setObjectName("muted")
        box.addWidget(self.undo_hint)
        self.punch_hint = W.QLabel("點下方時間軸設定重錄起點；起點前 3 秒會先播伴奏與目前錄音讓你銜接。")
        self.punch_hint.setObjectName("muted")
        self.punch_hint.setWordWrap(True)
        box.addWidget(self.punch_hint)
        self.file_label = W.QLabel("")
        self.file_label.setObjectName("muted")
        self.file_label.setWordWrap(True)
        self.file_label.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        box.addWidget(self.file_label)
        self.states.addWidget(done)
        layout.addWidget(self.states)
        # A stacked widget is as tall as its tallest page; size it to the page
        # on show so the hint sits right under the record button.
        self.states.currentChanged.connect(self._fit_states)
        self._fit_states(self.states.currentIndex())
        self.unavailable = W.QLabel("")
        self.unavailable.setWordWrap(True)
        theme.apply(self.unavailable, "color: #ffb5ac;")
        self.unavailable.hide()
        layout.addWidget(self.unavailable)
        layout.addStretch()
        self.settings_widgets = [self.input_combo, self.channel_combo, self.output_combo,
                                 self.countdown_combo, self.calibrate_button]
        self.update_summary()

    # ---- state
    def _volume(self, value):
        self.volume_text.setText(f"{value/10:.1f} dB")
        if hasattr(self, "summary"):
            self.update_summary()
        self.volume_changed.emit(value / 10)

    @property
    def volume_db(self):
        return self.volume_slider.value() / 10

    @property
    def countdown(self):
        return int(self.countdown_combo.currentData() or 0)

    def set_level(self, peak):
        self.meter.set_level(peak)
        now = self.meter.decay.elapsed() / 1000
        # Highest peak of the last 3 seconds, to compare with the interface's LEDs.
        if peak >= self.recent_peak or now - self.recent_time > 3:
            self.recent_peak, self.recent_time = peak, now
        self.level_text.setText(f"{db(peak):.1f} dB · 3 秒峰值 {db(self.recent_peak):.1f} dB")

    def mark_clipped(self):
        """Sustained full-scale input (see recorder.is_clipping)."""
        self.meter.clipped = True
        self.meter.update()
        from .recorder import clip_help_text
        self.clip_label.setText(clip_help_text())
        theme.apply(self.clip_label, "color: #ff8a7a; font-weight: 600;")

    def reset_clip(self):
        self.meter.reset_clip()
        self.clip_label.setText("音量良好，未破音")
        theme.apply(self.clip_label, "color: #32d4ce;")

    def set_latency(self, ms):
        self.latency_ms = ms
        self.update_summary()
        if ms is None:
            self.latency_value.setText("尚未校正")
            theme.apply(self.latency_value, "font-weight: 600; color: #e9b853;")
            self.calibrate_button.setText("校正")
        else:
            self.latency_value.setText(f"{ms:.1f} ms · 已校正")
            theme.apply(self.latency_value, "font-weight: 600; color: #32d4ce;")
            self.calibrate_button.setText("重新校正")

    def _fit_states(self, index):
        for i in range(self.states.count()):
            page = self.states.widget(i)
            vertical = W.QSizePolicy.Preferred if i == index else W.QSizePolicy.Ignored
            page.setSizePolicy(W.QSizePolicy.Preferred, vertical)
        self.states.setSizePolicy(W.QSizePolicy.Preferred, W.QSizePolicy.Maximum)
        self.states.updateGeometry()

    def set_state(self, state):
        index = {"ready": 0, "recording": 1, "countdown": 1, "punch": 1, "done": 2}[state]
        self.states.setCurrentIndex(index)
        busy = state in ("recording", "countdown", "punch")
        for widget in self.settings_widgets:
            widget.setEnabled(not busy)
        if busy:
            self.fold_body.hide()   # keep the record controls in view
        else:
            self.fold_body.setVisible(self.fold_button.isChecked())
        self.fold_button.setEnabled(not busy)
        self.fold_hint.setEnabled(not busy)
        if state == "punch":
            self.rec_state.setText("◔ 預備中")
            theme.apply(self.rec_state, "color: #e9b853; font-weight: 700;")
            self.rec_left.setText("秒後開始錄音")
        else:
            theme.apply(self.rec_state, "color: #ff8a7a; font-weight: 700;")
        if state == "countdown":
            self.rec_state.setText("倒數")
            self.rec_left.setText("伴奏即將開始")

    def set_countdown(self, seconds):
        if seconds > 0:
            self.rec_state.setText("倒數")
            self.rec_time.setText(f"{seconds}")
        else:
            self.rec_state.setText("● 錄音中")

    def set_progress(self, seconds, left):
        if left < 0:
            return  # still counting in; keep the countdown number on screen
        minutes, rest = divmod(seconds, 60)
        self.rec_time.setText(f"{int(minutes):02}:{rest:04.1f}")
        if left >= 0:
            m, s = divmod(left, 60)
            self.rec_left.setText(f"伴奏剩 {int(m):02}:{s:04.1f}")

    def set_done(self, seconds, path, punches=0):
        minutes, rest = divmod(seconds, 60)
        extra = f" · 重錄 {punches} 次" if punches else ""
        self.done_label.setText(f"✓ 已錄 {int(minutes):02}:{rest:04.1f}{extra}")
        self.file_label.setText(f"檔案：{path}")
        self.undo_punch_button.setVisible(bool(punches))
        self.undo_hint.setVisible(bool(punches))
        self.undo_hint.setText(f"可連續復原 {punches} 次")
        self.set_state("done")

    def set_playing(self, playing):
        self.play_button.setText("Ⅱ  暫停" if playing else "▶  播放混音")

    def set_target(self, index, name, color, monitors=None):
        """Show the record target when the project has more than one track."""
        multi = monitors is not None
        self.target_box.setVisible(multi)
        number = index + 1
        self.record_button.setText(f"●  開始錄第 {number} 軌" if multi else "●  開始錄音")
        if not multi:
            return
        theme.apply(self.target_box, f"QFrame#targetBox {{ background: #1a2230; border: 1px solid {color};"
                                     " border-radius: 6px; }")
        self.target_label.setText(f"錄到：第 {number} 軌 · {name}")
        theme.apply(self.target_label, f"font-weight: 700; color: {color};")
        heard = " ＋ ".join(monitors) if monitors else "（只有麥克風）"
        self.monitor_label.setText(f"耳機會聽到：{heard}（靜音的軌不會播）")

    def set_punch_point(self, seconds):
        minutes, rest = divmod(max(0.0, seconds), 60)
        self.punch_button.setText(f"●  從 {int(minutes):02}:{rest:04.1f} 重錄到結尾")

    def set_punch_progress(self, preroll_left, timeline_seconds, backing_left):
        """During a punch-in: count down the preroll, then show the timeline time."""
        if preroll_left > 0:
            self.rec_state.setText("◔ 預備中")
            theme.apply(self.rec_state, "color: #e9b853; font-weight: 700;")
            self.rec_time.setText(f"{preroll_left:.1f}")
            self.rec_left.setText("秒後開始錄音")
            return
        self.rec_state.setText("● 重錄中")
        theme.apply(self.rec_state, "color: #ff8a7a; font-weight: 700;")
        minutes, rest = divmod(timeline_seconds, 60)
        self.rec_time.setText(f"{int(minutes):02}:{rest:04.1f}")
        if backing_left >= 0:
            m, s = divmod(backing_left, 60)
            self.rec_left.setText(f"伴奏剩 {int(m):02}:{s:04.1f}")

    # ---- settings fold
    def set_settings_expanded(self, expanded):
        if self.fold_button.isChecked() != expanded:
            self.fold_button.blockSignals(True)
            self.fold_button.setChecked(expanded)
            self.fold_button.blockSignals(False)
        self.fold_hint.setText("點擊收合 ▾" if expanded else "點擊展開 ▸")
        self.fold_body.setVisible(expanded)
        self.summary_row.setVisible(not expanded)
        self.settings_toggled.emit(expanded)

    def update_summary(self):
        def name(combo):
            return short_device(combo.currentText()) if combo.currentText() else "—"
        channel = self.channel_combo.currentData()
        parts = [f"輸入：{name(self.input_combo)}" + (f" · 聲道 {int(channel) + 1}" if channel is not None else ""),
                 f"耳機：{name(self.output_combo)}"]
        if self.latency_ms is not None:
            parts.append(f"延遲 {self.latency_ms:.1f} ms")
        parts.append(f"伴奏 {self.volume_slider.value()/10:.1f} dB")
        parts.append(f"倒數 {self.countdown_combo.currentText() or '—'}")
        self.summary.setText("　|　".join(parts))
        self.latency_warn.setVisible(self.latency_ms is None)

    def restore_hint(self):
        """Back to the level hint after a take (unless clipping was flagged)."""
        if not self.meter.clipped:
            self.clip_label.setText(LEVEL_HINT)
            theme.apply(self.clip_label, "color: #91a4b9;")

    def set_unavailable(self, message):
        message = message or ""
        self.unavailable.setText(message)
        self.unavailable.setVisible(bool(message))
        self.record_button.setEnabled(not message)
        self.rerecord_button.setEnabled(not message)
        self.punch_button.setEnabled(not message)
        self.calibrate_button.setEnabled(not message)


class NewProjectDialog(W.QDialog):
    """Pick the track-1 source; the mode is fixed for the project's lifetime."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("開始新專案")
        self.choice = None
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)
        title = W.QLabel("開始新專案")
        theme.apply(title, "font-size: 20px; font-weight: 700;")
        layout.addWidget(title)
        hint = W.QLabel("選擇第一軌的來源。模式建立後不會改變，要換模式請開新專案。")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        cards = W.QHBoxLayout()
        cards.setSpacing(14)
        self.cards = {}
        for key, heading, text, formats in (
                ("video", "匯入影片", "使用已經錄好的演奏影片。第一軌是影片原音，\n匯入伴奏後自動對齊前奏。", "可匯出：MP4、WAV、MP3"),
                ("record", "錄音", "戴耳機邊聽伴奏邊錄。先匯入伴奏，\n再選擇麥克風開始錄音；位移自動計算。", "可匯出：WAV、MP3")):
            card = W.QPushButton(f"{heading}\n\n{text}\n\n{formats}")
            card.setObjectName("modeCard")
            card.setCheckable(True)
            card.setMinimumSize(280, 190)
            card.clicked.connect(lambda checked=False, key=key: self.pick(key))
            card.setAccessibleName(heading)
            cards.addWidget(card)
            self.cards[key] = card
        layout.addLayout(cards)
        buttons = W.QHBoxLayout()
        buttons.addStretch()
        cancel = W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.next_button = W.QPushButton("下一步")
        self.next_button.setObjectName("primary")
        self.next_button.setEnabled(False)
        self.next_button.clicked.connect(self.accept)
        buttons.addWidget(self.next_button)
        layout.addLayout(buttons)

    def pick(self, key):
        self.choice = key
        for k, card in self.cards.items():
            card.setChecked(k == key)
        self.next_button.setEnabled(True)
        self.next_button.setText("下一步：選擇影片" if key == "video" else "下一步：匯入伴奏")


class PanDialog(W.QDialog):
    """Left/right position per track (and the backing), in its own window."""

    def __init__(self, rows, describe, parent=None):
        super().__init__(parent)
        self.setWindowTitle("聲道位置")
        self.setMinimumWidth(520)
        self.describe = describe
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 16)
        layout.setSpacing(10)
        title = W.QLabel("🎚 聲道位置")
        theme.apply(title, "font-size: 18px; font-weight: 700;")
        layout.addWidget(title)
        hint = W.QLabel("合奏時把各聲部稍微左右分開，聽起來更清楚。只影響播放與匯出，不影響錄音。")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        grid = W.QGridLayout()
        grid.setHorizontalSpacing(12)
        self.sliders = []
        for i, (name, color, pan) in enumerate(rows):
            label = W.QLabel(name)
            theme.apply(label, f"color: {color}; font-weight: 700;")
            grid.addWidget(label, i, 0)
            left = W.QLabel("L")
            left.setObjectName("muted")
            grid.addWidget(left, i, 1)
            slider = W.QSlider(QtCore.Qt.Horizontal)
            slider.setRange(-100, 100)
            slider.setValue(round(pan * 100))
            slider.setAccessibleName(f"{name} 聲道位置")
            grid.addWidget(slider, i, 2)
            right = W.QLabel("R")
            right.setObjectName("muted")
            grid.addWidget(right, i, 3)
            value = W.QLabel(describe(pan))
            value.setMinimumWidth(52)
            value.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            grid.addWidget(value, i, 4)
            slider.valueChanged.connect(lambda v, label=value: label.setText(self.describe(v / 100)))
            self.sliders.append(slider)
        grid.setColumnStretch(2, 1)
        layout.addLayout(grid)
        buttons = W.QHBoxLayout()
        center = W.QPushButton("全部置中")
        center.clicked.connect(lambda: [s.setValue(0) for s in self.sliders])
        buttons.addWidget(center)
        buttons.addStretch()
        cancel = W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        apply = W.QPushButton("套用")
        apply.setObjectName("primary")
        apply.clicked.connect(self.accept)
        buttons.addWidget(apply)
        layout.addLayout(buttons)

    def values(self):
        return [s.value() / 100 for s in self.sliders]


class CalibrationDialog(W.QDialog):
    """Measure output+input latency with clicks played into the microphone."""
    measure_requested = Signal()

    def __init__(self, current_ms=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("錄音延遲校正")
        self.result_ms = None
        self.setMinimumWidth(560)
        layout = W.QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        title = W.QLabel("錄音延遲校正")
        theme.apply(title, "font-size: 20px; font-weight: 700;")
        layout.addWidget(title)
        intro = W.QLabel("聲音送到耳機、再從麥克風收回來會有一點延遲。換了錄音介面或耳機時做一次，"
                         "程式會記住結果，之後每次錄音自動補償。")
        intro.setObjectName("muted")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        for n, heading, text in (
                ("1", "拿下耳機，放在麥克風前面", "使用跟錄音時同一個輸出（錄音介面的耳機孔），量到的延遲才一樣；房間保持安靜。"),
                ("2", "按「開始測量」", "程式會播放 8 聲節拍，同時用麥克風收音，約 5 秒。"),
                ("3", "確認結果後套用", "8 聲的結果很接近就代表準確；錄完仍可用伴奏位移手動微調。")):
            step = W.QLabel(f"<b>{n}.　{heading}</b><br><span style='color:#91a4b9'>{text}</span>")
            step.setWordWrap(True)
            step.setTextFormat(QtCore.Qt.RichText)
            layout.addWidget(step)
        self.result = W.QLabel("尚未測量" if current_ms is None else f"目前設定：{current_ms:.1f} ms")
        theme.apply(self.result, "font-size: 16px; font-weight: 600; color: #32d4ce;")
        self.result.setWordWrap(True)
        layout.addWidget(self.result)
        buttons = W.QHBoxLayout()
        self.measure_button = W.QPushButton("開始測量")
        self.measure_button.clicked.connect(self._measure)
        buttons.addWidget(self.measure_button)
        manual = W.QPushButton("手動輸入")
        manual.clicked.connect(self._manual)
        buttons.addWidget(manual)
        buttons.addStretch()
        cancel = W.QPushButton("取消")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        self.apply_button = W.QPushButton("套用")
        self.apply_button.setObjectName("primary")
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.accept)
        buttons.addWidget(self.apply_button)
        layout.addLayout(buttons)

    def _measure(self):
        self.measure_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.result.setText("測量中…請保持安靜")
        theme.apply(self.result, "font-size: 16px; font-weight: 600; color: #e9b853;")
        self.measure_requested.emit()

    def show_result(self, median, spread, found):
        self.result_ms = median
        self.result.setText(f"量到的延遲：{median:.1f} ms　（{found} 聲偵測到 · 誤差 ±{spread:.1f} ms）")
        theme.apply(self.result, "font-size: 16px; font-weight: 600; color: #32d4ce;")
        self.measure_button.setText("重新測量")
        self.measure_button.setEnabled(True)
        self.apply_button.setText(f"套用 {median:.1f} ms")
        self.apply_button.setEnabled(True)

    def show_error(self, text):
        self.result.setText(text)
        theme.apply(self.result, "font-size: 14px; font-weight: 600; color: #ff8a7a;")
        self.measure_button.setText("重新測量")
        self.measure_button.setEnabled(True)

    def _manual(self):
        value, ok = W.QInputDialog.getDouble(self, "手動輸入延遲", "延遲（ms）：",
                                            self.result_ms or 0.0, 0.0, 1000.0, 1)
        if ok:
            self.show_result(value, 0.0, 0)
            self.result.setText(f"手動設定：{value:.1f} ms")
