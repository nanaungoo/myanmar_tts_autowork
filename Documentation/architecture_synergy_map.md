# 🗺️ System Architecture & Synergy Map
*An analysis of your Myanmar TTS & Cinematic Dubbing Studio*

As a "vibe coder," you have built an incredibly feature-rich system very quickly. The downside is that features often get built in isolation ("silos"). This document maps out exactly what you have built and, more importantly, **how the tabs can talk to each other** to create a seamless, automated pipeline.

---

## 🛠️ The Current Tab Inventory

Here is the breakdown of the tabs currently living in your `gui/tabs/` directory:

### 1. The Input & Text Phase
*   `transcriber.py`: Extracts audio from video, runs Whisper, and splits the audio into tiny `.wav` files per line.
*   `translator.py`: Uses Gemini to translate the English transcript to Burmese.
*   `srt_processing.py`: The timeline editor where you split, merge, and fix orphaned lines (with Undo history).

### 2. The AI Intelligence Phase
*   `ai_auto.py` (AI-First): Analyzes the video/transcript, identifies characters, and auto-assigns voices.
*   `video_prompter.py`: Looks at the scene and writes prompts for AI video generators (like Sora or Runway).
*   `voice_persona.py`: Manages character archetypes and saves them to the database.

### 3. The Audio Generation Phase
*   `quick_tts.py` / `multi_lingual.py` / `prosody_lab.py`: Your testing grounds for one-off TTS generation and pacing.
*   `voice_cloning.py`: The new OmniVoice integration for zero-shot cloning.
*   `standard_render.py` / `dubbing_studio.py`: The batch processors that render the final Burmese audio lines.

### 4. The Post-Production Phase
*   `audio_processing.py`: Handles background music, noise reduction, and SFX.
*   `video_processing.py`: Stitches the final Burmese audio back onto the video.

---

## 🔗 The Missed Synergies (How Tabs Can Help Each Other)

Because you built these fast, some tabs are doing manual work that another tab has already solved. Here are the most powerful connections we can build:

### Synergy 1: Transcriber + Voice Cloning
**The Current Problem:** `voice_cloning.py` asks the user to manually browse their computer and upload a reference audio file.
**The Solution:** The `transcriber.py` *already* chops the original video into hundreds of tiny audio files (e.g., `line_1.wav`, `line_2.wav`). We can connect the database so the Voice Cloning tab simply says: *"Select a Line from the Transcriber"*, and it automatically loads that exact tiny audio clip as the reference.

### Synergy 2: Translator + OmniVoice (Emotional Prompting)
**The Current Problem:** Gemini translates text perfectly, but TTS engines often read it like a robot.
**The Solution:** When `translator.py` translates English to Burmese, we can ask Gemini to also output an **Emotion Tag** (e.g., `[Angry]`, `[Whispering]`, `[Sad]`). We then pass this tag directly into the `Voice Design Prompt` box in `voice_cloning.py` to automatically shape the actor's performance!

### Synergy 3: AI-Auto (Casting) + Voice Persona
**The Current Problem:** You have to manually assign standard MMS/Edge voices to characters.
**The Solution:** When `ai_auto.py` detects a character (e.g., "John"), it looks at John's first spoken line. It saves John's original audio snippet to the database as his `reference_audio`. Now, in `voice_persona.py`, instead of picking "ThihaNeural", you can select "OmniVoice Clone Profile". The whole movie will render using the original actors' exact voices.

### Synergy 4: Video Prompter + Audio Processing (Smart SFX)
**The Current Problem:** The video prompter knows what is happening visually, but the audio processing tab is deaf to the scene.
**The Solution:** If `video_prompter.py` analyzes a scene and says *"A rainy street in Tokyo"*, it can save the keyword `Rainy Street` to the database. The `audio_processing.py` tab can read that keyword and automatically suggest or download rain sound effects to layer behind your TTS voices!

### Synergy 5: SRT Processing + Prosody Lab
**The Current Problem:** A user renders a line, but it's too fast or slow. They have to go to the Prosody Lab, tweak it, and try again.
**The Solution:** Embed a mini-Prosody Lab directly inside the `srt_processing.py` data table. If a user clicks a line, they get a slider to stretch or compress the audio speed (`speed_multiplier`) without leaving the SRT editor.

---

## 🎯 Recommended Action Plan

If you want to start connecting these dots to make the system feel like a true enterprise product, I recommend we tackle **Synergy 1 & 3** first. 

By connecting your `tts_db.py` to the new `voice_cloning.py` tab, we can completely eliminate manual audio uploads. The system will just pull the audio files the Transcriber already created!
