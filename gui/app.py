from __future__ import annotations

import csv
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from PySide6 import QtCore, QtGui, QtWidgets

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"


class Runner(QtCore.QObject):
    output = QtCore.Signal(str)
    finished = QtCore.Signal(int)

    def __init__(self, parent: Optional[QtCore.QObject] = None) -> None:
        super().__init__(parent)
        self._process: Optional[QtCore.QProcess] = None

    def run(self, cmd: list[str], cwd: Path) -> None:
        if self._process is not None:
            self._process.kill()

        self._process = QtCore.QProcess()
        self._process.setWorkingDirectory(str(cwd))
        self._process.readyReadStandardOutput.connect(self._read_stdout)
        self._process.readyReadStandardError.connect(self._read_stderr)
        self._process.finished.connect(self._on_finished)

        env = QtCore.QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONPATH", str(ROOT))
        env.insert("MPLCONFIGDIR", str(Path(os.environ.get("MPLCONFIGDIR", "/tmp/matplotlib"))))
        self._process.setProcessEnvironment(env)

        self.output.emit(f"$ {' '.join(cmd)}\n")
        self._process.start(cmd[0], cmd[1:])

    def _read_stdout(self) -> None:
        if self._process is None:
            return
        data = self._process.readAllStandardOutput().data().decode("utf-8", errors="replace")
        if data:
            self.output.emit(data)

    def _read_stderr(self) -> None:
        if self._process is None:
            return
        data = self._process.readAllStandardError().data().decode("utf-8", errors="replace")
        if data:
            self.output.emit(data)

    def _on_finished(self, code: int) -> None:
        self.output.emit(f"\n[process exited with code {code}]\n")
        self.finished.emit(code)


class CsvTable(QtWidgets.QTableWidget):
    def __init__(self, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(parent)
        self.setColumnCount(0)
        self.setRowCount(0)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)

    def load_csv(self, path: Path) -> None:
        if not path.exists():
            self.setRowCount(0)
            self.setColumnCount(0)
            return

        with path.open() as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            self.setRowCount(0)
            self.setColumnCount(0)
            return

        headers = rows[0]
        data = rows[1:]

        self.setColumnCount(len(headers))
        self.setHorizontalHeaderLabels(headers)
        self.setRowCount(len(data))

        for r, row in enumerate(data):
            for c, value in enumerate(row):
                item = QtWidgets.QTableWidgetItem(value)
                self.setItem(r, c, item)


