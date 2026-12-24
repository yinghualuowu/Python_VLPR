import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from main_VLPR import MainWindow, ROOT


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()
        self.window.show()

    def tearDown(self):
        self.window.close()
        self.wait_for(lambda: self.window.worker is None)

    def wait_for(self, condition):
        deadline = monotonic() + 10
        while not condition() and monotonic() < deadline:
            QTest.qWait(20)
        self.assertTrue(condition(), self.window.status.text())

    def test_image_and_invalid_file(self):
        window = self.window
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "车辆.jpg"
            path.write_bytes((ROOT / "test/Yes_img/1_1.jpg").read_bytes())
            window.start(str(path))
            self.wait_for(lambda: window.worker is None)
            self.assertIn("识别完成", window.status.text())
            self.assertIsNotNone(window.preview.source)
            for card in (window.shape, window.color):
                self.assertEqual(card.number.text(), "赣BC5580")
                self.assertEqual(card.color.text(), "蓝牌")
                self.assertIsNotNone(card.preview.source)
            window.toggle.click()
            self.assertTrue(window.toggle.isChecked())
            self.assertEqual(window.edges.ndim, 2)
            path.write_bytes(b"")
            window.start(str(path))
            self.wait_for(lambda: window.worker is None)
            self.assertIn("识别失败", window.status.text())
            self.assertFalse(window.toggle.isEnabled())
            self.assertIsNone(window.shape.preview.source)
            self.assertIsNone(window.color.preview.source)

    @patch("main_VLPR.cv2.VideoCapture")
    def test_camera_stop_and_close(self, capture):
        device = capture.return_value
        device.read.return_value = True, np.zeros((120, 320, 3), dtype=np.uint8)
        for action in (self.window.camera.click, self.window.close):
            self.window.camera.click()
            self.wait_for(lambda: self.window.edges is not None)
            self.assertEqual(self.window.shape.number.text(), "未识别到车牌")
            action()
            self.wait_for(lambda: self.window.worker is None)
            device.release.assert_called_once()
            device.release.reset_mock()
        self.assertFalse(self.window.isVisible())

    @patch("main_VLPR.cv2.VideoCapture")
    def test_unavailable_camera(self, capture):
        capture.return_value.isOpened.return_value = False
        self.window.camera.click()
        self.wait_for(lambda: self.window.worker is None)
        self.assertIn("无法打开摄像头", self.window.status.text())
        self.assertTrue(self.window.open_file.isEnabled())
        capture.return_value.release.assert_called_once()
