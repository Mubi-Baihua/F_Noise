# 音频信噪比分段降噪工具

这个Python程序可以将音频文件分割成固定时间段，计算每段的信噪比，并根据信噪比调整音量。当某段音频的信噪比高于指定值时，下一段音频会使用不同的阈值进行处理。

## 功能特性

- 将音频文件按固定时间段进行分割
- 计算每段音频的信噪比
- 信噪比低于阈值的片段音量设为特定输入值
- 信噪比高于阈值的片段保持原始音量
- 智能阈值调整：
  - **进入调整**：当某段信噪比超过当前正常阈值 `snr_threshold` 时，下一段以及随后最多 `max_low_next` 段使用 `next_segment_threshold`。
  - **退出调整**：只要某段信噪比低于 `next_segment_threshold`，即立即回到正常阈值模式。
  - 参数 `high_snr_trigger` 并未在逻辑中使用。
- 支持多种音频格式（通过librosa库）

## 使用方法
### 运行python
#### 安装依赖

在使用此工具之前，请先安装所需的依赖包：

```bash
pip install -r requirements.txt
```

或者单独安装：

```bash
pip install librosa soundfile numpy scipy
```

#### 命令行使用

```bash
# 运行python
python main.py <input_file> [选项]  # 必须先指定输入文件，例如：
python main.py input.wav -o output.wav
```

### 运行exe
运行f_noise.exe，无需安装任何依赖

#### 命令行使用

```bash
# 运行exe
.\f_noise.exe [输入文件] [选项]
```
目前exe使用pyinstall打包，性能可能较差，之后会使用nuitka

### 参数说明

- `[输入文件]`: 要处理的音频文件路径（必需）
- `-s`, `--segment-duration`: 每个音频段的持续时间（秒），默认为0.5
- `--snr-threshold`: 正常信噪比阈值，默认为1.8（脚本默认）
- `--low-volume-gain`: 信噪比低于阈值时的音量增益，默认为0.1
- `--next-segment-threshold`: 触发后下一段使用的阈值，默认为1.5
- `--max-low-next`: 触发后下段使用低阈值的最大次数，默认为2
- `--debug`: 调试模式，输出每段的详细信息,默认为False
- `-o`, `--output`: 输出文件路径

调整参数时可以加上`--debug True`输出每段的详细信息


### 示例

```bash
# 运行python，文件顺序不能反
python main.py input.wav -o output.wav

# 运行exe
.\f_noise.exe input.wav -o output.wav
```

## 工作原理

1. 程序加载音频文件并将其分割成固定长度的时间段
2. 对于每个音频段，计算其信噪比（SNR）
3. 根据当前模式确定阈值：
   - 默认使用`snr_threshold`。
   - 一旦某段的 SNR 超过 `snr_threshold`，后续最多 `max_low_next` 段会使用 `next_segment_threshold`。
   - 如果遇到某段 SNR 低于 `next_segment_threshold`，立即恢复到正常阈值模式。
4. 根据信噪比与当前阈值的比较结果调整音量：
   - 信噪比低于当前阈值：音量乘以 `--low-volume-gain`。
   - 信噪比高于或等于当前阈值：保持原始音量。
6. 将所有处理后的段重新组合并保存到输出文件

## 应用场景

- 音频清理：降低噪音较大的音频段的音量
- 音频增强：保持高质量音频段的原有音量
- 语音处理：提高语音清晰度
- 业余无线电通联录音降噪

## 注意事项

- 请确保输入音频文件格式被librosa支持
- 低音量增益过小可能导致音频几乎静音，请根据实际需要调整
- 信噪比阈值和触发值需要根据具体音频内容调整以获得最佳效果
- 对于极短的音频片段，信噪比计算可能会使用简化算法

目前还是测试阶段，欢迎各位提出意见！
### Code by BI8SQL