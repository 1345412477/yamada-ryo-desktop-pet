# -*- coding: utf-8 -*-
"""离线语音输入：sherpa-onnx 中文流式模型 + sounddevice 录音。

· 模型是 14M 的中文 zipformer，随程序放在 pet_assets/sherpa-zh
· 懒加载；模型文件或依赖不在，就明确回答"没装语音"，打字照常
· 录音在后台线程里跑，端点检测（说完自动停）或者录满 8 秒收尾
· 返回一句话；没听到内容返回空串
"""

import os
import queue
import time

RATE = 16000
ENC = 'encoder-epoch-99-avg-1.onnx'
DEC = 'decoder-epoch-99-avg-1.onnx'
JOI = 'joiner-epoch-99-avg-1.onnx'
TOK = 'tokens.txt'


class Voice(object):
    def __init__(self, model_dir):
        self.dir = model_dir
        self._rec = None
        self._failed = False

    def available(self):
        if self._failed:
            return False
        try:
            import sherpa_onnx      # noqa: F401
            import sounddevice      # noqa: F401
            import numpy            # noqa: F401
        except Exception:
            return False
        return all(os.path.isfile(os.path.join(self.dir, f))
                   for f in (ENC, DEC, JOI, TOK))

    def load(self):
        if self._rec is not None:
            return self._rec
        import sherpa_onnx
        d = self.dir
        self._rec = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=os.path.join(d, TOK),
            encoder=os.path.join(d, ENC),
            decoder=os.path.join(d, DEC),
            joiner=os.path.join(d, JOI),
            num_threads=2,
            sample_rate=RATE,
            feature_dim=80,
            decoding_method='greedy_search',
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=0.9,     # 说完一句就收
            rule2_min_trailing_silence=0.6,
            rule3_min_utterance_length=8.0,
        )
        return self._rec

    def listen(self, max_sec=8.0):
        """阻塞式：录一句话并识别。只能在后台线程里调用。"""
        import numpy as np
        import sounddevice as sd

        rec = self.load()
        stream = rec.create_stream()
        q = queue.Queue()

        def cb(indata, frames, t, status):
            q.put(bytes(indata))

        t0 = time.time()
        got_speech = False
        with sd.RawInputStream(samplerate=RATE, blocksize=3200, dtype='int16',
                               channels=1, callback=cb):
            while time.time() - t0 < max_sec:
                try:
                    data = q.get(timeout=0.15)
                except queue.Empty:
                    continue
                pcm = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                # 一句都没听清时，前 5 秒没动静就放弃，别让人干等
                if not got_speech and np.abs(pcm).mean() < 0.008:
                    if time.time() - t0 > 5.0:
                        break
                stream.accept_waveform(RATE, pcm)
                while rec.is_ready(stream):
                    rec.decode_stream(stream)
                txt = rec.get_result(stream)
                if txt:
                    got_speech = True
                # 只有真的听到过内容，才认端点；纯静音时靠下面的空等兜底
                if got_speech and rec.is_endpoint(stream):
                    break

        text = (rec.get_result(stream) or '').strip()
        # 模型偶尔吐出 ▁ 之类的词边界符
        text = text.replace('▁', '').replace(' ', '')
        return text
