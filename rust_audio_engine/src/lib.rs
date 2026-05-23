use pyo3::prelude::*;
use hound::{WavReader, WavWriter, WavSpec};
use std::f32::consts::PI;

fn parse_timestamp_to_ms(ts: &str) -> i64 {
    let parts: Vec<&str> = ts.trim().split(':').collect();
    if parts.len() != 3 {
        return 0;
    }
    let hours: i64 = parts[0].parse().unwrap_or(0);
    let minutes: i64 = parts[1].parse().unwrap_or(0);
    let sec_parts: Vec<&str> = parts[2].split(|c| c == ',' || c == '.').collect();
    let seconds: i64 = sec_parts[0].parse().unwrap_or(0);
    let ms: i64 = if sec_parts.len() > 1 {
        sec_parts[1].parse().unwrap_or(0)
    } else {
        0
    };
    hours * 3600_000 + minutes * 60_000 + seconds * 1000 + ms
}

fn format_ms_to_timestamp(ms: i64) -> String {
    let sign = if ms < 0 { "-" } else { "" };
    let abs_ms = ms.abs();
    let hours = abs_ms / 3600_000;
    let minutes = (abs_ms % 3600_000) / 60_000;
    let seconds = (abs_ms % 60_000) / 1000;
    let milliseconds = abs_ms % 1000;
    format!("{}{:02}:{:02}:{:02},{:03}", sign, hours, minutes, seconds, milliseconds)
}


fn hanning_window(size: usize) -> Vec<f32> {
    let mut window = Vec::with_capacity(size);
    for i in 0..size {
        let val = 0.5 * (1.0 - (2.0 * PI * i as f32 / (size - 1) as f32).cos());
        window.push(val);
    }
    window
}

fn change_speed_ola(audio: &[f32], speed: f32) -> Vec<f32> {
    if speed == 1.0 || speed <= 0.0 {
        return audio.to_vec();
    }
    let frame_size = 1024;
    let hop_out = 256;
    let hop_in = (hop_out as f32 * speed) as usize;
    
    let new_length = (audio.len() as f32 / speed) as usize;
    let buffer_size = new_length + frame_size;
    let mut output = vec![0.0f32; buffer_size];
    let mut weights = vec![0.0f32; buffer_size];
    let window = hanning_window(frame_size);
    
    let mut in_pos = 0;
    let mut out_pos = 0;
    
    while in_pos + frame_size < audio.len() && out_pos + frame_size < buffer_size {
        for i in 0..frame_size {
            output[out_pos + i] += audio[in_pos + i] * window[i];
            weights[out_pos + i] += window[i];
        }
        in_pos += hop_in;
        out_pos += hop_out;
    }
    
    for i in 0..new_length {
        if weights[i] > 1e-6 {
            output[i] /= weights[i];
        }
    }
    output.truncate(new_length);
    output
}

fn shift_pitch_linear(audio: &[f32], n_semitones: f32) -> Vec<f32> {
    if n_semitones == 0.0 {
        return audio.to_vec();
    }
    let factor = 2.0f32.powf(n_semitones / 12.0);
    let new_length = (audio.len() as f32 / factor) as usize;
    let mut output = Vec::with_capacity(new_length);
    
    for i in 0..new_length {
        let pos = i as f32 * factor;
        let idx = pos.floor() as usize;
        let frac = pos - pos.floor();
        if idx + 1 < audio.len() {
            let val = audio[idx] * (1.0 - frac) + audio[idx + 1] * frac;
            output.push(val);
        } else if idx < audio.len() {
            output.push(audio[idx]);
        }
    }
    output
}

fn apply_gain(samples: &mut [f32], gain_db: f32) {
    let factor = 10.0f32.powf(gain_db / 20.0);
    for sample in samples.iter_mut() {
        *sample *= factor;
    }
}

