# Python_VLPR 车牌识别

基于 PyQt6、OpenCV 和 SVM 的中文车牌识别桌面程序。主分支 `master` 使用 PyQt6，原毕业设计的 Tkinter 版本保留在 `old`。可参阅[原版算法说明](https://www.cnblogs.com/yinghualuowu/p/9182382.html)。

![PyQt6 识别样图](img/pyqt6.png)

## 运行

推荐 Python 3.12。在项目根目录用 PowerShell 执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main_VLPR.py
```

macOS 和 Linux 使用 `python3 -m venv .venv`，并将后两条命令中的解释器替换为 `.venv/bin/python`。

- 点击「打开图片」或按 Ctrl+O，可先试用 `test/Yes_img` 下的样图。
- 左侧切换原图和形状定位的预处理图。右侧分别显示形状定位、颜色定位得到的车牌区域、号码和底色。
- 点击「开启摄像头」使用默认设备，约每秒识别一次。停止后可重新选择图片。摄像头模式下的预处理图和结果对应最近一次识别，原图为实时预览。

## 模型与测试

程序从项目目录加载 `svm.dat` 和 `svmchinese.dat`。如需在缺少模型时训练，先将 `train` 下对应的压缩包解压为 `train/chars2/<字符>/` 和 `train/charsChinese/<拼音标签>/`，再启动识别。现有模型不会被覆盖。

样本和模型沿用原项目。图像角度、光照和字符清晰度都会影响结果，两种定位方式可能给出不同号码，请对照原图核实。

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

测试使用 Qt 离屏窗口、真实模型和模拟摄像头，无需连接摄像头。

## Stargazers over time

[![Stargazers over time](https://starchart.cc/yinghualuowu/Python_VLPR.svg)](https://starchart.cc/yinghualuowu/Python_VLPR)
