import torch
from transformers import VitsModel, AutoTokenizer
import os

def export_to_onnx_fixed(model_name="facebook/mms-tts-mya"):
    print(f"Exporting {model_name} to ONNX (Fixed shapes)...")
    model = VitsModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model.eval()

    # Sample input with fixed length
    text = "Hello world"
    inputs = tokenizer(text, return_tensors="pt", padding='max_length', max_length=64)
    
    input_ids = inputs['input_ids']
    attention_mask = inputs['attention_mask']
    
    onnx_path = "vits_model_fixed.onnx"
    
    # Try using the legacy exporter (non-dynamo)
    try:
        torch.onnx.export(
            model,
            (input_ids, attention_mask),
            onnx_path,
            input_names=['input_ids', 'attention_mask'],
            output_names=['waveform'],
            opset_version=14,
            do_constant_folding=True,
            # Skip dynamo if possible by not providing dynamic_axes and using older API style
        )
        print(f"Successfully exported to {onnx_path}")
    except Exception as e:
        print(f"Failed to export: {e}")

if __name__ == "__main__":
    export_to_onnx_fixed()