fn apply_fades(samples: &mut [f32], sample_rate: u32, fade_in_sec: f32, fade_out_sec: f32) {
    let len = samples.len();
    let fade_in_samples = (fade_in_sec * sample_rate as f32) as usize;
    let fade_in_samples = fade_in_samples.min(len);
    
    for i in 0..fade_in_samples {
        let ratio = i as f32 / fade_in_samples as f32;
        samples[i] *= ratio;
    }
    
    let fade_out_samples = (fade_out_sec * sample_rate as f32) as usize;
    let fade_out_samples = fade_out_samples.min(len - fade_in_samples);
    let start_fade_out = len - fade_out_samples;
    for i in 0..fade_out_samples {
        let ratio = 1.0 - (i as f32 / fade_out_samples as f32);
        samples[start_fade_out + i] *= ratio;
    }
}

fn apply_highpass(samples: &mut [f32], sample_rate: u32, cutoff_hz: f32) {
    if cutoff_hz <= 0.0 {
        return;
    }
    let dt = 1.0 / sample_rate as f32;
    let rc = 1.0 / (2.0 * PI * cutoff_hz);
    let alpha = rc / (rc + dt);
    
    let mut prev_x = 0.0;
    let mut prev_y = 0.0;
    
    for x in samples.iter_mut() {
        let curr_x = *x;
        let y = alpha * (prev_y + curr_x - prev_x);
        prev_x = curr_x;
        prev_y = y;
        *x = y;
    }
}

fn apply_reverse(samples: &mut [f32]) {
    samples.reverse();
}

fn read_wav_f32(path: &str) -> Result<(Vec<f32>, u32), hound::Error> {
    let mut reader = WavReader::open(path)?;
    let spec = reader.spec();
    let sample_rate = spec.sample_rate;
    let num_channels = spec.channels as usize;
    
    let raw_samples: Vec<f32> = match spec.sample_format {
        hound::SampleFormat::Int => {
            reader.samples::<i16>()
                .map(|s| s.unwrap_or(0) as f32 / 32768.0)
                .collect()
        }
        hound::SampleFormat::Float => {
            reader.samples::<f32>()
                .map(|s| s.unwrap_or(0.0))
                .collect()
        }
    };

    if num_channels > 1 {
        let mut mono_samples = Vec::with_capacity(raw_samples.len() / num_channels);
        for chunk in raw_samples.chunks(num_channels) {
            let sum: f32 = chunk.iter().sum();
            mono_samples.push(sum / num_channels as f32);
        }
        Ok((mono_samples, sample_rate))
    } else {
        Ok((raw_samples, sample_rate))
    }
}

fn write_wav_f32(path: &str, samples: &[f32], sample_rate: u32) -> Result<(), hound::Error> {
    let spec = WavSpec {
        channels: 1,
        sample_rate,
        bits_per_sample: 16,
        sample_format: hound::SampleFormat::Int,
    };
    let mut writer = WavWriter::create(path, spec)?;
    for &sample in samples {
        let clamped = sample.clamp(-1.0, 1.0);
        let val = (clamped * 32767.0) as i16;
        writer.write_sample(val)?;
    }
    writer.finalize()?;
    Ok(())
}

/// PyO3 dynamic wrappers
#[pyfunction]
fn py_change_speed(audio: Vec<f32>, speed: f32) -> PyResult<Vec<f32>> {
    Ok(change_speed_ola(&audio, speed))
}

#[pyfunction]
fn py_shift_pitch(audio: Vec<f32>, semitones: f32) -> PyResult<Vec<f32>> {
    Ok(shift_pitch_linear(&audio, semitones))
}

#[pyfunction]
fn py_stitch_files(segments: Vec<(String, f32, f32)>, output_path: String, sample_rate: u32) -> PyResult<()> {
    let mut final_samples = Vec::new();
    for (path, speed, semitones) in segments {
        if let Ok((samples, _)) = read_wav_f32(&path) {
            let stretched = change_speed_ola(&samples, speed);
            let shifted = shift_pitch_linear(&stretched, semitones);
            final_samples.extend(shifted);
        }
    }
    write_wav_f32(&output_path, &final_samples, sample_rate).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Hound WAV writing error: {}", e))
    })?;
    Ok(())
}

