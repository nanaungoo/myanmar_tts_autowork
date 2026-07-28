import torch
from transformers import VitsModel, AutoTokenizer
import os

def export_to_onnx(model_name="facebook/mms-tts-mya"):
    print(f"Exporting {model_name} to ONNX...")
    model = VitsModel.from_pretrained(model_name)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model.eval()

    # Sample input
    text = "Hello world"
    inputs = tokenizer(text, return_tensors="pt")
    
    # We need to provide dummy inputs for tracing/export
    # VitsModel has multiple inputs: input_ids, attention_mask, etc.
    input_ids = inputs['input_ids']
    attention_mask = inputs['attention_mask']
    
    onnx_path = "vits_model.onnx"
    
    try:
        torch.onnx.export(
            model,
            (input_ids, attention_mask),
            onnx_path,
            input_names=['input_ids', 'attention_mask'],
            output_names=['waveform'],
            dynamic_axes={
                'input_ids': {0: 'batch', 1: 'sequence'},
                'attention_mask': {0: 'batch', 1: 'sequence'},
                'waveform': {0: 'batch', 1: 'time'}
            },
            opset_version=14
        )
        print(f"Successfully exported to {onnx_path}")
    except Exception as e:
        print(f"Failed to export: {e}")

if __name__ == "__main__":
    export_to_onnx()
