# 🤖 Automated Headless Mode & Scripting Guide (နောက်ကွယ်မှ အလိုအလျောက်မောင်းနှင်ခြင်း လမ်းညွှန်)
> **Target Audience:** Fresh users / IT Beginners (အခြေခံ IT နည်းပညာရှင်များနှင့် အစပြုသူများအတွက်)
> **Languages:** Simple English & Myanmar (မြန်မာဘာသာ)

---

## 🌟 1. What is Automated Headless Mode? (Headless Mode ဆိုတာ ဘာလဲ?)

### **Simple English:**
**Headless Mode** means running a program entirely in the background without any visual user interface (GUI) or browser window. 
*   **Why use it?** If you are running your TTS on a remote server, or want an AI agent to automatically dub files overnight, opening a browser is slow and wastes memory. Headless scripting is fast, lightweight, and perfect for automation.
*   We use **`automate_agent_bridge.py`** to achieve this. It directly processes files, triggers engines, and exports audio from your terminal.

### **မြန်မာဘာသာ:**
**Headless Mode** ဆိုသည်မှာ visual user interface (GUI) သို့မဟုတ် browser window တစ်ခုခုကို မျက်စိဖြင့်မြင်ရအောင် ဖွင့်စရာမလိုဘဲ ကွန်ပျူတာနောက်ကွယ်တွင် တိတ်တဆိတ် သီးသန့်မောင်းနှင်ခြင်း ဖြစ်သည်။
*   **အဘယ်ကြောင့်သုံးသနည်း?** အသံပြောင်းသည့်လုပ်ငန်းကို remote server ပေါ်တွင် run လိုသည့်အခါ သို့မဟုတ် စာရွက်စာတမ်းဖိုင်ရာပေါင်းများစွာကို AI စနစ်ဖြင့် ညလုံးပေါက် အလိုအလျောက် အသံပြောင်းခိုင်းလိုသည့်အခါ browser ကိုဖွင့်ခြင်းသည် hardware resource (RAM) ကို ဖြုန်းတီးရာကျသည်။ Headless mode သည် ပိုမိုမြန်ဆန်ပြီး RAM စားသုံးမှု အလွန်နည်းပါးစေသည်။
*   ဤလုပ်ငန်းအတွက် ကျွန်ုပ်တို့သည် **`automate_agent_bridge.py`** automation script ကို အသုံးပြုသည်။ ၎င်းသည် command ဖြင့် တိုက်ရိုက် processing လုပ်ပေးနိုင်သည်။

---

## 🛠️ 2. Step-by-Step CLI Setup (စတင်ပြင်ဆင်ခြင်း အဆင့်များ)

Before running the headless script, make sure your Python virtual environment is activated and dependencies are installed.
(Headless script ကို မ run မီ သင့် virtual environment နှင့် dependencies များ တပ်ဆင်ပြီးစီးကြောင်း အရင်သေချာစေရပါမည် -)

```bash
# 1. Enter the project folder (ပရောဂျက် folder ထဲသို့ဝင်ရန်)
cd /home/nanaungoo/Desktop/test_for_autowork

# 2. Activate Python environment (Python workspace ကို နှိုးရန်)
source venv/bin/activate
```

---

## 🚀 3. How to Run Headless Jobs (နောက်ကွယ်မှ အလိုအလျောက် မောင်းနှင်ပုံ)

You can call the automation bridge script directly from your terminal using simple command-line arguments:
(အောက်ပါ command structures များကို အသုံးပြု၍ terminal မှ တိုက်ရိုက် အသံပြောင်းလုပ်ငန်းများကို စတင်ခိုင်းစေနိုင်ပါသည် -)

### **Basic Command (အခြေခံ အသုံးပြုပုံ):**
```bash
python3 automate_agent_bridge.py --srt ./subtitles.srt --voice facebook/mms-tts-mya
```

### **Advanced Command with Custom Outputs (အဆင့်မြင့် ရွေးချယ်စရာများဖြင့် အသုံးပြုပုံ):**
```bash
python3 automate_agent_bridge.py \
  --srt /path/to/subtitles.srt \
  --voice facebook/mms-tts-mya \
  --output /path/to/final_dubbed_master.wav \
  --speed 1.1 \
  --pitch 1.0
```

---

## 🔍 4. Understanding Command Options (Command Options များ ရှင်းလင်းချက်)

Here is a breakdown of the variables you can pass to the headless script:
(အောက်ပါတို့သည် script ထဲသို့ လှမ်းထည့်ပေးနိုင်သော parameters များ ဖြစ်ကြသည် -)

