# 鼎灵 · Codex 桌面宠物

以香炉精灵为形的 Codex V2 桌面宠物，保留三炷香、烟气、双耳、橄榄绿釉面与几何纹饰。

![鼎灵图集预览](previews/contact-sheet.png)

## 安装

下载本仓库，将整个项目文件夹复制到 Codex 的宠物目录。

- macOS / Linux：`~/.codex/pets/cauldron-codex-pet/`
- Windows：`%USERPROFILE%\.codex\pets\cauldron-codex-pet\`
- 如果设置了 `CODEX_HOME`，改用该目录下的 `pets/cauldron-codex-pet/`。

在 Codex 桌面版的宠物列表中选择「鼎灵」。如果列表没有刷新，重新打开列表或重启 Codex。

## 动作与方向说明

图集为 1536×2288 的透明 WebP，采用 8 列×11 行、每格 192×208 的布局。`pet.json` 描述九组状态动作与十六个方向格。

动作帧由现有静态姿态轻微缩放或垂直位移生成，因此不能表现真实挥手、步态或跳跃循环。跳跃行使用正面姿态。十六个方向格由正面、左右侧面、背面、俯视与闭眼姿态近似映射，不代表精确视线方向。底视姿态已移除，容易被看成四条腿的方向格使用正面姿态回退。

## 从源图重建

仓库包含用户提供的角色参考图以及构建脚本。需要 Python 3 和 Pillow、NumPy、OpenCV。

```sh
python -m pip install -r requirements.txt
python build_pet.py
python validate.py
```

构建脚本会生成透明姿态帧、`spritesheet.webp`、`pet.json` 和接触表预览。验证脚本检查图集尺寸、透明通道、非空格数、方向映射和姿态文件。

## 文件

- `pet.json`：Codex V2 元数据与动作映射
- `spritesheet.webp`：桌宠图集
- `frames/`：从参考图提取的透明姿态
- `references/source-character.png`：构建源图
- `previews/contact-sheet.png`：图集预览
- `DESIGN.md`：角色视觉规则与验收标准

## 许可

仓库内容采用 MIT License，详见 [LICENSE](LICENSE)。角色素材源自仓库内注明的用户提供参考图。

## 作者与联系

作者：[@yeyoushen-03](https://github.com/yeyoushen-03)

欢迎技术交流

![微信联系二维码](assets/wechat-qr.png)