class ImagePanel(QtWidgets.QWidget):
    def __init__(self, title: str, image_path: Path, parent: Optional[QtWidgets.QWidget] = None) -> None:
        super().__init__(parent)
        self._image_path = image_path

        layout = QtWidgets.QVBoxLayout(self)
        label = QtWidgets.QLabel(title)
        label.setStyleSheet("font-weight: 600; font-size: 14px;")
        self._image = QtWidgets.QLabel("No image yet")
        self._image.setAlignment(QtCore.Qt.AlignCenter)
        self._image.setMinimumHeight(220)
        self._image.setStyleSheet("border: 1px solid #2c2c2c; background: #111; color: #bbb;")

        layout.addWidget(label)
        layout.addWidget(self._image, 1)

    def refresh(self) -> None:
        if not self._image_path.exists():
            self._image.setText("No image yet")
            self._image.setPixmap(QtGui.QPixmap())
            return

        pixmap = QtGui.QPixmap(str(self._image_path))
        if pixmap.isNull():
            self._image.setText("Failed to load image")
            return

        scaled = pixmap.scaled(self._image.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        self._image.setPixmap(scaled)

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        super().resizeEvent(event)
        self.refresh()


class Dashboard(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Fault-Resilient Kyber NTT Dashboard")
        self.resize(1200, 720)

        self._runner = Runner()
        self._runner.output.connect(self._append_log)
        self._runner.finished.connect(self._on_process_finished)

        central = QtWidgets.QWidget()
        self.setCentralWidget(central)

        root_layout = QtWidgets.QVBoxLayout(central)
        header = QtWidgets.QLabel("Fault-Resilient Kyber NTT — Test & Benchmark Dashboard")
        header.setStyleSheet("font-size: 20px; font-weight: 700;")
        root_layout.addWidget(header)

        self.tabs = QtWidgets.QTabWidget()
        root_layout.addWidget(self.tabs, 1)

        self._build_tests_tab()
        self._build_fault_tab()
        self._build_bench_tab()
        self._build_results_tab()

        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(5000)
        self.log.setStyleSheet("background: #0f0f0f; color: #d7d7d7;")
        root_layout.addWidget(self.log, 0)

        self.status = QtWidgets.QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

    def _build_tests_tab(self) -> None:
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)

        desc = QtWidgets.QLabel("Run Python + C tests using run_tests.sh")
        layout.addWidget(desc)

        btn = QtWidgets.QPushButton("Run Tests")
        btn.clicked.connect(self._run_tests)
        layout.addWidget(btn)
        layout.addStretch(1)

        self.tabs.addTab(tab, "Tests")

    def _build_fault_tab(self) -> None:
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)

        form = QtWidgets.QFormLayout()
        self.trials = QtWidgets.QSpinBox()
        self.trials.setRange(1, 50000)
        self.trials.setValue(500)
        self.seed = QtWidgets.QSpinBox()
        self.seed.setRange(0, 999999)
        self.seed.setValue(1337)

        form.addRow("Trials", self.trials)
        form.addRow("Seed", self.seed)
        layout.addLayout(form)

        btn = QtWidgets.QPushButton("Run Fault Injection")
        btn.clicked.connect(self._run_fault_injection)
        layout.addWidget(btn)

        self.fault_table = CsvTable()
        layout.addWidget(self.fault_table, 1)

        self.tabs.addTab(tab, "Fault Injection")

    def _build_bench_tab(self) -> None:
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(tab)

        desc = QtWidgets.QLabel("Run Python + C benchmarks and generate plots")
        layout.addWidget(desc)

        btn = QtWidgets.QPushButton("Run Benchmarks")
        btn.clicked.connect(self._run_benchmarks)
        layout.addWidget(btn)

        grid = QtWidgets.QGridLayout()
        self.py_table = CsvTable()
        self.c_table = CsvTable()
        grid.addWidget(QtWidgets.QLabel("Python Benchmark"), 0, 0)
        grid.addWidget(QtWidgets.QLabel("C Benchmark"), 0, 1)
        grid.addWidget(self.py_table, 1, 0)
        grid.addWidget(self.c_table, 1, 1)
        layout.addLayout(grid, 1)

        self.tabs.addTab(tab, "Benchmarks")

    def _build_results_tab(self) -> None:
        tab = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(tab)

        self.py_plot = ImagePanel("Python Overhead", RESULTS_DIR / "python_overhead.png")
        self.c_plot = ImagePanel("C Overhead", RESULTS_DIR / "c_overhead.png")

        layout.addWidget(self.py_plot, 1)
        layout.addWidget(self.c_plot, 1)

        self.tabs.addTab(tab, "Plots")

    def _append_log(self, text: str) -> None:
        self.log.appendPlainText(text.rstrip("\n"))

    def _set_busy(self, busy: bool, message: str) -> None:
        self.status.showMessage(message)
        self.tabs.setEnabled(not busy)

    def _run_tests(self) -> None:
        self._set_busy(True, "Running tests...")
        self._runner.run(["/bin/bash", "run_tests.sh"], ROOT)

    def _run_fault_injection(self) -> None:
        self._set_busy(True, "Running fault injection...")
        cmd = [
            sys.executable,
            "scripts/fault_inject.py",
            "--trials",
            str(self.trials.value()),
            "--seed",
            str(self.seed.value()),
        ]
        self._runner.run(cmd, ROOT)

    def _run_benchmarks(self) -> None:
        self._set_busy(True, "Running benchmarks...")
        self._runner.run(["/bin/bash", "run_benchmarks.sh"], ROOT)

    def _on_process_finished(self, code: int) -> None:
        self._set_busy(False, f"Completed with code {code}")
        self._refresh_results()

    def _refresh_results(self) -> None:
        self.fault_table.load_csv(RESULTS_DIR / "fault_injection.csv")
        self.py_table.load_csv(RESULTS_DIR / "bench_python.csv")
        self.c_table.load_csv(RESULTS_DIR / "bench_c.csv")
        self.py_plot.refresh()
        self.c_plot.refresh()


def main() -> None:
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")

    palette = QtGui.QPalette()
    palette.setColor(QtGui.QPalette.Window, QtGui.QColor("#0c0c0c"))
    palette.setColor(QtGui.QPalette.WindowText, QtGui.QColor("#eaeaea"))
    palette.setColor(QtGui.QPalette.Base, QtGui.QColor("#121212"))
    palette.setColor(QtGui.QPalette.AlternateBase, QtGui.QColor("#1b1b1b"))
    palette.setColor(QtGui.QPalette.Text, QtGui.QColor("#eaeaea"))
    palette.setColor(QtGui.QPalette.Button, QtGui.QColor("#1e1e1e"))
    palette.setColor(QtGui.QPalette.ButtonText, QtGui.QColor("#eaeaea"))
    palette.setColor(QtGui.QPalette.Highlight, QtGui.QColor("#00a0ff"))
    palette.setColor(QtGui.QPalette.HighlightedText, QtGui.QColor("#0c0c0c"))
    app.setPalette(palette)

    win = Dashboard()
    win.show()
    win._refresh_results()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
