# 手势控制模块 MVP

这是多模态无障碍桌面控制项目中的摄像头手势识别与控制模块。

## 安装

在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

激活 `.venv` 后请优先使用 `python -m ...`。Windows 的 `py -3` 可能绕过当前虚拟环境，直接使用全局 Python。

## 运行

建议先使用 dry-run 模式。该模式会显示手势识别结果和命令状态，但不会移动鼠标或执行点击：

```powershell
python -m gesture_module.main --dry-run
```

确认识别稳定后，启用真实桌面控制：

```powershell
python -m gesture_module.main
```

常用参数：

```powershell
python -m gesture_module.main --camera 1
python -m gesture_module.main --smoothing 0.2 --scroll-scale 500
python -m gesture_module.main --dry-run --model .\gesture_module\models\hand_landmarker.task
```

在调试窗口中按 `ESC` 退出。

新版 MediaPipe 使用 Hand Landmarker Tasks API 时需要 `.task` 模型文件。程序首次运行会自动下载到 `gesture_module/models/hand_landmarker.task`；如果网络不可用，可以手动下载模型后通过 `--model` 指定路径。

## 支持的手势

| 手势 | 行为 |
| --- | --- |
| Open Palm | 连续帧确认后进入控制模式。 |
| Fist | 连续帧确认后退出控制模式，并停止滚动模式。 |
| Index Finger | 在控制模式下移动鼠标光标。 |
| Pinch | 确认后触发一次单击；下一次点击前需要先松开 Pinch。 |
| Two Fingers | 保持该手势时进入滚动模式；上下移动手即可滚动页面。 |

## 安全机制

- 只有 Open Palm 激活控制模式后，才会执行桌面操作。
- Open Palm、Fist、Pinch 和 Two Fingers 都需要连续帧确认后才会生效。
- Pinch 单击带确认、冷却和松开后重新触发机制，避免误触导致连续点击。
- 鼠标移动使用指数平滑，降低光标抖动。
- PyAutoGUI failsafe 保持开启。将鼠标移动到屏幕角落可触发 PyAutoGUI 的安全保护。
- `--dry-run` 可用于只测试识别效果，不执行真实桌面操作。

## 已知限制

- 目前只检测一只手。
- 分类器是规则式实现，默认手掌大致竖直并面向摄像头。
- 光线不足、运动模糊或背景杂乱会降低稳定性。
- Pinch 和滚动灵敏度可能需要根据不同摄像头和使用者微调。
- 在五个演示手势稳定之前，本 MVP 暂不加入额外手势。
