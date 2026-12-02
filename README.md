# 猫耳山田凉桌宠

PyQt5 纯自绘桌面宠物，雾蓝 + 灰 + 暖白液态玻璃风格，界面全中文。

## 运行

```bash
pip install PyQt5 Pillow numpy
python desktop_pet.py
```

## 结构

- `desktop_pet.py` 主程序（窗口、表情、动作、渲染）
- `ui_kit.py` 自绘控件与液态玻璃风格
- `action_fx.py` 动作特效
- `pet_chat.py` / `pet_llm.py` / `pet_memory.py` / `pet_tools.py` / `pet_voice.py` 对话、记忆、工具与语音
- `pet_assets/` 立绘与素材
- `tools/` 开发期建模、截图、打包脚本

## 特性

- 九个表情：平常 / 开心 / 脸红 / 困倦 / 无聊 / 无语 / 惊讶 / 生气 / 星星眼
- 表情专属闭眼帧，眨眼不跳脸
- 摸头后脸脸红 3~8 秒
- 纯自绘，不使用原生控件