| Parameter (သတ်မှတ်ချက်) | Type (အမျိုးအစား) | Default (ပုံမှန်တန်ဖိုး) | Description & Translation (ရှင်းလင်းချက်) |
|---|---|---|---|
| `--srt` | File Path | *Required* | Path to your input `.srt` subtitle file.<br>(အသံပြောင်းလိုသည့် `.srt` subtitle ဖိုင်လမ်းကြောင်း။) |
| `--voice` | String | `facebook/mms-tts-mya` | Model identifier code for offline vocal engine.<br>(အသုံးပြုလိုသော TTS engine model identifier code။) |
| `--output` | File Path | `master_output.wav` | Destination where the final audio track will be saved.<br>(ထွက်လာမည့် အသံဖိုင်အား သိမ်းဆည်းမည့် လမ်းကြောင်း။) |
| `--speed` | Float | `1.0` | Speed multiplier for time-stretching (e.g., `1.1` makes it 10% faster).<br>(အသံနှုန်းမြန်နှုန်းမြှင့်တင်မှု - ဥပမာ `1.1` သည် ၁၀% ပိုမြန်စေသည်။) |
| `--pitch` | Float | `1.0` | Pitch multiplier (e.g., `1.2` makes the voice squeakier/higher).<br>(အသံတုန်ခါနှုန်းမြှင့်တင်မှု - ဥပမာ `1.2` သည် အသံကို ပိုမိုစူးရှစေသည်။) |

---

## 🗺️ 5. Inside the Automation Bridge (Script ၏ အလုပ်လုပ်ပုံ ဖွဲ့စည်းပုံ)

Here is how **`automate_agent_bridge.py`** processes your request from start to finish:
(အောက်ပါ flowchart သည် script တစ်ခုလုံး စတင်ချိန်မှ ပြီးဆုံးချိန်အထိ backend ၌ အလုပ်လုပ်ပုံကို ပြသခြင်းဖြစ်သည် -)

```mermaid
graph TD
    Start[1. Trigger command line script] --> ReadSRT(2. Read and parse input SRT file)
    ReadSRT --> DBInit(3. Initialize SQLite DB registry & check actor casting)
    DBInit --> EngineSelect{4. Select Voice Engine}
    
    EngineSelect -->|MMS Offline| MMS[Run facebook/mms-tts VITS model]
    EngineSelect -->|Edge Online| Edge[Run Neural Microsoft voice API]
    
    MMS --> PitchShift(5. Apply Pitch & Speed multipliers via Librosa DSP)
    Edge --> PitchShift
    
    PitchShift --> SaveSegments(6. Write wav audio slices to tts_output/)
    SaveSegments --> MasterCompile(7. Concatenate segments based on SRT timestamps)
    MasterCompile --> Output[8. Save master_output.wav & Complete run!]
```

---

## 🛠️ 6. Troubleshooting Headless Errors (အခြေခံပြဿနာဖြေရှင်းခြင်း)

### **Error 1: ModuleNotFoundError: No module named 'soundfile'**
*   **Cause:** The sound processing package is missing from your active virtual environment.
*   **Fix:** Ensure you have activated your `venv` first. If already active, manually install the library:
*   **ဖြေရှင်းနည်း:** virtual environment (`venv`) အား activate လုပ်ရန် မေ့လျော့နေခြင်းဖြစ်သည်။ Activate လုပ်ထားသော်လည်း ဤ error ပြပါက အောက်ပါအတိုင်း manual install တင်ပေးပါ -
```bash
pip install soundfile librosa
```

### **Error 2: FFmpeg is not installed (or not found in PATH)**
*   **Cause:** The system needs FFmpeg to cut and merge audio slices.
*   **Fix:** Install FFmpeg on your Linux operating system:
*   **ဖြေရှင်းနည်း:** စနစ်မှ အသံဖိုင်များကို ပေါင်းစပ်ရန် FFmpeg လိုအပ်ပါသည်။ အောက်ပါအတိုင်း install ပြုလုပ်ပါ -
```bash
sudo apt update
sudo apt install -y ffmpeg
```

### **Error 3: Model download fails or takes too long**
*   **Cause:** The Meta MMS-TTS model is being downloaded for the first time over a slow internet connection.
*   **Fix:** Do not abort the process! The model is around 100MB and will be saved in `.cache/huggingface/` permanently. Subsequent runs will boot instantly.
*   **ဖြေရှင်းနည်း:** Model အား HuggingFace မှ ပထမဆုံးအကြိမ် download ဆွဲနေခြင်းဖြစ်သဖြင့် အနည်းငယ် စောင့်ဆိုင်းပေးပါ။ ဒုတိယအကြိမ် run ပါက website မှ ထပ်ဆွဲစရာမလိုတော့ဘဲ တိုက်ရိုက် မောင်းနှင်သွားမည် ဖြစ်သည်။
