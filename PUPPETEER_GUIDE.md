# 🕵️ Puppeteer Headless UI Automation Guide (Puppeteer အသုံးပြုနည်းလမ်းညွှန်)
> **Target Audience:** Fresh users / IT Beginners (အခြေခံ IT နည်းပညာရှင်များနှင့် အစပြုသူများအတွက်)
> **Languages:** Simple English & Myanmar (မြန်မာဘာသာ)

---

## 🌟 1. What is Puppeteer? (Puppeteer ဆိုတာ ဘာလဲ?)

### **Simple English:**
**Puppeteer** is a tool that allows a program to control **Google Chrome or Chromium** automatically. Instead of a human opening Chrome, clicking buttons, and uploading files, Puppeteer does it in the background (called "headless" mode—meaning the browser window is invisible).
*   **Why use it?** It lets automated AI agents or servers test and use the web interface without a human helper.

### **မြန်မာဘာသာ:**
**Puppeteer** ဆိုသည်မှာ **Google Chrome (သို့မဟုတ်) Chromium** browser ကို ကွန်ပျူတာပရိုဂရမ်ဖြင့် အလိုအလျောက် ထိန်းချုပ်စေခိုင်းနိုင်သည့် tool တစ်ခု ဖြစ်ပါသည်။ လူကိုယ်တိုင် browser ဖွင့်၊ ခလုတ်နှိပ်၊ file တင်စရာမလိုဘဲ ကွန်ပျူတာက နောက်ကွယ်တွင် invisible (မျက်စိဖြင့်မမြင်ရဘဲ) browser ကို အလိုအလျောက် မောင်းနှင်ပေးခြင်းဖြစ်ပြီး ၎င်းကို "headless" mode ဟု ခေါ်ဆိုသည်။
*   **အဘယ်ကြောင့်သုံးသနည်း?** AI စနစ်များ သို့မဟုတ် software engine များသည် လူသားမလိုဘဲ web platform တစ်ခုလုံးကို အလိုအလျောက် စမ်းသပ်ခြင်းနှင့် ခိုင်းစေခြင်းများ ပြုလုပ်နိုင်ရန်အတွက် ဖြစ်သည်။

---

## 🛠️ 2. Step-by-Step Installation (စတင်တပ်ဆင်ခြင်း အဆင့်များ)

Before using Puppeteer, you must have **Node.js** installed on your system.
(Puppeteer ကို မသုံးမီ သင့်ကွန်ပျူတာတွင် **Node.js** တပ်ဆင်ထားရန် လိုအပ်ပါသည်။)

### **Step 2.1: Install Node.js (Node.js တပ်ဆင်ခြင်း)**

#### **On Ubuntu / Debian / Linux Mint:**
Open your terminal and run these commands:
(Terminal ကို ဖွင့်ပြီး အောက်ပါ command များကို ရိုက်ထည့်ပါ -)
```bash
# Update package list (စနစ်ကို update ပြုလုပ်ရန်)
sudo apt update

# Install Node.js and NPM package manager (Node.js နှင့် npm manager တင်ရန်)
sudo apt install -y nodejs npm
```

#### **Verify Installation (တပ်ဆင်မှု အောင်မြင်မအောင်မြင် စစ်ဆေးခြင်း):**
```bash
node -v   # Should show version like v18.x or v20.x
npm -v    # Should show package manager version
```

---

### **Step 2.2: Setup Puppeteer inside Project (Puppeteer ကို တပ်ဆင်ခြင်း)**

Go to your project directory and install the Puppeteer library:
(သင့် project directory folder ထဲသို့ဝင်ပြီး Puppeteer library ကို install လုပ်ပါ -)

```bash
# Enter project folder (Folder ထဲသို့ဝင်ရန်)
cd /home/nanaungoo/Desktop/test_for_autowork

# Install Puppeteer library (Puppeteer library တင်ရန်)
npm install puppeteer
```
*Note: This command will automatically download a clean, matching version of the Chromium browser inside Node's cache.*
*(မှတ်ချက် - ဤ command သည် Puppeteer အလုပ်လုပ်ရန်လိုအပ်သော Chromium browser အား node node_modules ထဲသို့ အလိုအလျောက် ဒေါင်းလုဒ်ဆွဲပေးမည် ဖြစ်သည်။)*

---

## 🚀 3. How to Run the Automation Script (Script ကို မောင်းနှင်ပုံ)

