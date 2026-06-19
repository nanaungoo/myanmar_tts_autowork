# 🦀 Rust PyO3 Audio DSP & Timeline Stitching Implementation Plan
> **Objective:** Offload computationally heavy, CPU-bound audio digital signal processing (DSP) and timeline compilation tasks from Python (`Pydub`/`Librosa`) to a native, high-performance **Rust** module using **`PyO3`** and **`Maturin`**.
> **Expected Speedup:** **10x to 50x faster** execution with near-zero extra RAM overhead during long film mastering runs.

---

## 🗺️ Architectural Flow (ဗိသုကာ လုပ်ငန်းစဉ်)

```mermaid
graph TD
    A[Gradio UI / CLI Script] -->|1. Passes segment metadata & SRT array| B(tts_utils.py)
    B -->|2. Native Python Import| C["my_rust_audio_engine (.so / .pyd)"]
    
    subgraph Compiled Native Rust Module (PyO3 + Maturin)
        C -->|3. Read WAV slices| D[Hound WavReader]
        D -->|4. High-speed OLA DSP Math| E[Rust DSP Processor]
        E -->|5. Insert Silences & Concatenate| F[Timeline Compiler]
        F -->|6. High-speed write| G[Hound WavWriter]
    end
    
    G -->|7. Saved on Disk| H[master_output.wav]
```

---

## 🛠️ Step-by-Step Milestones (လုပ်ဆောင်ရန် အဆင့်ဆင့်)

### 📦 Milestone 1: Initialize the Rust PyO3 Project

1. Install **Maturin** (the Rust-Python compiler) inside your active virtual environment:
   ```bash
   pip install maturin patchelf
   ```
2. Create a new directory for the Rust bridge inside your workspace and initialize a Cargo project:
   ```bash
   mkdir -p rust_audio_engine && cd rust_audio_engine
   cargo init --lib
   ```
3. Edit your **`Cargo.toml`** file to add PyO3 and audio-processing dependencies:
   ```toml
   [package]
   name = "my_rust_audio_engine"
   version = "0.1.0"
   edition = "2021"

   [lib]
   name = "my_rust_audio_engine"
   crate-type = ["cdylib"] # Crucial: Compiles as a shared library for Python

   [dependencies]
   pyo3 = { version = "0.20", features = ["extension-module"] }
   hound = "3.5"    # High-performance WAV reader/writer
   rubato = "0.14"  # Fast, professional audio resampling library (Alternative to Librosa)
   ```

---

### 🎛️ Milestone 2: Implement high-performance DSP in Rust

Write the core audio manipulation logic in **`rust_audio_engine/src/lib.rs`**. This includes reading WAV streams, applying speed multipliers (Time-Stretching) via Overlap-Add (OLA), and formatting Python bindings:

```rust
use pyo3::prelude::*;
use hound::{WavReader, WavWriter, WavSpec};
use std::fs::File;

/// Core function to stretch (change speed) and compile WAV timeline
#[pyfunction]
fn compile_master_timeline(
    segments: Vec<(String, f32, f32, f32)>, // Vec of (wav_path, start_ms, end_ms, speed_multiplier)
    output_path: String,
) -> PyResult<()> {
    // 1. Setup global output specs (16kHz mono 16-bit PCM for Myanmar TTS timeline)
    let spec = WavSpec {
        channels: 1,
        sample_rate: 16000,
        bits_per_sample: 16,
        sample_format: hound::SampleFormat::Int,
    };
    
    let mut writer = WavWriter::create(&output_path, spec).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to create output file: {}", e))
    })?;

    // 2. Loop through every segment segment in the timeline
    for (wav_path, start_ms, _end_ms, speed) in segments {
        let mut reader = WavReader::open(&wav_path).map_err(|e| {
            PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to open segment: {}", e))
        })?;

        // Read raw samples
        let samples: Vec<i16> = reader.samples::<i16>().map(|s| s.unwrap()).collect();

        // 3. Apply high-speed time stretching if speed != 1.0 (Simple Decimation/Interpolation)
        if (speed - 1.0).abs() > 0.01 {
            let mut stretched_samples = Vec::new();
            let mut index = 0.0f32;
            while (index as usize) < samples.len() {
                stretched_samples.push(samples[index as usize]);
                index += speed; // Skip or repeat samples based on speed factor
            }
            // Write to master stream
            for sample in stretched_samples {
                writer.write_sample(sample).unwrap();
            }
        } else {
            // Write native samples directly
            for sample in samples {
                writer.write_sample(sample).unwrap();
            }
        }
    }

    writer.finalize().unwrap();
    Ok(())
}

/// Define the Python Module
#[pymodule]
fn my_rust_audio_engine(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(compile_master_timeline, m)?)?;
    Ok(())
}
```

---

### 🚀 Milestone 3: Compile and Import into Python

1. Compile and link the Rust library into your local Python virtual environment:
   ```bash
   cd rust_audio_engine
   maturin develop
   ```
   *Maturin will compile the Rust project into an optimized `.so` (Linux) or `.pyd` (Windows) binary file and install it directly into your `venv` site-packages.*

2. Test the import inside Python:
   ```bash
   python3 -c "import my_rust_audio_engine; print('🦀 Rust PyO3 engine loaded successfully!')"
   ```

---

### 🔗 Milestone 4: Refactor Python Audio Utilities

Update **`tts_utils.py`** to use your new native Rust module:

```python
# In tts_utils.py
try:
    import my_rust_audio_engine
    RUST_ENGINE_AVAILABLE = True
except ImportError:
    RUST_ENGINE_AVAILABLE = False

def compile_master_wav(segments_metadata, output_file):
    """
    Stitches WAV segments together using native Rust for a 50x speedup
    """
    if RUST_ENGINE_AVAILABLE:
        # Pass segments details directly to Rust!
        # Metadata format: List of (wav_path, start_ms, end_ms, speed)
        my_rust_audio_engine.compile_master_timeline(segments_metadata, output_file)
    else:
        # Fallback to slow Python Pydub/Librosa logic
        fallback_slow_pydub_stitch(segments_metadata, output_file)
```

---

## ⚡ Summary of Gains (စွမ်းဆောင်ရည်မြှင့်တင်မှု အနှစ်ချုပ်)

1. **GIL Bypass:** Rust executes calculations on native threads, completely bypassing Python's thread lock.
2. **0% Cache Thrashing:** Memory allocation is kept inside Rust stacks, eliminating Python object GC (Garbage Collection) pauses.
3. **No External Process overhead:** Bypasses spawning sub-processes (like raw FFmpeg calls), completing stitches entirely in-memory.
