# -*- coding: utf-8 -*-
__author__ = "樱花落舞"

import sys
from pathlib import Path
from time import monotonic

import cv2
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QFrame, QHBoxLayout, QLabel, QMainWindow,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from img_function import CardPredictor, ROOT
from img_math import img_read


class RecognitionThread(QThread):
    preview = pyqtSignal(object)
    result = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, path=None):
        super().__init__()
        self.path = path

    def run(self):
        try:
            predictor = CardPredictor()
            if self.path:
                frame = img_read(self.path)
                self.preview.emit(frame)
                self.result.emit(predictor.predict(frame))
            else:
                self.capture(predictor)
        except Exception as exc:
            self.failed.emit(str(exc))

    def capture(self, predictor):
        camera = cv2.VideoCapture(0)
        try:
            if not camera.isOpened():
                raise RuntimeError("无法打开摄像头，请检查设备及访问权限")
            next_scan = 0
            while not self.isInterruptionRequested():
                ok, frame = camera.read()
                if not ok:
                    raise RuntimeError("摄像头画面读取失败")
                self.preview.emit(frame)
                if monotonic() >= next_scan:
                    self.result.emit(predictor.predict(frame))
                    next_scan = monotonic() + 1
                self.msleep(30)
        finally:
            camera.release()


class Preview(QLabel):
    def __init__(self):
        super().__init__()
        self.source = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def display(self, frame):
        if frame is None:
            self.source = None
            self.clear()
            return
        fmt = QImage.Format.Format_Grayscale8 if frame.ndim == 2 else QImage.Format.Format_BGR888
        height, width = frame.shape[:2]
        image = QImage(frame.tobytes(), width, height, width * (1 if frame.ndim == 2 else 3), fmt)
        self.source = QPixmap.fromImage(image)
        self.fit()

    def fit(self):
        if self.source:
            self.setPixmap(self.source.scaled(
                self.size(), Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()


class PlateCard(QFrame):
    COLORS = {"blue": ("蓝牌", "#2563eb"), "yellow": ("黄牌", "#a55b00"),
              "green": ("绿牌", "#00865f")}

    def __init__(self, title):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        header = QHBoxLayout()
        header.addWidget(QLabel(title))
        self.color = QLabel()
        header.addWidget(self.color, 0, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(header)
        self.preview = Preview()
        self.preview.setStyleSheet("background: #f2f5fa; border-radius: 8px")
        layout.addWidget(self.preview, 1)
        self.number = QLabel()
        layout.addWidget(self.number)
        self.reset()

    def reset(self):
        self.display("", None, None)
        self.number.setText("等待识别")

    def display(self, text, plate, color):
        self.preview.display(plate)
        name, ink = self.COLORS.get(color, ("", "#64748b"))
        self.color.setText(name)
        self.color.setStyleSheet(f"color: {ink}; font-weight: bold")
        self.number.setText(text or "未识别到车牌")
        self.number.setStyleSheet("font-size: 27px; font-weight: bold" if text else "color: #64748b")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.worker = None
        self.closing = False
        self.frame = self.edges = None
        self.setWindowTitle("VLPR · 车牌识别")
        self.resize(1060, 680)
        self.setMinimumSize(760, 480)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 22, 24, 16)
        layout.setSpacing(16)
        toolbar = QHBoxLayout()
        title = QLabel("车牌识别")
        title.setStyleSheet("font-size: 24px; font-weight: bold")
        toolbar.addWidget(title)
        toolbar.addStretch()
        self.toggle = QPushButton("查看预处理")
        self.toggle.setCheckable(True)
        self.toggle.setEnabled(False)
        self.toggle.toggled.connect(self.refresh)
        self.camera = QPushButton("开启摄像头")
        self.camera.clicked.connect(self.toggle_camera)
        self.open_file = QPushButton("打开图片")
        self.open_file.setObjectName("primary")
        self.open_file.setShortcut("Ctrl+O")
        self.open_file.clicked.connect(self.choose_file)
        for button in (self.toggle, self.camera, self.open_file):
            toolbar.addWidget(button)
        layout.addLayout(toolbar)
        body = QHBoxLayout()
        body.setSpacing(16)
        self.preview = Preview()
        self.preview.setStyleSheet("background: #142237; color: #c1cee1; border-radius: 12px")
        self.preview.setText("打开图片或开启摄像头，开始识别")
        body.addWidget(self.preview, 2)
        cards = QVBoxLayout()
        self.shape = PlateCard("形状定位")
        self.color = PlateCard("颜色定位")
        cards.addWidget(self.shape)
        cards.addWidget(self.color)
        body.addLayout(cards, 1)
        layout.addLayout(body, 1)
        self.status = QLabel("就绪    ·    Ctrl+O 打开图片")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setStyleSheet("color: #53657e")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setStyleSheet("""
            QMainWindow { background: #eef2f8 }
            QWidget { font: 15px "Microsoft YaHei UI"; color: #16243a }
            QFrame#card { background: white; border-radius: 12px }
            QPushButton { background: white; padding: 10px 18px; border-radius: 7px }
            QPushButton:hover { background: #dbe7fa }
            QPushButton#primary, QPushButton:checked { background: #215dd4; color: white }
            QPushButton#primary:hover { background: #1548ac }
            QPushButton:disabled, QPushButton#primary:disabled { background: #e1e7f0; color: #758398 }
        """)

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择车辆图片", str(ROOT / "test"), "图片 (*.jpg *.jpeg *.png *.bmp *.webp)"
        )
        if path:
            self.start(path)

    def toggle_camera(self):
        if self.worker:
            self.camera.setEnabled(False)
            self.camera.setText("正在停止…")
            self.worker.requestInterruption()
        else:
            self.start()

    def start(self, path=None):
        self.frame = self.edges = None
        self.toggle.setChecked(False)
        self.toggle.setEnabled(False)
        self.preview.display(None)
        self.shape.reset()
        self.color.reset()
        self.open_file.setEnabled(False)
        self.camera.setEnabled(path is None)
        self.camera.setText("停止摄像头" if path is None else "开启摄像头")
        self.status.setText("正在打开摄像头…" if path is None else "正在识别…")
        self.worker = RecognitionThread(path)
        self.worker.preview.connect(self.show_frame)
        self.worker.result.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.finished.connect(self.finish)
        self.worker.start()

    def show_frame(self, frame):
        self.frame = frame
        if not self.toggle.isChecked():
            self.preview.display(frame)

    def refresh(self):
        processed = self.toggle.isChecked()
        self.toggle.setText("查看原图" if processed else "查看预处理")
        self.preview.display(self.edges if processed else self.frame)

    def show_result(self, result):
        self.edges, shape, color = result
        self.shape.display(*shape)
        self.color.display(*color)
        self.toggle.setEnabled(True)
        if self.toggle.isChecked():
            self.refresh()
        path = self.worker.path
        self.status.setText(f"识别完成    ·    {Path(path).name}" if path else "摄像头识别中")

    def show_error(self, error):
        self.status.setText(f"识别失败    ·    {error}")
        if self.frame is None:
            self.preview.setText("请重新选择图片或检查摄像头")

    def finish(self):
        if self.worker.isInterruptionRequested():
            self.status.setText("已停止")
        self.worker.deleteLater()
        self.worker = None
        self.open_file.setEnabled(True)
        self.camera.setEnabled(True)
        self.camera.setText("开启摄像头")
        if self.closing:
            self.close()

    def closeEvent(self, event):
        if self.worker:
            self.closing = True
            self.worker.requestInterruption()
            self.setEnabled(False)
            event.ignore()
        else:
            super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