We have already created the automation driver script: **`puppeteer_agent_driver.js`**.
(ကျွန်ုပ်တို့သည် ပရောဂျက်အတွက် အလိုအလျောက်မောင်းနှင်မည့် script တစ်ခုဖြစ်သော **`puppeteer_agent_driver.js`** ကို ဖန်တီးပေးထားပြီး ဖြစ်ပါသည်။)

### **Basic Command Structure (အသုံးပြုပုံ Command):**

Make sure your Gradio Web UI server is running first (via `./start`). Then run the Puppeteer script in a second terminal window:
(Gradio Web UI server ဖွင့်ထားဆဲဖြစ်ကြောင်း သေချာပါစေ (ဥပမာ `./start` ဖြင့်)။ ထို့နောက် ဒုတိယ terminal command box တွင် အောက်ပါအတိုင်း run နိုင်သည် -)

```bash
# Run using default settings (ပုံမှန် Settings ဖြင့် run ရန်)
node puppeteer_agent_driver.js --url http://localhost:7860

# Run specifying a custom subtitle file (Subtitle file ကို ကိုယ်တိုင်သတ်မှတ်ပေးပြီး run ရန်)
node puppeteer_agent_driver.js --url http://localhost:7860 --srt ./subtitles.srt
```

---

## 🔍 4. How the Code Works (Code ၏ နောက်ကွယ်မှ အလုပ်လုပ်ပုံ)

### **Visual Automation Flow (လုပ်ငန်းစဉ် ရုပ်ပုံလွှာ)**

```mermaid
graph TD
    A[Start: Trigger node script] --> B(Launch Headless Chromium Browser)
    B --> C{Is local Gradio server active?}
    C -->|No| D[Throw Timeout/TargetClosed Error]
    C -->|Yes| E(Navigate headlessly to http://localhost:7860)
    E --> F(Locate Subtitle File Uploader component)
    F --> G(Upload targeted .srt subtitles track)
    G --> H(Switch GUI Tab to AI-Auto panel)
    H --> I(Capture verification render screenshot)
    I --> J(Close Browser session & Free RAM)
```

Here is a simple explanation of what **`puppeteer_agent_driver.js`** does line-by-line:
(အောက်ပါတို့သည် script ၏ အလုပ်လုပ်ပုံကို နားလည်လွယ်သော အဆင့်များဖြင့် ဖော်ပြထားခြင်း ဖြစ်သည် -)

| Step (အဆင့်) | Code Action (လုပ်ဆောင်ချက်) | Explanation (ရှင်းလင်းချက်) |
|---|---|---|
| **1. Launch** | `puppeteer.launch({ headless: 'new' })` | Opens an invisible Chrome browser window.<br>(မျက်စိဖြင့် မမြင်ရသော Chrome Browser ကို ဖွင့်သည်။) |
| **2. Navigate** | `page.goto(STUDIO_URL)` | Enters your local server address (port 7860).<br>(သင့် local web interface ဆီသို့ လှမ်းသွားသည်။) |
| **3. Locate File** | `page.waitForSelector('input[type=file]')` | Finds the uploader box for Subtitles.<br>(စာသားများတင်ရန် Subtitle Upload ခလုတ်ကို ရှာဖွေသည်။) |
| **4. Upload File**| `fileInputHandle.uploadFile(SRT_FILE)` | Automatically uploads the `.srt` subtitle file.<br>(ပြင်ဆင်ထားသော Subtitle file ကို automatic တင်ပေးလိုက်သည်။) |
| **5. Switch Tab** | `page.$x("//button[contains(., '🚀 AI-Auto')]")` | Clicks and shifts to the AI-Auto Tab.<br>(AI-Auto တက်ဘ်ခလုတ်ကို လှမ်းနှိပ်သည်။) |
| **6. Screenshot** | `page.screenshot({ path: ... })` | Captures a picture to verify that everything went perfectly.<br>(စနစ်မှန်ကန်ကြောင်း သက်သေပြရန် screen ဓာတ်ပုံ ရိုက်ယူသိမ်းဆည်းသည်။) |
| **7. Close** | `browser.close()` | Shuts down the browser to save RAM memory.<br>(အလုပ်ပြီးဆုံးပါက browser ကို ပြန်ပိတ်ပြီး RAM ကို ချွေတာသည်။) |

