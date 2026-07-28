entry = """
---
### 🛠️ Task: Investigating Translation Process HTTP 500 Error
**User Intent:** အသုံးပြုသူမှ Dubbing Studio အတွင်း Batch Translation လုပ်ဆောင်ရာတွင် ယခင်က ဖြေရှင်းပေးခဲ့သော်လည်း `HTTP 500 Server Error` ဖြင့် ထပ်မံကြုံတွေ့နေရကြောင်း တင်ပြခဲ့ပါသည်။
**AI Reasoning (Why):**
1. Error tracking အသစ်ကို အသုံးပြု၍ စစ်ဆေးကြည့်ရာတွင် `gemini-3.1-flash-lite` သို့ `response_mime_type: application/json` နှင့်အတူ multimodal `inlineData` (base64 audio) ပူးတွဲပေးပို့သောအခါ Google's API မှ `HTTP 500 Internal error encountered` ပြန်ပေးနေခြင်းကို တွေ့ရှိရပါသည်။
2. ယခင်က တွေ့ခဲ့ရသော Network drop ကြောင့်ဖြစ်သည့် error အပြင်၊ ယခုအခါတွင် audio files ပါဝင်သော payloads များသည် Gemini ၏ REST API တွင် internal bug တစ်ခုကြောင့် error တက်နေခြင်းဖြစ်ပါသည်။
3. သို့ဖြစ်၍၊ 500 error တက်လာပါက payload ထဲမှ audio ကို အလိုအလျောက် ဖြုတ်ချပြီး text သီးသန့်ဖြင့် ဒုတိယအကြိမ် ပြန်လည် ကြိုးစားစေရန် (graceful fallback) ပြင်ဆင်ပေးသင့်သည်ဟု ဆုံးဖြတ်ခဲ့ပါသည်။
**Implementation Details:**
- `tts_translator.py` ရှိ `translate_batch_async` ထဲတွင် fallback logic ထည့်သွင်းပေးခဲ့ပါသည်။ Error 500, 503, သို့မဟုတ် 504 ရရှိပါက၊ payload ထဲမှ `inlineData` များကို ရွေးထုတ်ဖယ်ရှားလိုက်ပြီး၊ စာသား (text) သီးသန့်ဖြင့်သာ API ကို ထပ်မံခေါ်ယူစေမည် ဖြစ်ပါသည်။
- ဤနည်းအားဖြင့် API သည် text သီးသန့် payload ကို အလွယ်တကူ လက်ခံနိုင်ပြီး၊ ဘာသာပြန်ခြင်းလုပ်ငန်းစဉ် အဟန့်အတားမရှိ ဆက်လက် အလုပ်လုပ်နိုင်မည် ဖြစ်ပါသည်။
**Terminal Commands:**
- `python3 test_audio_payload.py` (500 Error ကို reproduce လုပ်ခဲ့သည်)
- `python3 test_fallback.py` (Audio ဖြုတ်ချသည့် logic ကို စမ်းသပ်ခဲ့သည်)
"""
with open('LEARNING_JOURNAL.md', 'a', encoding='utf-8') as f:
    f.write(entry)
