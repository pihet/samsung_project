"""화난 음성을 같은 배우의 중립 녹음 기준으로 kNN-VC 변환해, 볼륨을 맞춘 청취용 파일로 저장한다.

사용법: python knnvc_test.py <samples 폴더> <중립 기준 녹음 폴더>
주의: torch.hub로 GitHub 저장소 bshall/knn-vc의 코드와 사전학습 가중치(WavLM-Large 약 1.2GB 등)를 받아 실행한다.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

samples, ref_dir = Path(sys.argv[1]), Path(sys.argv[2])
out = samples / "listen"
TARGET = 10 ** (-23 / 20)


def speech_rms(x, fs):
    n = int(0.02 * fs)
    fr = x[: len(x) // n * n].reshape(-1, n)
    r = np.sqrt((fr ** 2).mean(1))
    return np.sqrt((r[r > r.max() * 0.1] ** 2).mean())


def save_matched(path, x, fs):
    y = x * TARGET / speech_rms(x, fs)
    sf.write(path, y / max(1.0, np.abs(y).max() / 0.98), fs)


knn_vc = torch.hub.load("bshall/knn-vc", "knn_vc", prematched=True, trust_repo=True, pretrained=True, device="cpu")
for src in sorted(samples.glob("*_ANG_*.wav")):
    if "_soft" in src.stem:
        continue
    actor = src.stem.split("_")[0]
    refs = sorted(str(p) for p in ref_dir.glob(f"{actor}_*_NEU_XX.wav"))
    with torch.inference_mode():
        y = knn_vc.match(knn_vc.get_features(str(src)), knn_vc.get_matching_set(refs, vad_trigger_level=0), topk=4).numpy()
    save_matched(out / f"{src.stem}__3_knnvc.wav", y, 16000)
    r, fs = sf.read(refs[0])
    save_matched(out / f"{src.stem}__R_neutral_ref.wav", r, fs)
    print(f"{src.stem}: 기준 녹음 {len(refs)}개, 출력 {len(y) / 16000:.1f}초")
