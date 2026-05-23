import onnxruntime as ort
import numpy as np
import time
import os

class ONNXTTSEngine:
    def __init__(self, model_dir="vits_onnx"):
        # We use the FP32 model (vits_onnx) for stability. 
        # FP16 has type mismatch issues on some CPUs.
        self.model_path = os.path.join(model_dir, "model.onnx")
        from transformers import AutoTokenizer
        self.tokenizer = AutoTokenizer.from_pretrained("facebook/mms-tts-mya")
        self.sess = ort.InferenceSession(self.model_path, providers=['CPUExecutionProvider'])
        
    def synthesize(self, text):
        inputs = self.tokenizer(text, return_tensors="pt")
        input_ids = inputs['input_ids'].numpy()
        attention_mask = inputs['attention_mask'].numpy()
        
        t0 = time.time()
        outputs = self.sess.run(None, {
            'input_ids': input_ids,
            'attention_mask': attention_mask
        })
        t1 = time.time()
        
        waveform = outputs[0].squeeze()
        return waveform, 16000, t1 - t0

def main():
    import argparse
    from tts_mms import write_wav
    
    parser = argparse.ArgumentParser(description="Myanmar TTS ONNX Engine")
    parser.add_argument("text", nargs="?", default="မင်္ဂလာပါ", help="Text to synthesize")
    parser.add_argument("-o", "--output", default="onnx_output.wav", help="Output WAV file")
    args = parser.parse_args()
    
    engine = ONNXTTSEngine()
    print(f"Synthesizing: {args.text}")
    waveform, sr, duration = engine.synthesize(args.text)
    
    write_wav(args.output, waveform, sr)
    print(f"Saved to {args.output} (Inference time: {duration:.2f}s)")

if __name__ == "__main__":
    main()
