# Wallpaper App V1.1

本项目用于自动把图片处理成 `1440x3200` 手机壁纸。用户只需要把图片放进 `input/` 文件夹，程序运行时会自动检测、处理并输出 PNG 壁纸。

当前版本是 **V1.1 本地 fit 版**：

- 不调用 AI。
- 不接 OpenAI API。
- 不做 AI 扩图。
- 默认不做大裁切。
- 使用 fit 方式尽量完整保留原图。
- 使用原图平均边缘颜色填充画布空白区域。

## 安装

```powershell
pip install -r requirements.txt
```

## 运行

```powershell
python run_watcher.py
```

启动后程序会自动创建并监听这些文件夹：

- `input/`：把待处理图片放到这里。
- `output/`：处理后的 PNG 手机壁纸输出到这里。
- `archive/`：处理成功后的原图会移动到这里。
- `failed/`：处理失败的原图会移动到这里。
- `temp/`：后续 AI 扩图或中间文件可放在这里。

## 使用

1. 运行 `python run_watcher.py`。
2. 把 `.jpg`、`.jpeg`、`.png` 或 `.webp` 图片放进 `input/`。
3. 程序会等待文件复制完成，计算文件内容的 SHA256 hash。
4. 如果 `processed.json` 中已经记录该 hash 且状态为 `done`，程序会跳过重复处理。
5. 未处理过的图片会进入 V1.1 fit 流程。
6. 成功后原图进入 `archive/`，壁纸进入 `output/`。
7. 失败后原图进入 `failed/`，错误会记录到 `processed.json`。

## V1.1 默认处理流程

默认模式配置在 `app/config.py`：

```python
WALLPAPER_PROCESS_MODE = "fit"
BACKGROUND_FILL_MODE = "edge_average"
```

处理流程：

1. 读取原图尺寸。
2. 按比例计算 fit 尺寸：

   ```python
   scale = min(1440 / original_width, 3200 / original_height)
   ```

3. 将原图完整缩放进 `1440x3200` 竖版画布。
4. 从原图四周边缘采样像素，计算平均 RGB 颜色。
5. 用平均边缘颜色创建背景画布。
6. 将缩放后的原图居中贴到画布上。
7. 输出固定尺寸 `1440x3200` PNG。

## processed.json

`processed.json` 用文件内容的 SHA256 hash 作为 key，记录每张图片的处理状态、原文件名、输出文件名、处理时间和目标尺寸。

这样即使同一张图片改名后再次放进 `input/`，程序也能识别为已经处理过，避免重复生成壁纸。

## AI 预留模块

- `app/services/planner.py`：后续接入 OpenAI 视觉模型，用于判断主体位置、裁剪策略、是否需要扩图。
- `app/services/outpaint.py`：后续接入 OpenAI 图像模型，用于补边扩图。

当前 V1.1 不是 AI 扩图版本，只是“完整 fit + 非 AI 背景填充”。以后可以在不破坏 watcher/hash/archive/failed 主流程的前提下升级到 AI outpaint 版本。
