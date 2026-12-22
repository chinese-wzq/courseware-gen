#!/usr/bin/env bash
# FireRedASR2-AED 转写脚本（课程回放转写用，无个人环境耦合）
#
# 用法:
#   bash transcribe.sh <音频或视频文件> [输出目录]
#
# 说明:
#   - 自动用 ffmpeg 将输入转为 16 kHz / 16-bit / 单声道 WAV 后交给 fireredasr2s-cli 推理。
#   - 模型不在此下载，脚本假定所需模型与 FireRedASR2S 环境已存在于 FIRERED_HOME 中。
#
# 必需环境变量:
#   FIRERED_HOME   FireRedASR2S 代码与模型所在根目录，例如:
#                    export FIRERED_HOME=/path/to/FireRedASR2-AED
#                  目录下应包含 .venv/bin/fireredasr2s-cli 以及 models/ 中的各模型。
#
# 可选环境变量（未设置时使用默认值）:
#   FIRERED_CLI        fireredasr2s-cli 可执行文件路径
#                      默认: $FIRERED_HOME/.venv/bin/fireredasr2s-cli
#   ASR_MODEL_DIR      AED 模型目录，默认: $FIRERED_HOME/models/FireRedASR2-AED
#   VAD_MODEL_DIR      VAD 模型目录，默认: $FIRERED_HOME/models/FireRedVAD/VAD
#   LID_MODEL_DIR      语种识别模型目录，默认: $FIRERED_HOME/models/FireRedLID
#   PUNC_MODEL_DIR     标点模型目录，默认: $FIRERED_HOME/models/FireRedPunc
#   FIRERED_WORK_DIR   中间文件 tmp/ 与默认输出 output/ 的工作目录，默认: 当前目录
#   ASR_HALF           AED 是否使用半精度（1/0），默认 1（8 GB 显存下较稳妥）
#   ENABLE_LID         是否启用语种识别（1/0），默认 0（仅中文，跳过 3.5 GB fp32 模型）
#   LID_GPU            --lid_use_gpu 取值，默认 0（CPU；启用 LID 时避免与 AED 抢显存）
#
# 推理参数（默认值保持与本脚本固化的版本一致，请勿随意改动）:
#   --asr_type aed, --asr_batch_size 1, --beam_size 3, --return_timestamp 1
#   --speech_threshold 0.5, --min_speech_frame 20, --max_speech_frame 2000,
#   --min_silence_frame 10, --merge_silence_frame 50, --extend_speech_frame 5,
#   --vad_chunk_max_frame 30000, --punc_batch_size 8, --punc_with_timestamp 1,
#   --punc_sentence_max_length 25, --enable_vad 1, --enable_punc 1,
#   --write_textgrid 0, --write_srt 1, --save_segment 0
#
# 注意（重要）:
#   1. 整段一次跑完，禁止先把音频/视频切段再合并转写结果（会影响 VAD、标点与时间戳）。
#   2. 若中途中断，请从头重跑，不要基于上次残留结果续跑或拼接。

set -euo pipefail

if [ -z "${FIRERED_HOME:-}" ]; then
    echo "error: FIRERED_HOME is not set." >&2
    echo "Set it to the FireRedASR2S code/model root, e.g.:" >&2
    echo "  export FIRERED_HOME=/path/to/FireRedASR2-AED" >&2
    exit 2
fi

FIRERED_HOME="${FIRERED_HOME%/}"
FIRERED_CLI="${FIRERED_CLI:-$FIRERED_HOME/.venv/bin/fireredasr2s-cli}"
ASR_MODEL_DIR="${ASR_MODEL_DIR:-$FIRERED_HOME/models/FireRedASR2-AED}"
VAD_MODEL_DIR="${VAD_MODEL_DIR:-$FIRERED_HOME/models/FireRedVAD/VAD}"
LID_MODEL_DIR="${LID_MODEL_DIR:-$FIRERED_HOME/models/FireRedLID}"
PUNC_MODEL_DIR="${PUNC_MODEL_DIR:-$FIRERED_HOME/models/FireRedPunc}"

if [ $# -lt 1 ]; then
    echo "Usage: $0 <video-or-audio> [output-dir]" >&2
    exit 2
fi

if [ ! -x "$FIRERED_CLI" ]; then
    echo "CLI not found or not executable: $FIRERED_CLI" >&2
    echo "Check FIRERED_HOME or set FIRERED_CLI explicitly." >&2
    exit 2
fi

WORK_DIR="${FIRERED_WORK_DIR:-$(pwd)}"
INPUT="$1"
NAME="$(basename "${INPUT%.*}")"
OUTDIR="${2:-$WORK_DIR/output/$NAME}"
WAV="$WORK_DIR/tmp/${NAME}.16k.wav"

mkdir -p "$WORK_DIR/tmp" "$OUTDIR"

FREE_VRAM="$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -d ' ')"
if [ -n "$FREE_VRAM" ] && [ "$FREE_VRAM" -lt 5000 ]; then
    echo "Warning: only ${FREE_VRAM} MiB VRAM free." >&2
    echo "Close Chrome/Steam/Electron before a long transcription, or lower ASR_HALF/batch size." >&2
fi

if [ ! -f "$INPUT" ]; then
    echo "Input not found: $INPUT" >&2
    exit 2
fi

# FireRed requires 16 kHz, 16-bit, mono PCM.
ffmpeg -hide_banner -loglevel error -y -i "$INPUT" \
    -vn -ar 16000 -ac 1 -acodec pcm_s16le -f wav "$WAV"

ASR_HALF="${ASR_HALF:-1}"     # 8 GB VRAM: half precision is the safe default.
ENABLE_LID="${ENABLE_LID:-0}" # Chinese-only: skip LID; it is a 3.5 GB fp32 model.
LID_GPU="${LID_GPU:-0}"       # If enabled, CPU avoids competing with AED for VRAM.

"$FIRERED_CLI" \
    --wav_path "$WAV" \
    --outdir "$OUTDIR" \
    --asr_type aed \
    --asr_model_dir "$ASR_MODEL_DIR" \
    --vad_model_dir "$VAD_MODEL_DIR" \
    --lid_model_dir "$LID_MODEL_DIR" \
    --punc_model_dir "$PUNC_MODEL_DIR" \
    --asr_use_gpu 1 \
    --asr_use_half "$ASR_HALF" \
    --asr_batch_size 1 \
    --beam_size 3 \
    --return_timestamp 1 \
    --vad_use_gpu 1 \
    --speech_threshold 0.5 \
    --min_speech_frame 20 \
    --max_speech_frame 2000 \
    --min_silence_frame 10 \
    --merge_silence_frame 50 \
    --extend_speech_frame 5 \
    --vad_chunk_max_frame 30000 \
    --lid_use_gpu "$LID_GPU" \
    --punc_use_gpu 1 \
    --punc_batch_size 8 \
    --punc_with_timestamp 1 \
    --punc_sentence_max_length 25 \
    --enable_vad 1 \
    --enable_lid "$ENABLE_LID" \
    --enable_punc 1 \
    --write_textgrid 0 \
    --write_srt 1 \
    --save_segment 0

echo
echo "Done:"
echo "  JSONL: $OUTDIR/result.jsonl"
echo "  SRT:   $OUTDIR/asr_srt/${NAME}.16k.srt"
