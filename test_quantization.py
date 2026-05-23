import torch
from transformers import VitsModel, AutoTokenizer
import time
import os

def test_quantization(model_name="facebook/mms-tts-mya"):
    print(f"Testing quantization for {model_name}...")
    
    # Load original model
    model = VitsModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model.eval()

    # Sample text
    text = "မြန်မာနိုင်ငံသည် အရှေ့တောင်အာရှတွင် တည်ရှိသော နိုင်ငံဖြစ်ပါသည်။"
    inputs = tokenizer(text, return_tensors="pt")

    # Benchmark original
    print("Benchmarking original model (FP32)...")
    t0 = time.time()
    with torch.no_grad():
        for _ in range(5):
            _ = model(**inputs)
    t1 = time.time()
    print(f"Original avg time: {(t1 - t0) / 5:.4f}s")

    # Dynamic quantization
    print("Applying dynamic quantization (Linear layers)...")
    quantized_model = torch.quantization.quantize_dynamic(
        model, {torch.nn.Linear}, dtype=torch.qint8
    )

    # Benchmark quantized
    print("Benchmarking quantized model (INT8 Linear)...")
    t0 = time.time()
    with torch.no_grad():
        for _ in range(5):
            _ = quantized_model(**inputs)
    t1 = time.time()
    print(f"Quantized avg time: {(t1 - t0) / 5:.4f}s")

    # Check size
    torch.save(model.state_dict(), "model_fp32.pth")
    torch.save(quantized_model.state_dict(), "model_int8.pth")
    
    fp32_size = os.path.getsize("model_fp32.pth") / (1024 * 1024)
    int8_size = os.path.getsize("model_int8.pth") / (1024 * 1024)
    
    print(f"Original size: {fp32_size:.2f} MB")
    print(f"Quantized size: {int8_size:.2f} MB")
    print(f"Size reduction: {(1 - int8_size/fp32_size)*100:.2f}%")

    # Clean up
    os.remove("model_fp32.pth")
    os.remove("model_int8.pth")

if __name__ == "__main__":
    test_quantization()
