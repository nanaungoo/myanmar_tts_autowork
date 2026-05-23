import onnxruntime as ort
import numpy as np
import time
from transformers import AutoTokenizer, VitsModel
import torch

def benchmark_onnx(model_path="vits_onnx/model.onnx", model_name="facebook/mms-tts-mya"):
    print("Benchmarking PyTorch vs ONNX...")
    
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    text = "မြန်မာနိုင်ငံသည် အရှေ့တောင်အာရှတွင် တည်ရှိသော နိုင်ငံဖြစ်ပါသည်။"
    inputs = tokenizer(text, return_tensors="pt")
    input_ids = inputs['input_ids'].numpy()
    attention_mask = inputs['attention_mask'].numpy()

    # Benchmark PyTorch
    model_pt = VitsModel.from_pretrained(model_name)
    model_pt.eval()
    print("Benchmarking PyTorch...")
    t0 = time.time()
    with torch.no_grad():
        for _ in range(5):
            _ = model_pt(**inputs)
    t1 = time.time()
    print(f"PyTorch avg time: {(t1 - t0) / 5:.4f}s")

    # Benchmark ONNX
    sess = ort.InferenceSession(model_path, providers=['CPUExecutionProvider'])
    print("Benchmarking ONNX...")
    t0 = time.time()
    for _ in range(5):
        _ = sess.run(None, {
            'input_ids': input_ids,
            'attention_mask': attention_mask
        })
    t1 = time.time()
    print(f"ONNX avg time: {(t1 - t0) / 5:.4f}s")

if __name__ == "__main__":
    benchmark_onnx()
