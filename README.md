# 多模态无障碍桌面控制 MVP

本仓库目前包含人机交互期末项目中的手势识别与桌面控制 MVP。

## 安装

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

激活 `.venv` 后请优先使用 `python -m ...`。Windows 的 `py -3` 可能绕过当前虚拟环境，直接使用全局 Python。

## 运行

建议先使用 dry-run 模式验证手势识别效果。该模式只显示识别结果和命令状态，不会移动鼠标或点击：

```powershell
python -m gesture_module.main --dry-run
```

确认识别稳定后，再启用真实桌面控制：

```powershell
python -m gesture_module.main
```

在调试窗口中按 `ESC` 退出。

如果当前 MediaPipe 版本使用新版 Tasks API，首次运行会自动下载 `hand_landmarker.task` 到 `gesture_module/models/`。也可以手动下载后指定模型路径：

```powershell
python -m gesture_module.main --dry-run --model .\gesture_module\models\hand_landmarker.task
```

## 支持的手势

- Open Palm：进入控制模式。
- Fist：退出控制模式 / 紧急暂停。
- Index Finger：在控制模式下移动鼠标光标。
- Pinch：单击，带连续帧确认、冷却和松开后重新触发机制。
- Two Fingers：在控制模式下进入滚动模式。

## 已知限制

- 目前只检测一只手。
- 规则式识别更适合手掌相对竖直、光线清晰的场景。
- Pinch 和滚动灵敏度可能需要根据摄像头和使用者微调。
- 在五个 MVP 手势稳定之前，暂不加入更多手势。

模块细节和安全机制见 `gesture_module/README.md`。
