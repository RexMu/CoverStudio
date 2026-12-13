"""Application QSS stylesheet and theme resolution."""
from __future__ import annotations

from . import theme
from .branding import asset_path

STYLE = """
QWidget { background: transparent; color: #e5edf7; font-family: 'Segoe UI', 'PingFang TC', 'Microsoft JhengHei UI', 'Noto Sans CJK TC'; font-size: 13px; }
QMainWindow { background: qradialgradient(cx:0.3, cy:-0.15, radius:1.1, fx:0.3, fy:-0.15, stop:0 #1a3046, stop:0.55 #0e1a28, stop:1 #0a121c); }
QDialog, QMessageBox, QMenu, QInputDialog, QFileDialog, QComboBoxPrivateContainer { background: #101923; }
QFrame#card, QGroupBox, QFrame#headerBar { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1b2c40, stop:1 #142232); border: 1px solid #22354b; border-top-color: #2e4862; border-bottom-color: #0b1520; border-radius: 10px; }
QGroupBox { margin-top: 12px; padding: 12px 10px 8px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
QLabel { background: transparent; }
QLabel#title { font-size: 15px; font-weight: 700; }
QLabel#muted { color: #91a4b9; font-size: 12px; }
QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #22364c, stop:1 #1a2a3d); border: 1px solid #2b4058; border-top-color: #3a5774; border-bottom-color: #0b141e; border-radius: 7px; padding: 7px 12px; }
QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2c465f, stop:1 #223851); }
QPushButton:pressed { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #15222f, stop:1 #1b2b3d); border-top-color: #0b141e; border-bottom-color: #2b4058; }
QPushButton:disabled { color: #617386; background: #15222f; border-color: #1b2b3d; }
QPushButton#primary, QPushButton#cta { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4fe0d8, stop:1 #22b3ad); color: #06201f; border: 1px solid #128580; border-top-color: #8ff0ea; border-bottom-color: #0e6d69; font-weight: 700; }
QPushButton#cta { padding: 8px 18px; border-radius: 8px; }
QPushButton#primary:disabled, QPushButton#cta:disabled { background: #15222f; color: #617386; border-color: #1b2b3d; }
QFrame#headerBar QPushButton { padding: 6px 9px; }
QPushButton#iconButton { min-width: 18px; max-width: 18px; padding: 7px 8px; border-radius: 15px; font-weight: 700; }
QPushButton#primary:hover, QPushButton#cta:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #63e8e0, stop:1 #2bc0b9); }
QPushButton#danger { color: #ffb5ac; }
QPushButton:checked { background: #31546b; border-color: #32d4ce; }
QDoubleSpinBox, QSpinBox, QComboBox { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #1a2a3b; border-top-color: #050c14; border-bottom-color: #25384e; border-radius: 5px; padding: 2px 4px; min-height: 22px; }
QDoubleSpinBox, QSpinBox { padding-right: 18px; }
QDoubleSpinBox::up-button, QSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 17px; border-left: 1px solid #3c526b; border-top-right-radius: 4px; background: #1a2b3c; }
QDoubleSpinBox::down-button, QSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 17px; border-left: 1px solid #3c526b; border-top: 1px solid #2c3f53; border-bottom-right-radius: 4px; background: #1a2b3c; }
QDoubleSpinBox::up-button:hover, QSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover, QSpinBox::down-button:hover { background: #2a4054; }
QDoubleSpinBox::up-button:pressed, QSpinBox::up-button:pressed, QDoubleSpinBox::down-button:pressed, QSpinBox::down-button:pressed { background: #31546b; }
QDoubleSpinBox::up-arrow, QSpinBox::up-arrow { image: url("@UP@"); width: 9px; height: 6px; }
QDoubleSpinBox::up-arrow:disabled, QSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:off, QSpinBox::up-arrow:off { image: url("@UPD@"); }
QDoubleSpinBox::down-arrow, QSpinBox::down-arrow { image: url("@DOWN@"); width: 9px; height: 6px; }
QDoubleSpinBox::down-arrow:disabled, QSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:off, QSpinBox::down-arrow:off { image: url("@DOWND@"); }
QToolButton#info { background: transparent; color: #8fb4cc; border: 1px solid #56738b; border-radius: 10px; font-weight: 700; font-size: 11px; }
QToolButton#info:hover { color: #0b2a30; background: #32d4ce; border-color: #32d4ce; }
QFrame#infoPopup { background: #1b2e40; border: 1px solid #43657e; border-radius: 8px; }
QLabel#infoText { color: #dbe7f2; font-size: 12px; }
QPushButton#preset { padding: 6px 12px; border-radius: 14px; }
QPushButton#preset:checked { background: #24bdb9; color: #082b32; border-color: #24bdb9; font-weight: 700; }
QLabel#presetCustom { color: #617386; padding: 0 6px; }
QLabel#presetCustom:enabled { color: #e9b853; font-weight: 600; }
QPushButton#record { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff6f64, stop:1 #d6433a); color: #ffffff; border: 1px solid #9e2a23; border-top-color: #ff9a91; border-radius: 10px; padding: 13px; font-size: 16px; font-weight: 700; }
QPushButton#record:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ff8177, stop:1 #e0463c); }
QPushButton#record:disabled { background: #4a3134; color: #a99; }
QPushButton#stopRecord { background: #2b3b4d; color: #ffffff; border: 1px solid #ff8a7a; border-radius: 8px; padding: 13px; font-size: 16px; font-weight: 700; }
QPushButton#modeCard { text-align: left; padding: 16px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #1b2c40, stop:1 #142232); border: 1px solid #304359; border-radius: 10px; font-size: 13px; }
QPushButton#modeCard:checked { background: #17333a; border: 2px solid #32d4ce; }
QLabel#modeBadge { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #1a2a3b; border-top-color: #050c14; border-bottom-color: #25384e; border-radius: 13px; padding: 5px 12px; font-weight: 600; color: #32d4ce; }
QPushButton#editButton { background: #17333a; border: 1px solid #24bdb9; font-weight: 700; }
QPushButton#editButton:hover { background: #1d4249; }
QPushButton#themeButton { border-radius: 16px; padding: 7px 14px; }
QSplitter::handle { background: #1a2a3b; margin: 6px 2px; border-radius: 2px; }
QSplitter::handle:hover { background: #2ac5bf; }
QToolButton#section { background: transparent; border: none; font-weight: 600; padding: 4px 2px; text-align: left; }
QToolButton#section:hover { color: #32d4ce; }
QWidget#effectHead, QWidget#effectBody { background: transparent; }
QToolButton#effectArrow { background: transparent; border: none; color: #b4c5d5; border-radius: 4px; }
QToolButton#effectArrow:hover { background: #2a4054; }
QWidget#effectBody QLabel:disabled, QWidget#effectBody QDoubleSpinBox:disabled { color: #75889b; }
QComboBox QAbstractItemView { background: #192d40; selection-background-color: #28646a; }
QSlider::groove:horizontal { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #050c14; height: 5px; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #2ac5bf; border-radius: 2px; }
QSlider::handle:horizontal { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 #c7d4e0); border: 1px solid #0b141e; width: 13px; margin: -6px 0; border-radius: 7px; }
QCheckBox { background: transparent; spacing: 7px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #2b4058; border-top-color: #050c14; border-radius: 4px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); }
QCheckBox::indicator:checked { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4fe0d8, stop:1 #22b3ad); border-color: #128580; }
QListWidget { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); border: 1px solid #1a2a3b; border-top-color: #050c14; border-radius: 6px; }
QListWidget::item { padding: 6px; }
QListWidget::item:selected { background: #25485b; }
QProgressBar { border: 1px solid #1a2a3b; height: 8px; border-radius: 4px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0a121d, stop:1 #0d1724); }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4fe0d8, stop:1 #22b3ad); border-radius: 4px; }
QScrollArea { border: none; }
QToolButton { background: transparent; border: 1px solid transparent; border-radius: 5px; padding: 1px 4px; }
QToolButton:hover { background: #2c465f; border-color: #2b4058; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:vertical, QScrollBar::handle:horizontal { background: #2b4058; border-radius: 3px; min-height: 24px; min-width: 24px; }
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover { background: #3a5774; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { background: transparent; border: none; width: 0; height: 0; }
QStatusBar { color: #9db0c4; }
QToolTip { background: #253d51; color: #eff7ff; border: 1px solid #527084; }
"""


def style_sheet():
    """STYLE with absolute arrow-image paths (works from source and the EXE)."""
    sheet = STYLE
    for token, name in (("@UP@", "spin-up.png"), ("@UPD@", "spin-up-disabled.png"),
                        ("@DOWN@", "spin-down.png"), ("@DOWND@", "spin-down-disabled.png")):
        sheet = sheet.replace(token, asset_path(name).as_posix())
    return theme.css(sheet)