---

## ⚡ 5. Advanced Automation Techniques (အဆင့်မြင့် အလိုအလျောက်မောင်းနှင်မှု နည်းလမ်းများ)

### **5.1 Watch Chrome Running Visually (Browser Window မျက်မြင်ကြည့်ရှုခြင်း)**

#### **Simple English:**
By default, Puppeteer runs in "headless" (invisible) mode. You can make the Google Chrome browser window visible and slow down all clicks by changing the options inside `puppeteer.launch()`.
*   `headless: false` — Opens a visible Chrome browser.
*   `slowMo: 150` — Adds a 150ms delay between every action so you can follow along visually.

#### **မြန်မာဘာသာ:**
ပုံမှန်အားဖြင့် Puppeteer သည် မျက်စိဖြင့်မမြင်ရသော "headless" mode ဖြင့် run သည်။ သို့သော် browser window အား မျက်မြင်ပွင့်လာစေရန်နှင့် clicks များအား မျက်စိဖြင့် လိုက်လံကြည့်ရှုနိုင်ရန် launcher setup options ကို အောက်ပါအတိုင်း ပြင်ဆင်နိုင်သည် -
```javascript
const browser = await puppeteer.launch({
    headless: false,  // <-- Open visible Chrome window (browser window ပွင့်လာမည်)
    slowMo: 150,      // <-- Adds a 150ms delay so you can watch actions (လုပ်ဆောင်မှုများကို နှေးစေရန်)
    args: ['--no-sandbox', '--disable-setuid-sandbox']
});

// To keep Chrome open after finishing, comment out the close command:
// (အလုပ်လုပ်ပြီးသွားသော်လည်း Browser window ကို မပိတ်ဘဲ ထားလိုပါက အောက်ပါစာကြောင်းကို comment ပိတ်ထားပါ -)
// await browser.close();
```

---

### **5.2 Record Actions Automatically (အလိုအလျောက် record ဖမ်းယူခြင်း)**

#### **Simple English:**
Instead of writing selectors manually, you can use **Chrome DevTools Recorder** (built directly inside Google Chrome) to visually record your clicks and export them directly to a Puppeteer script:
1. Open Chrome ➜ Go to `http://localhost:7860` ➜ Press **`F12`** (Inspect).
2. Click **Three Dots (Top Right) ➜ More Tools ➜ Recorder**.
3. Click **"Create a new recording"** ➜ Press **"Start recording"**.
4. Perform your uploads and clicks inside the Gradio UI.
5. Click **"End recording"** ➜ Click the **Export icon (⬇️) ➜ Export as a Puppeteer script**.

#### **မြန်မာဘာသာ:**
အလိုအလျောက်ကလစ်မည့် code များကို manual ရေးစရာမလိုဘဲ Google Chrome တွင်ပါဝင်ပြီးသား **Chrome DevTools Recorder** ကို အသုံးပြု၍ manual နှိပ်သမျှကို auto-record ဖမ်းယူပြီး Puppeteer script သို့ direct export ထုတ်ယူနိုင်သည် -
1. Chrome တွင် `http://localhost:7860` သို့သွားပါ ➜ **`F12`** ကိုနှိပ်၍ Developer tools ဖွင့်ပါ။
2. **ညာဘက်အပေါ်ထောင့်စက်လေး ၃ စက် ➜ More Tools ➜ Recorder** ကိုရွေးချယ်ပါ။
3. **"Create a new recording"** နှိပ်ပါ ➜ **"Start recording"** ခလုတ်ကို နှိပ်ပါ။
4. Subtitle တင်ခြင်းနှင့် workflow အဆင့်ဆင့်ကို UI တွင် သာမန်အတိုင်း နှိပ်ပေးပါ။
5. ပြီးလျှင် **"End recording"** နှိပ်ပါ ➜ **Export icon (⬇️) ➜ Export as a Puppeteer script** ကိုနှိပ်၍ script.js ဖိုင်အဖြစ် သိမ်းဆည်းပါ။

---

### **5.3 Dynamic Waiting Strategies (စောင့်ဆိုင်းရမည့်အချိန်ကို အလိုအလျောက် တွက်ချက်ခြင်း)**

#### **Simple English:**
Since AI speech synthesis takes an unpredictable amount of time, never use fixed timers like `sleep(10000)`. Instead, tell Puppeteer to watch the webpage dynamically and wait for the "Green" success badges or output audio players:

