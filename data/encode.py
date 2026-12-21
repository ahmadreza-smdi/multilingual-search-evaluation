"""Run locally with two matching model artifacts. No downloader or service."""
import hashlib
import json
import os
import platform
import struct
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent


def encode(artifacts, out):
    import numpy as np
    import onnxruntime as ort
    import tokenizers
    from tokenizers import Tokenizer
    from corpus import read_texts, string_keys, inputs

    meta = inputs()
    for name, item in meta["model"].items():
        if hashlib.sha256((artifacts / name).read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Unexpected model or tokenizer")
    ort.disable_telemetry_events()
    tok = Tokenizer.from_file(str(artifacts / "tokenizer.json"))
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(artifacts / "model_qint8_arm64.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    lengths = []
    def vector(s):
        seq = tok.encode(s, add_special_tokens=True)
        assert len(seq.ids) < 128 and seq.tokens[0] == "<s>" and seq.tokens[-1] == "</s>"
        lengths.append(len(seq.ids))
        x = np.array([seq.ids], dtype=np.int64)
        args = {"input_ids": x, "token_type_ids": np.zeros_like(x), "attention_mask": np.ones_like(x)}
        hidden = session.run(["last_hidden_state"], args)[0][0]
        assert hidden.shape == (len(seq.ids), 384)
        result = hidden.mean(0, dtype=np.float64)
        result /= np.linalg.norm(result)
        assert np.isfinite(result).all()
        return struct.pack("<384d", *result)

    texts = string_keys(read_texts())
    data = {s: vector(s) for s in texts}
    for s in reversed(texts):
        assert vector(s) == data[s]
    blob = b"".join(data[s] for s in texts)
    manifest = dict(python=platform.python_version(), machine=platform.machine(),
                    numpy=np.__version__, onnxruntime=ort.__version__,
                    tokenizers=tokenizers.__version__, providers=session.get_providers(),
                    reverse_identical=True, inputs=len(texts), longest=max(lengths),
                    order_sha256=hashlib.sha256("\n".join(texts).encode()).hexdigest(),
                    vectors_sha256=hashlib.sha256(blob).hexdigest())
    out.mkdir(parents=True, exist_ok=True)
    with (out / "vectors.bin").open("xb") as f:
        f.write(blob)
    with (out / "Runtime.json").open("x", encoding="utf8") as f:
        f.write(json.dumps(manifest, indent=2)+"\n")
    print(manifest)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Run python3 encode.py ARTIFACT_FOLDER EMPTY_OUTPUT_FOLDER with assertions enabled.")
    encode(Path(sys.argv[1]), Path(sys.argv[2]))
