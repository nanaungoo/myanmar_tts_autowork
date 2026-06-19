# 📖 User Guide: Adding Voice Characters & Editing Subtitles

Welcome to the **Myanmar TTS Pro Studio**! This guide walk you through how to manage vocal characters (casting, scanning, and customization) and how to edit subtitles/scripts (using direct notepad bulk editing, interactive data tables, or line-by-line DSP tuning controls).

---

## 🎭 1. How to Add a New Voice Character

The application supports three powerful ways to register and configure voice characters:

### Method A: Manual Character Registration (Recommended for Custom Casts)
1. Go to the **🚀 AI-Auto (AI အလိုအလျောက်စနစ်)** tab.
2. In **Step 1 — Zero-Typing Character Casting Registry**, look at the right sidebar panel.
3. Expand the **➕ Add/Delete Custom Character** accordion.
4. Fill in the character configuration:
   - **New Actor Name**: The exact name of your character (e.g., `Narrator`, `U Mya`).
   - **Gender**: Select `Male` or `Female`. *(Note: Selecting a gender automatically re-aligns compatible prebuilt cinematic voices).*
   - **Voice**: Choose one of the prebuilt high-fidelity voices (`Aoede`, `Kore`, `Puck`, `Charon`, `Fenrir`).
   - **Preset**: Select a vocal persona preset (e.g., `Elderly Grandfather`, `Seductive Lady`, etc.) or choose **Custom Prompt**.
   - **Custom Prompt**: If you select *Custom Prompt*, type in detailed description instructions in the text box (e.g., `"a middle-aged, calm, educated Burmese teacher talking in a formal tone"`).
5. Click the **➕ Add Character** button. The character is instantly registered in the SQLite database and will appear in the **Casted Actor Registry** table!

---

### Method B: Automatic Subtitle Scanning & Auto-Mapping (AI-Auto Tab)
1. Go to the **🚀 AI-Auto (AI အလိုအလျောက်စနစ်)** tab.
2. Under **Step 2 — Automated Pipeline Synthesis**, select your casting strategy in the **Casting Mode Strategy** radio button as **Multi Character (AI Scan)**.
3. Click either:
   - **🎭 Scan Subtitles & Auto-Map Actors (Gemini)**: Leverages Gemini to analyze the scene, detect speaker names, and automatically assign voices.
   - **🎙️ XTTS-First Offline Auto-Map Actors**: Uses a local offline DSP similarity matching model to map dialogue blocks to active voice clones based on spectral cosine similarity and pitch autocorrelation.
4. The system will automatically register and populate the characters in the **Casted Actor Registry** table!

---

### Method C: Cross-Engine Voice Cloning Profile (Physical Voice Ref Sync)
1. Under **Casted Actor Registry**, select the character you want to configure.
2. Expand the **🎙️ Cross-Engine Voice Cloning Profile** accordion.
3. Upload a high-quality physical WAV file in the **WAV Reference Audio** file slot. *(If left blank, the system can automatically slice reference segments directly from your project timeline!)*
4. Click **✨ Sync Reference to AI-Mode** to register the voice clone profile and sync it with your character's AI-Mode strategy in SQLite.

---

## 📄 2. How to Edit Subtitles

Subtitles and translated text scripts can be easily edited using three fluid editing environments depending on your current workflow:

### Method A: Bulk Subtitle Copy-Pasting & Editing (Subtitle Notepad Editor)
If you have a complete SRT subtitle block and want to paste, edit, or rewrite it all in bulk:
1. Navigate to the **📄 SRT Processing (စာတန်းထိုးချိန်ညှိစနစ်)** tab.
2. Open the **📝 Subtitle Notepad Editor** sub-tab.
3. You can:
   - Click **🗄️ Load from Active DB Workspace** to fetch the current project's active subtitles in raw text.
   - Click **🔄 Sync / Load from Calibrator Upload** (or Calibrator Output) to import timing-calibrated files.
   - Or simply paste raw SRT block text directly into the notepad window.
4. Edit the text and timestamps as needed.
5. Click **💾 Sync & Save to Active DB Workspace** to validate the SRT format and save the updated script directly into the SQLite database. This instantly refreshes the timeline tables on all other tabs in perfect sync!

---

### Method B: Line-by-Line Subtitle Tuning (Dubbing Studio)
If you want to edit individual lines while fine-tuning their assigned voices, speed multipliers, and vocal pitches:
1. Go to the **🎬 Dubbing Studio (နောက်ခံစကားပြောစတူဒီယို)** tab.
2. In **Step 1 — Local Vocal Multipliers (Offline DSP)**:
   - Use the **Select Line Number to Edit** dropdown to choose the line index you wish to edit.
   - The original/translated Burmese text will immediately load in the **Subtitles Text (Myanmar)** input box.
   - Modify the subtitle text directly in this box.
   - You can also reassign the **Voice Assigned**, modify the **Voice Persona**, play the dubbed audio preview, or adjust the **Vocal Pitch Shift** and **Local Time-Stretching (Speed)** sliders.
3. Click the **✅ Update Line Text** button to update the line properties.
4. Click **💾 Save Project State** to commit all changes permanently to SQLite.

---

### Method C: Direct Interactive Editing (Review Tables)
1. Both the **Review & Edit Board** table (in the *AI-Auto* tab) and the **Timeline Editor** table (in the *Dubbing Studio* tab) are interactive dataframes!
2. You can directly **double-click** cells under the `"Myanmar Text"` or `"Text"` columns to type edits in-place.
3. If using the **Review & Edit Board**:
   - You can batch-assign character voices to multiple rows by checking their boxes in the `"Select"` column (index 0).
   - Select the target character in the dropdown, then click **🎯 Assign Actor to Line**.
   - Click **🔄 Re-synthesize Edited Lines Only** to run selective re-renders.
   - Click **✍️ CONFORM SUBTITLES TO VOICE** to run bidirectional synchronization, which rebuilds the compiled master audio track and commits the clean text back to the database!

---

> [!TIP]
> **Flow State Advice:** To keep your dubbing timeline stable, always click **💾 Save Project State** in the Dubbing Studio or **✍️ CONFORM SUBTITLES TO VOICE** in the AI-Auto tab after editing texts to ensure all timeline buffers are fully synchronized.
