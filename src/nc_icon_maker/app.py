from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QSettings, Qt, QThreadPool, Signal, Slot
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .converter import ICON_SIZES, SUPPORTED_SUFFIXES, convert_image, output_path


class DropZone(QFrame):
    files_dropped = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.setObjectName("dropZone")
        self.setFixedHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        title = QLabel("Drop PNG, SVG, or WebP files here")
        title.setObjectName("dropTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("or use Add images / Add folder below")
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addStretch()

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls()]
        files: list[Path] = []
        for path in paths:
            if path.is_dir():
                files.extend(sorted(path.iterdir()))
            elif path.suffix.lower() in SUPPORTED_SUFFIXES:
                files.append(path)
        if files:
            self.files_dropped.emit(files)
        event.acceptProposedAction()


class WorkerSignals(QObject):
    item_done = Signal(str, bool, str)
    finished = Signal()


class ConversionWorker(QRunnable):
    def __init__(self, sources: list[Path], folder: Path) -> None:
        super().__init__()
        self.sources = sources
        self.folder = folder
        self.signals = WorkerSignals()

    @Slot()
    def run(self) -> None:
        for source in self.sources:
            try:
                destination = output_path(source, self.folder)
                convert_image(source, destination)
                self.signals.item_done.emit(str(source), True, destination.name)
            except Exception as exc:
                self.signals.item_done.emit(str(source), False, str(exc))
        self.signals.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("NC", "Icon Maker")
        self.sources: list[Path] = []
        saved_output = self.settings.value("directories/output", "", type=str)
        self.output_folder: Path | None = Path(saved_output) if saved_output and Path(saved_output).is_dir() else None
        self.completed = 0
        self.failures = 0
        self.setWindowTitle("Icon Maker")
        self.resize(720, 740)
        self.setMinimumSize(600, 680)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        heading = QLabel("Icon Maker")
        heading.setObjectName("heading")
        subheading = QLabel("Convert PNG, SVG, and WebP images to Windows icons.")
        subheading.setObjectName("muted")
        layout.addWidget(heading)
        layout.addWidget(subheading)

        self.drop_zone = DropZone()
        self.drop_zone.files_dropped.connect(self.add_sources)
        layout.addWidget(self.drop_zone)

        add_row = QHBoxLayout()
        add_files = QPushButton("Add images")
        add_files.clicked.connect(self.pick_files)
        add_folder = QPushButton("Add folder")
        add_folder.clicked.connect(self.pick_source_folder)
        clear = QPushButton("Clear list")
        clear.setObjectName("secondary")
        clear.clicked.connect(self.clear_sources)
        add_row.addWidget(add_files)
        add_row.addWidget(add_folder)
        add_row.addStretch()
        add_row.addWidget(clear)
        layout.addLayout(add_row)

        self.count_label = QLabel("Jobs · 0 images")
        self.count_label.setObjectName("section")
        layout.addWidget(self.count_label)
        self.jobs = QListWidget()
        self.jobs.setMinimumHeight(120)
        layout.addWidget(self.jobs, 1)

        output_row = QHBoxLayout()
        output_text = QVBoxLayout()
        output_title = QLabel("Output folder")
        output_title.setObjectName("section")
        self.output_label = QLabel(str(self.output_folder) if self.output_folder else "Not selected")
        self.output_label.setObjectName("muted")
        self.output_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        output_text.addWidget(output_title)
        output_text.addWidget(self.output_label)
        choose_output = QPushButton("Choose folder")
        choose_output.clicked.connect(self.pick_output_folder)
        output_row.addLayout(output_text, 1)
        output_row.addWidget(choose_output)
        layout.addLayout(output_row)

        size_text = "Embedded sizes  ·  " + "  /  ".join(f"{size}px" for size in ICON_SIZES)
        sizes = QLabel(size_text)
        sizes.setObjectName("muted")
        layout.addWidget(sizes)

        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)

        self.run_button = QPushButton("Run conversion")
        self.run_button.setObjectName("primary")
        self.run_button.setMinimumHeight(48)
        self.run_button.clicked.connect(self.run_conversion)
        layout.addWidget(self.run_button)

        self.status = QLabel("Ready")
        self.status.setObjectName("muted")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)

    @Slot(list)
    def add_sources(self, paths: list[Path]) -> None:
        known = {path.resolve() for path in self.sources}
        for path in paths:
            if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES and path.resolve() not in known:
                self.sources.append(path)
                self.jobs.addItem(path.name)
                known.add(path.resolve())
        self.count_label.setText(f"Jobs · {len(self.sources)} image{'s' if len(self.sources) != 1 else ''}")
        self.status.setText("Ready")

    def pick_files(self) -> None:
        start = self._saved_directory("directories/source")
        patterns = " ".join(f"*{suffix}" for suffix in sorted(SUPPORTED_SUFFIXES))
        names, _ = QFileDialog.getOpenFileNames(self, "Choose images", start, f"Supported images ({patterns})")
        paths = [Path(name) for name in names]
        if paths:
            self._remember_directory("directories/source", paths[0].parent)
            self.add_sources(paths)

    def pick_source_folder(self) -> None:
        start = self._saved_directory("directories/source")
        name = QFileDialog.getExistingDirectory(self, "Choose a folder of images", start)
        if name:
            folder = Path(name)
            self._remember_directory("directories/source", folder)
            self.add_sources(sorted(folder.iterdir()))

    def pick_output_folder(self) -> None:
        start = self._saved_directory("directories/output")
        name = QFileDialog.getExistingDirectory(self, "Choose output folder", start)
        if name:
            self.output_folder = Path(name)
            self._remember_directory("directories/output", self.output_folder)
            self.output_label.setText(name)

    def _saved_directory(self, key: str) -> str:
        saved = self.settings.value(key, "", type=str)
        return saved if saved and Path(saved).is_dir() else str(Path.home())

    def _remember_directory(self, key: str, folder: Path) -> None:
        self.settings.setValue(key, str(folder.resolve()))

    def clear_sources(self) -> None:
        self.sources.clear()
        self.jobs.clear()
        self.count_label.setText("Jobs · 0 images")
        self.status.setText("Ready")

    def run_conversion(self) -> None:
        if not self.sources:
            QMessageBox.information(self, "No jobs", "Add at least one PNG, SVG, or WebP image first.")
            return
        if self.output_folder is None:
            QMessageBox.information(self, "Choose an output folder", "Select where the ICO files should be saved.")
            return

        self.completed = 0
        self.failures = 0
        self.progress.setRange(0, len(self.sources))
        self.progress.setValue(0)
        self.progress.show()
        self.run_button.setEnabled(False)
        self.status.setText("Converting…")
        worker = ConversionWorker(self.sources.copy(), self.output_folder)
        worker.signals.item_done.connect(self.on_item_done)
        worker.signals.finished.connect(self.on_finished)
        QThreadPool.globalInstance().start(worker)

    @Slot(str, bool, str)
    def on_item_done(self, source: str, success: bool, message: str) -> None:
        self.completed += 1
        self.failures += int(not success)
        self.progress.setValue(self.completed)
        index = self.sources.index(Path(source))
        prefix = "✓" if success else "✕"
        self.jobs.item(index).setText(f"{prefix}  {Path(source).name} — {message}")

    @Slot()
    def on_finished(self) -> None:
        self.run_button.setEnabled(True)
        made = self.completed - self.failures
        self.status.setText(f"Done · {made} icon{'s' if made != 1 else ''} created" + (f", {self.failures} failed" if self.failures else ""))


