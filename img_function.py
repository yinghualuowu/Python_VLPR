from pathlib import Path

import cv2
import numpy as np

import img_math
import img_recognition as features

ROOT = Path(__file__).resolve().parent


def load_model(name, samples_dir, chinese=False):
    path = ROOT / name
    if path.is_file():
        return cv2.ml.SVM_load(str(path))

    samples, labels = [], []
    for folder in (ROOT / "train" / samples_dir).glob("*"):
        if not folder.is_dir():
            continue
        if chinese:
            if folder.name not in features.provinces[::2]:
                continue
            label = features.PROVINCE_START + features.provinces.index(folder.name) + 1
        elif len(folder.name) == 1:
            label = ord(folder.name)
        else:
            continue
        for file in folder.iterdir():
            if file.is_file():
                gray = cv2.cvtColor(img_math.img_read(file), cv2.COLOR_BGR2GRAY)
                samples.append(features.deskew(gray))
                labels.append(label)
    if not samples:
        raise FileNotFoundError(f"缺少 {name}，请恢复模型或解压 train/{samples_dir}.7z")
    model = cv2.ml.SVM_create()
    model.setKernel(cv2.ml.SVM_RBF)
    model.setType(cv2.ml.SVM_C_SVC)
    model.setC(1)
    model.setGamma(0.5)
    model.train(features.preprocess_hog(samples), cv2.ml.ROW_SAMPLE, np.int32(labels))
    model.save(str(path))
    return model


def preprocess(image):
    height, width = image.shape[:2]
    if width > features.MAX_WIDTH:
        size = features.MAX_WIDTH, max(1, height * features.MAX_WIDTH // width)
        image = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
    image = cv2.GaussianBlur(image, (5, 5), 0)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    top = cv2.morphologyEx(gray, cv2.MORPH_TOPHAT, np.ones((20, 20), np.uint8))
    _, binary = cv2.threshold(top, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    edges = cv2.Canny(binary, 100, 200)
    return image, clean_mask(edges, (4, 19))


def clean_mask(mask, size):
    kernel = np.ones(size, np.uint8)
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    return cv2.morphologyEx(closed, cv2.MORPH_OPEN, kernel)


def color_mask(image):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, (100, 110, 110), (130, 255, 255))
    yellow = cv2.inRange(hsv, (15, 55, 55), (50, 255, 255))
    green = cv2.inRange(hsv, (50, 50, 50), (100, 255, 255))
    return clean_mask(blue | yellow | green, (20, 20))


def split_characters(plate, color):
    gray = cv2.cvtColor(plate, cv2.COLOR_BGR2GRAY)
    if color != "blue":
        gray = cv2.bitwise_not(gray)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    rows = binary.sum(axis=1)
    peaks = img_math.find_waves((rows.min() + rows.mean()) / 2, rows)
    if not peaks:
        return []
    top, bottom = max(peaks, key=lambda p: p[1] - p[0])
    binary = binary[top + 1:bottom - 1]
    if not binary.size:
        return []
    columns = binary.sum(axis=0)
    peaks = img_math.find_waves((columns.min() + columns.mean()) / 5, columns)
    if len(peaks) < 7:
        return []
    widest = max(end - start for start, end in peaks)
    if peaks[0][0] == 0 and peaks[0][1] < widest / 3:
        peaks.pop(0)
    # 合并省份汉字中被分开的偏旁，再排除第二个字符后的圆点。
    width = 0
    for i, (start, end) in enumerate(peaks):
        width += end - start
        if width > widest * 0.6:
            break
    peaks[:i + 1] = [(peaks[0][0], end)]
    if len(peaks) < 7:
        return []
    start, end = peaks[2]
    if binary[:, start:end].mean() < 51:
        peaks.pop(2)
    return [binary[:, a:b] for a, b in peaks] if len(peaks) >= 7 else []


class CardPredictor:
    def __init__(self):
        self.latin = load_model("svm.dat", "chars2")
        self.chinese = load_model("svmchinese.dat", "charsChinese", chinese=True)

    def classify(self, part, chinese):
        size = features.SZ
        pad = abs(part.shape[1] - size) // 2
        padded = cv2.copyMakeBorder(part, 0, 0, pad, pad, cv2.BORDER_CONSTANT)
        digit = cv2.resize(padded, (size, size), interpolation=cv2.INTER_AREA)
        model = self.chinese if chinese else self.latin
        label = int(model.predict(features.preprocess_hog([digit]))[1][0, 0])
        return features.provinces[label - features.PROVINCE_START] if chinese else chr(label)

    def recognize(self, image, mask):
        for plate, color in img_math.candidates(image, mask):
            parts = split_characters(plate, color)
            chars = []
            for i, part in enumerate(parts):
                if part.mean() < 51:
                    continue
                char = self.classify(part, chinese=(i == 0))
                if char == "1" and i == len(parts) - 1 and part.shape[0] >= 7 * part.shape[1]:
                    continue
                chars.append(char)
            if chars:
                return "".join(chars), plate, color
        return "", None, None

    def predict(self, frame):
        image, edges = preprocess(frame)
        return edges, self.recognize(image, edges), self.recognize(image, color_mask(image))
