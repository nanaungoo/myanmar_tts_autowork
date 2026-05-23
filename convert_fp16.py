import onnx
from onnxconverter_common import float16
import os

def convert_to_fp16(input_path="vits_onnx/model.onnx", output_path="vits_onnx_fp16/model.onnx"):
    print(f"Converting {input_path} to FP16...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    model = onnx.load(input_path)
    model_fp16 = float16.convert_float_to_float16(model)
    onnx.save(model_fp16, output_path)
    
    orig_size = os.path.getsize(input_path) / (1024 * 1024)
    new_size = os.path.getsize(output_path) / (1024 * 1024)
    print(f"Original size: {orig_size:.2f} MB")
    print(f"FP16 size: {new_size:.2f} MB")
    print(f"Size reduction: {(1 - new_size/orig_size)*100:.2f}%")

if __name__ == "__main__":
    convert_to_fp16()
