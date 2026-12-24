# Python_VLPR · 中文车牌识别

用 PyQt6、OpenCV 和 SVM 从图片或摄像头画面中识别中文车牌。窗口右侧分别显示形状定位和颜色定位的结果，方便检查车牌裁剪范围、底色和号码。

![PyQt6 识别界面，两种方法都从黑色轿车照片中识别出蓝牌赣BG6493](img/pyqt6.png)

## 快速开始

仓库已包含训练好的模型，无需额外下载。以下命令都在项目根目录执行。

### Conda

首次使用时，在 Miniconda Prompt 或已配置 Conda 的终端中创建环境。

```bash
conda env create -f environment.yml
```

如果本机默认源提示 `CondaToSNonInteractiveError`，可改用下面的命令，仅从 conda-forge 安装 Python 和 pip。

```bash
conda create -n vlpr --override-channels -c conda-forge python=3.12 pip
conda run -n vlpr python -m pip install -r requirements.txt
```

已有 `vlpr` 环境时，直接启动程序即可。

```bash
conda activate vlpr
python main_VLPR.py
```

### VS Code

1. 安装 Microsoft 的 Python 和 Python Debugger 扩展，打开包含 `main_VLPR.py` 的项目文件夹。
2. 按 `Ctrl+Shift+P`，执行 `Python: Select Interpreter`，选择 `vlpr` 环境。若列表中没有它，可用下面的命令查到解释器路径，再选择「输入解释器路径」。
3. 按 `F5` 运行「车牌识别」，或按 `Ctrl+F5` 直接运行。

```bash
conda run -n vlpr python -c "import sys; print(sys.executable)"
```

[启动配置](.vscode/launch.json) 使用当前工作区选择的解释器。个人路径可保存在本地 `.vscode/settings.json`，该文件已被 Git 忽略。

<details>
<summary>使用 venv 和 pip</summary>

推荐 Python 3.12。Windows PowerShell 下执行

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main_VLPR.py
```

macOS 或 Linux 下执行

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main_VLPR.py
```

</details>

## 试一张图片

按 `Ctrl+O` 选择 [test/Yes_img/1_2.jpg](test/Yes_img/1_2.jpg)，即可复现上方示例。点击「查看预处理」可观察形状定位使用的二值图，再点「查看原图」返回。

<details>
<summary>展开查看同一张图片的预处理结果</summary>

![形状定位使用的黑白二值图，右侧保留两路识别结果](img/preprocessing.png)

</details>

点击「开启摄像头」可预览默认摄像头的画面，程序约每秒识别一次。预处理图和号码对应最近一次识别。点击「停止摄像头」后可重新打开图片。

## 识别原理

| 阶段 | 处理方式 |
| --- | --- |
| 形状定位 | 提取灰度图中的亮部细节，检测边缘，用形态学运算连接相邻字符 |
| 颜色定位 | 在 HSV 色彩空间筛选蓝、黄、绿三种车牌底色 |
| 车牌校正 | 按轮廓面积和宽高比筛选候选区域，旋转校正并裁剪 |
| 字符识别 | 根据投影直方图分割字符，提取 HOG 特征，再用两个 SVM 分别识别省份汉字和字母数字 |

两种定位方法共用字符识别流程。反光、倾斜或模糊都可能导致漏检或误读，即使两路结果一致，也请对照原图核实。

## 模型与原版

- `svm.dat` 用于字母和数字，`svmchinese.dat` 用于省份汉字。程序从项目根目录加载这两个模型。
- 缺少模型时，可先解压 [train](train) 下对应的压缩包，确保样本目录为 `train/chars2/<字符>/` 或 `train/charsChinese/<拼音标签>/`。首次识别会训练并保存缺失的模型。
- 本项目源自毕业设计。[old 分支](https://github.com/yinghualuowu/Python_VLPR/tree/old) 保留 Tkinter 原版，算法背景见[原版开发笔记](https://www.cnblogs.com/yinghualuowu/p/9182382.html)。

## Star 历史

<a href="https://www.star-history.com/#yinghualuowu/Python_VLPR&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=yinghualuowu/Python_VLPR&amp;type=Date&amp;theme=dark">
    <img alt="Python_VLPR 的 GitHub Star 增长趋势" src="https://api.star-history.com/svg?repos=yinghualuowu/Python_VLPR&amp;type=Date&amp;theme=light">
  </picture>
</a>