#[pyfunction]
fn process_video_output(
    py: Python<'_>,
    video_path: String,
    audio_path: String,
    srt_path: String,
    output_path: String,
    burn_subtitles: bool,
    preset: String,
    py_callback: PyObject,
) -> PyResult<()> {
    use std::process::{Command, Stdio};
    use std::io::{BufRead, BufReader};
    use regex::Regex;

    let mut args = vec![
        "-y".to_string(),
        "-i".to_string(), video_path,
        "-i".to_string(), audio_path,
    ];

    if burn_subtitles && !srt_path.is_empty() {
        args.push("-vf".to_string());
        args.push(format!("subtitles='{}'", srt_path));
    }

    args.extend(vec![
        "-map".to_string(), "0:v:0".to_string(),
        "-map".to_string(), "1:a:0".to_string(),
        "-c:v".to_string(), if burn_subtitles && !srt_path.is_empty() { "libx264".to_string() } else { "copy".to_string() },
        "-preset".to_string(), preset,
        "-c:a".to_string(), "aac".to_string(),
        "-shortest".to_string(),
        "-progress".to_string(), "pipe:1".to_string(),
        output_path,
    ]);

    let mut child = Command::new("ffmpeg")
        .args(&args)
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to spawn FFmpeg: {}", e)))?;

    let stdout = child.stdout.take().ok_or_else(|| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>("Failed to capture FFmpeg stdout")
    })?;

    let reader = BufReader::new(stdout);
    let re_time = Regex::new(r"out_time_ms=(\d+)").unwrap();

    for line in reader.lines() {
        if let Ok(l) = line {
            if let Some(caps) = re_time.captures(&l) {
                let time_ms: u64 = caps[1].parse().unwrap_or(0);
                let progress_ratio = (time_ms as f32) / 10_000_000.0;
                let _ = py_callback.call1(py, (progress_ratio,));
            }
        }
    }

    child.wait()?;
    Ok(())
}

#[pyfunction]
fn shift_srt_timing(
    input_path: String,
    output_path: String,
    shift_ms: i64,
    speed_scale: f64,
) -> PyResult<()> {
    use std::fs::File;
    use std::io::{Write, Read};
    
    let mut file = File::open(&input_path).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to open input SRT: {}", e))
    })?;
    let mut contents = String::new();
    file.read_to_string(&mut contents).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to read input SRT: {}", e))
    })?;
    
    let mut out_file = File::create(&output_path).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to create output SRT: {}", e))
    })?;
    
    let blocks: Vec<&str> = contents.split("\n\n").collect();
    
    for block in blocks {
        let lines: Vec<&str> = block.lines().filter(|l| !l.trim().is_empty()).collect();
        if lines.len() < 3 {
            continue;
        }
        
        let index_str = lines[0].trim();
        let timing_line = lines[1];
        let text_lines = &lines[2..];
        
        let time_parts: Vec<&str> = timing_line.split("-->").collect();
        if time_parts.len() != 2 {
            continue;
        }
        
        let start_ms = parse_timestamp_to_ms(time_parts[0]);
        let end_ms = parse_timestamp_to_ms(time_parts[1]);
        
        let new_start = (start_ms as f64 * speed_scale) as i64 + shift_ms;
        let new_end = (end_ms as f64 * speed_scale) as i64 + shift_ms;
        
        let new_start_str = format_ms_to_timestamp(new_start);
        let new_end_str = format_ms_to_timestamp(new_end);
        
        let text = text_lines.join("\n");
        
        writeln!(out_file, "{}", index_str)?;
        writeln!(out_file, "{} --> {}", new_start_str, new_end_str)?;
        writeln!(out_file, "{}\n", text)?;
    }
    
    Ok(())
}