STYLESHEET = """
QWidget { background: #101319; color: #eef1f6; font-family: "Segoe UI"; font-size: 14px; }
QLabel#heading { font-size: 30px; font-weight: 700; }
QLabel#section { font-size: 14px; font-weight: 650; color: #f7f8fb; }
QLabel#muted { color: #929aaa; }
QFrame#dropZone { border: 2px dashed #48546a; border-radius: 14px; background: #151a22; }
QFrame#dropZone:hover { border-color: #6e8dff; background: #171e2a; }
QLabel#dropTitle { font-size: 19px; font-weight: 650; background: transparent; }
QPushButton { background: #252c38; border: 1px solid #354052; border-radius: 8px; padding: 9px 16px; font-weight: 600; }
QPushButton:hover { background: #303a49; }
QPushButton#secondary { background: transparent; color: #aab2c1; }
QPushButton#primary { background: #6d7cff; border: none; color: white; font-size: 15px; }
QPushButton#primary:hover { background: #7d8aff; }
QPushButton:disabled { background: #343a49; color: #777f90; }
QListWidget { background: #151a22; border: 1px solid #293141; border-radius: 10px; padding: 6px; outline: none; }
QListWidget::item { padding: 8px; border-radius: 5px; }
QListWidget::item:selected { background: #29344b; }
QProgressBar { border: none; border-radius: 3px; background: #252b36; height: 6px; }
QProgressBar::chunk { border-radius: 3px; background: #6d7cff; }
"""


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Icon Maker")
    app.setStyleSheet(STYLESHEET)
    window = MainWindow()
    window.show()
    raise SystemExit(app.exec())
