import cv2
import numpy as np


def img_read(filename):
    data = np.fromfile(filename, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise ValueError("图片为空或格式无法识别")
    return image


def rectify(image, rect):
    center, (width, height), angle = rect
    if width < height:
        width, height = height, width
        angle += 90
    angle = (angle + 90) % 180 - 90
    # 将车牌中心直接映射到输出区域，避免旋转整幅图像。
    size = round(width + 5), round(height + 5)
    matrix = cv2.getRotationMatrix2D(center, angle, 1)
    matrix[:, 2] += np.array(size) / 2 - center
    return cv2.warpAffine(image, matrix, size)


def refine(plate):
    hsv = cv2.cvtColor(plate, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    for color, low, high in (("yellow", 12, 34), ("green", 36, 99), ("blue", 100, 124)):
        mask = (h >= low) & (h <= high) & (s > 34)
        if mask.mean() < 0.5:
            continue
        if color == "green":  # 渐变背景保留完整区域
            return plate, color
        mask &= v > 46
        for _ in range(2):
            rows = np.flatnonzero(mask.mean(axis=1) > 0.8)
            cols = np.flatnonzero(mask.sum(axis=0) > mask.shape[0] - 21)
            ys = slice(rows[0], rows[-1]) if rows.size > 1 else slice(None)
            xs = slice(cols[0], cols[-1]) if cols.size > 1 else slice(None)
            plate, mask = plate[ys, xs], mask[ys, xs]
            if rows.size > 1 and cols.size > 1:
                break
        return plate, color


def candidates(image, mask):
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        if cv2.contourArea(contour) <= 2000:
            continue
        rect = cv2.minAreaRect(contour)
        short, long = sorted(rect[1])
        if 2 * short < long < 5.5 * short:
            candidate = refine(rectify(image, rect))
            if candidate:
                yield candidate


def find_waves(threshold, histogram):
    up_point = -1  # 上升点
    is_peak = False
    if histogram[0] > threshold:
        up_point = 0
        is_peak = True
    wave_peaks = []
    for i, x in enumerate(histogram):
        if is_peak and x < threshold:
            if i - up_point > 2:
                is_peak = False
                wave_peaks.append((up_point, i))
        elif not is_peak and x >= threshold:
            is_peak = True
            up_point = i
    if is_peak and up_point != -1 and i - up_point > 4:
        wave_peaks.append((up_point, i))
    return wave_peaks
