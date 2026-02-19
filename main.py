import numpy as np
import librosa
import soundfile as sf
from scipy import signal
import os
import argparse
import tqdm

def calculate_noise_ratio(audio_segment, threshold=0.01):
    """
    计算音频段的信噪比估计值
    通过对比信号能量与噪声能量来估算信噪比
    """
    # 计算信号的RMS能量
    rms = np.sqrt(np.mean(audio_segment ** 2))
    
    # 检查音频段是否足够长以进行滤波操作
    if len(audio_segment) <= 112:  # 滤波器所需的最小长度
        # 如果音频段太短，直接返回一个估算值
        # 使用简单的噪声估算方法
        noise_std = np.std(audio_segment)
        if noise_std == 0:
            noise_std = 1e-10
        # 简单估算信噪比
        signal_power = np.mean(audio_segment ** 2)
        noise_power = noise_std ** 2
        snr = signal_power / noise_power if noise_power != 0 else float('inf')
        return max(snr, 1.0)  # 确保返回一个合理的值
    
    # 使用低通滤波器估算噪声水平
    b, a = signal.butter(3, 0.1, btype='low')

    filtered_signal = signal.filtfilt(b, a, audio_segment)
    noise_estimate = audio_segment - filtered_signal
    
    # 计算噪声的RMS能量
    noise_rms = np.sqrt(np.mean(noise_estimate ** 2))
    
    if noise_rms == 0:
        noise_rms = 1e-10  # 避免除零错误
    
    # 返回信噪比的估计值
    snr = rms / noise_rms
    return snr


def adjust_volume_based_on_snr(audio_segment, snr, snr_threshold, low_volume_gain):
    """
    根据信噪比调整音频段的音量
    信噪比低于阈值的片段音量设置为特定值
    """
    if snr < snr_threshold:
        # 信噪比低于阈值的片段，音量设为输入值
        adjusted_segment = audio_segment * low_volume_gain
    else:
        # 信噪比高于或等于阈值的片段，保持原始音量
        adjusted_segment = audio_segment
        
    # 限制幅度在合理范围内
    adjusted_segment = np.clip(adjusted_segment, -1.0, 1.0)
    return adjusted_segment


def process_audio_segments(input_file, segment_duration, snr_threshold, low_volume_gain, 
                          next_segment_threshold,max_low_next, output_file,debug):
    """
    处理音频文件的主要函数
    将音频按固定时间分割，计算每段的信噪比，并根据信噪比调整音量
    实现智能阈值调整：当某段信噪比高于high_snr_trigger时，下一段使用next_segment_threshold
    当处于低阈值模式时，若当前段信噪比高于snr_threshold，则退出低阈值模式，触发后下段使用低阈值的最大次数由max_low_next控制
    """
    # 加载音频文件
    y, sr = librosa.load(input_file, sr=None)
    
    # 计算每个段的样本数
    samples_per_segment = int(segment_duration * sr)
    
    # 分割音频并处理每个段
    processed_segments = []
    
    # 初始化变量，跟踪是否上一段的信噪比超过了高信噪比触发值
    use_adjusted_threshold = False

    low_next = 0
    
    for i in tqdm.tqdm(range(0, len(y), samples_per_segment)):
        # 获取当前段
        segment = y[i:i + samples_per_segment]

        
        # 计算该段的信噪比
        snr = calculate_noise_ratio(segment, threshold=0.01)
        
        # 确定当前段使用的阈值
        current_threshold = 0.0
        if low_next < max_low_next and use_adjusted_threshold:
            current_threshold = next_segment_threshold
            low_next += 1
        else:
            current_threshold = snr_threshold
            low_next = 0
            
        if snr > snr_threshold:
            use_adjusted_threshold = True
            low_next = 0
        
        if snr < next_segment_threshold:
            use_adjusted_threshold = False
            low_next = 0
        if debug:
            print(f"Segment {i // samples_per_segment + 1}: SNR = {snr:.2f}, Threshold = {current_threshold} low_next = {low_next}")
        
        # 根据信噪比调整音量
        adjusted_segment = adjust_volume_based_on_snr(
            segment, 
            snr, 
            snr_threshold=current_threshold,
            low_volume_gain=low_volume_gain
        )
        
        processed_segments.append(adjusted_segment)

        
    # 合并所有处理过的段
    processed_audio = np.concatenate(processed_segments)
    
    # 生成输出文件名
    if output_file is None:
        base_name = os.path.splitext(input_file)[0]
        output_file = f"{base_name}_processed.wav"
    
    # 保存处理后的音频
    sf.write(output_file, processed_audio, sr)
    
    print(f"Processed audio saved to: {output_file}")
    return output_file


def main():
    parser = argparse.ArgumentParser(description="音频分段处理工具：按信噪比调整音量")
    parser.add_argument("input_file", help="输入音频文件路径")
    parser.add_argument("-s", "--segment-duration", type=float, default=0.5, 
                        help="每段音频的持续时间（秒），默认为0.5")
    parser.add_argument("--snr-threshold", type=float, default=1.8, 
                        help="信噪比阈值，默认为1.8")
    parser.add_argument("--low-volume-gain", type=float, default=0.1, 
                        help="低信噪比时的音量增益，默认为0.1")
    parser.add_argument("--next-segment-threshold", type=float, default=1.5, 
                        help="触发后下一段使用的阈值，默认为1.5")
    parser.add_argument("--max-low-next", type=int, default=2, 
                        help="触发后下段使用低阈值的最大次数，默认为2")
    parser.add_argument("-o", "--output", help="输出音频文件路径")
    parser.add_argument("--debug", type=bool, default=False, help="调试模式，输出每段的详细信息,默认为False")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"错误：找不到输入文件 {args.input_file}")
        return
    print('F Noise版本:0.1.0')
    print('Code by BI8SQL')
    print('Github: https://github.com/Mubi-Baihua/F_Noise')
    # 检查是否安装了必要的库
    try:
        import librosa
        import soundfile
        import numpy as np
        import scipy
    except ImportError as e:
        print(f"错误：缺少必要的库，请安装：{e}")
        print("可以使用以下命令安装：pip install librosa soundfile numpy scipy")
        return
    
    # 处理音频
    process_audio_segments(
        input_file=args.input_file,
        segment_duration=args.segment_duration,
        snr_threshold=args.snr_threshold,
        low_volume_gain=args.low_volume_gain,
        next_segment_threshold=args.next_segment_threshold,
        max_low_next=args.max_low_next,
        output_file=args.output,
        debug=args.debug
    )


if __name__ == "__main__":
    main()