#### **မြန်မာဘာသာ:**
AI စကားပြောထုတ်ယူချိန်သည် စက္ကန့်ပိုင်းမှ မိနစ်ပိုင်းအထိ ကြာမြင့်နိုင်သဖြင့် absolute timers `sleep(10000)` ကို လုံးဝမသုံးသင့်ပါ။ ၎င်းအစား UI ပေါ်တွင် loading badge ပျောက်သွားချိန် သို့မဟုတ် sound playbacks component ထွက်ပေါ်လာချိန်အထိ dynamic စောင့်ဆိုင်းခိုင်းနိုင်သည် -

```javascript
// Wait for a loading spinner to disappear (Processing status ends)
// (Loading ပြေးနေသော spinner ပျောက်ကွယ်သွားသည်အထိ စောင့်ဆိုင်းခြင်း)
await page.waitForSelector('.loading-spinner', { 
    hidden: true, 
    timeout: 120000 
});

// Wait for the synthesized audio output element to appear (Success status begins)
// (အသံထွက်လာသော audio player UI ပေါ်လာသည်အထိ စောင့်ဆိုင်းခြင်း)
await page.waitForSelector('audio', { 
    visible: true, 
    timeout: 180000 
});
```

---

### **5.4 Database Queue Worker Loop (Database Queue ဖြင့် တဆက်တည်း run စေခြင်း)**

#### **Simple English:**
You can write a script that queries your SQLite database queue endlessly. When it finds a pending job, it launches Puppeteer, automates the dubbing via the Gradio UI, marks the status as `'completed'`, and repeats.

#### **မြန်မာဘာသာ:**
စာရင်းသွင်းထားသော job database matrix (SQLite) ကို အချိန်နှင့်တပြေးညီ background scan ဖတ်ပြီး pending files သစ်များကို non-stop တဆက်တည်း browser ဖြင့် automated processing ပြုလုပ်ပေးမည့် loop script တည်ဆောက်ပုံ -

```javascript
const sqlite3 = require('sqlite3').verbose();
const db = new sqlite3.Database('queue.db');

async function workerLoop() {
    while (true) {
        // Query next pending job (Database တွင် လုပ်ဆောင်ရန်ကျန်သော job အား ရှာဖွေခြင်း)
        const job = await getNextJobFromDB();
        if (job) {
            await processWithPuppeteer(job); // automates file upload & dubbing
            await updateJobInDB(job.id, 'completed'); // mark as done
        } else {
            await new Promise(r => setTimeout(r, 5000)); // sleep 5s if empty
        }
    }
}
```

---

## 🛠️ 6. Troubleshooting (ပြဿနာများ ဖြေရှင်းခြင်း)

Here are common issues new users encounter and how to fix them easily:
(အစပြုသူများ ကြုံတွေ့ရတတ်သော အခက်အခဲများနှင့် ၎င်းတို့ကို ဖြေရှင်းနည်းများ -)

### **Error 1: Chrome fails to launch (or Sandbox error)**
If you are running on a server or terminal without graphical interface permissions:
(စနစ်မှ UI features မပွင့်ဘဲ sandbox permission error တက်ပါက `puppeteer_agent_driver.js` ၏ launcher parameters ထဲတွင် `--no-sandbox` ပါဝင်နေကြောင်း သေချာစေရပါမည်။ ကျွန်ုပ်တို့ code တွင် ၎င်းကို pre-configured လုပ်ပေးထားပြီး ဖြစ်သည်)
```javascript
const browser = await puppeteer.launch({
    headless: 'new',
    args: ['--no-sandbox', '--disable-setuid-sandbox'] // <-- This bypasses system authorization errors
});
```

### **Error 2: "Target Closed" or "Timeout exceeded"**
If the web server is offline or loading slowly:
(Web server မပွင့်သေးဘဲ command run ပါက loading timeout ဖြစ်နိုင်ပါသည်။)
*   **Fix:** Ensure `./start` has successfully booted the Gradio server on `http://localhost:7860` BEFORE launching the Puppeteer script.
*   **ဖြေရှင်းနည်း:** Puppeteer Script ကို မ run မီ `./start` သည် workspace port `7860` တွင် အောင်မြင်စွာ တက်နေပြီဖြစ်ကြောင်း အရင်သေချာပါစေ။