#[pyfunction]
fn parse_srt_to_dict(
    py: Python<'_>,
    input_path: String,
) -> PyResult<Vec<PyObject>> {
    use std::fs::File;
    use std::io::Read;
    
    let mut file = File::open(&input_path).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to open SRT: {}", e))
    })?;
    let mut contents = String::new();
    file.read_to_string(&mut contents).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Failed to read SRT: {}", e))
    })?;
    
    let mut py_entries = Vec::new();
    
    let blocks: Vec<&str> = contents.split("\n\n").collect();
    for block in blocks {
        let lines: Vec<&str> = block.lines().filter(|l| !l.trim().is_empty()).collect();
        if lines.len() < 3 {
            continue;
        }
        
        let index_str = lines[0].trim();
        let index: i32 = index_str.parse().unwrap_or(0);
        let timing_line = lines[1];
        let text_lines = &lines[2..];
        
        let time_parts: Vec<&str> = timing_line.split("-->").collect();
        if time_parts.len() != 2 {
            continue;
        }
        
        let start_ms = parse_timestamp_to_ms(time_parts[0]);
        let end_ms = parse_timestamp_to_ms(time_parts[1]);
        
        let start_sec = start_ms as f64 / 1000.0;
        let end_sec = end_ms as f64 / 1000.0;
        let duration_sec = end_sec - start_sec;
        let text = text_lines.join("\n");
        
        let dict = pyo3::types::PyDict::new(py);
        dict.set_item("index", index)?;
        dict.set_item("start_sec", start_sec)?;
        dict.set_item("end_sec", end_sec)?;
        dict.set_item("duration_sec", duration_sec)?;
        dict.set_item("text", text)?;
        
        py_entries.push(dict.to_object(py));
    }
    
    Ok(py_entries)
}

fn apply_noise_gate(samples: &mut [f32], threshold: f32) {
    if threshold <= 0.0 {
        return;
    }
    for sample in samples.iter_mut() {
        if sample.abs() < threshold {
            *sample = 0.0;
        }
    }
}

fn strip_silence(samples: &[f32], threshold: f32) -> Vec<f32> {
    if threshold <= 0.0 || samples.is_empty() {
        return samples.to_vec();
    }
    let mut start_idx = 0;
    while start_idx < samples.len() && samples[start_idx].abs() < threshold {
        start_idx += 1;
    }
    let mut end_idx = samples.len();
    while end_idx > start_idx && samples[end_idx - 1].abs() < threshold {
        end_idx -= 1;
    }
    samples[start_idx..end_idx].to_vec()
}

#[pyfunction]
fn process_audio_dsp(
    input_path: String,
    output_path: String,
    gain_db: f32,
    fade_in_sec: f32,
    fade_out_sec: f32,
    highpass_cutoff: f32,
    reverse: bool,
    gate_threshold: f32,
    strip_threshold: f32,
) -> PyResult<()> {
    let (mut samples, sample_rate) = read_wav_f32(&input_path).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Hound WAV reading error: {}", e))
    })?;
    
    if strip_threshold > 0.0 {
        samples = strip_silence(&samples, strip_threshold);
    }
    
    if gain_db != 0.0 {
        apply_gain(&mut samples, gain_db);
    }
    
    if gate_threshold > 0.0 {
        apply_noise_gate(&mut samples, gate_threshold);
    }
    
    if fade_in_sec > 0.0 || fade_out_sec > 0.0 {
        apply_fades(&mut samples, sample_rate, fade_in_sec, fade_out_sec);
    }
    
    if highpass_cutoff > 0.0 {
        apply_highpass(&mut samples, sample_rate, highpass_cutoff);
    }
    
    if reverse {
        apply_reverse(&mut samples);
    }
    
    write_wav_f32(&output_path, &samples, sample_rate).map_err(|e| {
        PyErr::new::<pyo3::exceptions::PyIOError, _>(format!("Hound WAV writing error: {}", e))
    })?;
    
    Ok(())
}

#[pymodule]
fn my_rust_audio_engine(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(py_change_speed, m)?)?;
    m.add_function(wrap_pyfunction!(py_shift_pitch, m)?)?;
    m.add_function(wrap_pyfunction!(py_stitch_files, m)?)?;
    m.add_function(wrap_pyfunction!(process_video_output, m)?)?;
    m.add_function(wrap_pyfunction!(shift_srt_timing, m)?)?;
    m.add_function(wrap_pyfunction!(parse_srt_to_dict, m)?)?;
    m.add_function(wrap_pyfunction!(process_audio_dsp, m)?)?;
    Ok(())
}
