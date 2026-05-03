# Wallpaper App

自动把丢进 `input` 文件夹的图片处理成 `1440x3200` 手机壁纸。

第一版是稳定可运行的本地版本，不调用 OpenAI API，也不做真实 AI 扩图。`planner.py` 和 `outpaint.py` 已预留接口，后续可以接入 OpenAI 视觉模型和图像模型。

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
5. 未处理过的图片会被居中最小裁剪到 `1440:3200` 比例，再 resize 成 `1440x3200` PNG。
6. 成功后原图进入 `archive/`，壁纸进入 `output/`。
7. 失败后原图进入 `failed/`，错误会记录到 `processed.json`。

## processed.json

`processed.json` 用文件内容的 SHA256 hash 作为 key，记录每张图片的处理状态、原文件名、输出文件名、处理时间和目标尺寸。

这样即使同一张图片改名后再次放进 `input/`，程序也能识别为已经处理过，避免重复生成壁纸。

## AI 预留模块

- `app/services/planner.py`：后续接入 OpenAI 视觉模型，用于判断主体位置、裁剪策略、是否需要扩图。
- `app/services/outpaint.py`：后续接入 OpenAI 图像模型，用于补边扩图。

当前版本这两个模块只返回默认结果，不会读取 `.env`，也不会调用真实 API。
