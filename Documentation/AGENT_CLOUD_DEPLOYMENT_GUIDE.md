# 🤖 Automated AI Agent & Cloudflare Deployment Guide (အလိုအလျောက် AI မောင်းနှင်မှုနှင့် Cloud Cloudflare ဖြန့်ကျက်မှုလမ်းညွှန်)
> **Target Audience:** Fresh users / IT Beginners (အခြေခံ IT နည်းပညာရှင်များနှင့် အစပြုသူများအတွက်)
> **Languages:** Simple English & Myanmar (မြန်မာဘာသာ)

---

## 🌟 1. Introduction (အစပျိုးခြင်း)

### **Simple English:**
This guide teaches you how to run your Myanmar TTS Cinematic Dubbing Studio in two advanced ways:
1.  **Headless AI Agent Scripting:** Running the program entirely in the background without opening a browser window (using our automation python bridge).
2.  **Remote Access (Cloudflare Tunnels):** Exposing your local app securely to the public internet so you or other AI agents can access it from anywhere in the world.

### **မြန်မာဘာသာ:**
ဤလမ်းညွှန်သည် သင်၏ Myanmar TTS Dubbing Studio ကို အဆင့်မြင့်နည်းလမ်း ၂ ခုဖြင့် မောင်းနှင်ပုံကို သင်ကြားပေးမည်ဖြစ်သည် -
1.  **Headless AI Agent Scripting:** Browser ဖွင့်ရန်မလိုဘဲ ကွန်ပျူတာနောက်ကွယ်တွင် 100% command ဖြင့် သက်သက်သာသာ အလိုအလျောက် run စေခြင်း။
2.  **Remote Access (Cloudflare Tunnels):** သင့်စက်တွင် run ထားသော App အား ကမ္ဘာတစ်ဝှမ်းရှိ မည်သည့်နေရာမှမဆို (သို့မဟုတ် အခြား AI Agent များမှ) လှမ်းယူသုံးစွဲနိုင်ရန် လုံခြုံသော Cloud Link အဖြစ် အလိုအလျောက် ပြောင်းလဲထုတ်လွှင့်ခြင်း။

---

## ⚙️ 2. Part 1: Automated Headless Mode (AI Agent & Scripting)
*(စက်ရုပ်ကဲ့သို့ command သက်သက်ဖြင့် နောက်ကွယ်မှ အလိုအလျောက် run စေခြင်း)*

### **What is it? (၎င်းသည် ဘာလဲ?)**
Instead of a human clicking buttons on the webpage, you can tell our Python automation bridge (`automate_agent_bridge.py`) to directly read your database and subtitle tracks, compile the voice synthesis, and export the dubbed media headlessly.

### **How to Run it (မောင်းနှင်ပုံအဆင့်ဆင့်):**

#### **Step 1: Activate Virtual Environment (Virtual Environment ကို ဖွင့်ပါ)**
Open your terminal and run:
(Terminal ကို ဖွင့်ပြီး အောက်ပါအတိုင်း dynamic library activation ပြုလုပ်ပါ -)
```bash
cd /home/nanaungoo/Desktop/test_for_autowork
source venv/bin/activate
```

#### **Step 2: Trigger the Automation Bridge (အလိုအလျောက်မောင်းနှင်မှုကို စတင်ပါ)**
Use this simple command structure to compile subtitles directly in the background:
(အောက်ပါ command ကိုသုံး၍ browser မလိုဘဲ အသံများကို နောက်ကွယ်မှ တိုက်ရိုက်ထုတ်ယူနိုင်ပါသည် -)
```bash
# Run bridge with a custom subtitle file and voice language engine
python3 automate_agent_bridge.py --srt ./subtitles.srt --voice facebook/mms-tts-mya
```

| Command Options (ရွေးချယ်စရာများ) | Explanation (ရှင်းလင်းချက်) |
|---|---|
| `--srt ./subtitles.srt` | The input subtitle track you want to synthesize.<br>(အသံပြောင်းလိုသော စာသားပါဝင်သည့် subtitle ဖိုင်လမ်းကြောင်း။) |
| `--voice facebook/mms-tts-mya` | Target MMS offline Burmese engine voice.<br>(မြန်မာအသံ offline ထုတ်ပေးမည့် Meta MMS-TTS model code။) |
| `--output ./master_dub.wav` | Custom path to save the final compiled media track.<br>(ထွက်ပေါ်လာမည့် ပေါင်းစပ်အသံဖိုင်ကို သိမ်းဆည်းမည့်နေရာ။) |

---

## ☁️ 3. Part 2: Remote AI Agent Access & Deployment (Cloud Service)
*(ကမ္ဘာပတ်လည်မှ လှမ်းယူသုံးစွဲနိုင်ရန် လုံခြုံသော Cloud Tunnel တပ်ဆင်ခြင်း)*

### **What is it? (၎င်းသည် ဘာလဲ?)**
We use **Cloudflare Tunnels** to safely expose your local Gradio Web UI (`http://localhost:7860`) to the public internet under a secure HTTPS URL. 
*   No router configurations or dangerous port forwarding are needed.
*   You can access your studio from your phone, and remote AI agents can send automated requests to your server.

### **How to Deploy the Tunnel (Tunnel တပ်ဆင်မောင်းနှင်ပုံ အဆင့်ဆင့်):**

We have created an automated launcher script: **`cloudflare_tunnel_setup.sh`**.
(သင့်အတွက် zero-configuration ဖြင့် အလိုအလျောက် setup လုပ်ပေးမည့် **`cloudflare_tunnel_setup.sh`** ကို ပြင်ဆင်ပေးထားပြီး ဖြစ်သည်)

#### **Step 1: Open a Second Terminal Window (ဒုတိယ terminal box တစ်ခု ထပ်ဖွင့်ပါ)**
*(Ensure `./start` is already running in your first terminal window!)*
*(သင့်ပထမ terminal တွင် `./start` မောင်းနှင်နေဆဲဖြစ်ကြောင်း သေချာပါစေ။)*

#### **Step 2: Run the Tunnel Script (Tunnel script ကို run ပါ)**
```bash
cd /home/nanaungoo/Desktop/test_for_autowork
bash cloudflare_tunnel_setup.sh
```

#### **Step 3: Access Globally (ကမ္ဘာပေါ်ရှိ မည်သည့်နေရာမှမဆို လှမ်းသုံးစွဲပါ)**
Look at the terminal output. Cloudflare will print a secure URL like this:
(Terminal log ၏ အောက်ဆုံးတွင် Cloudflare မှ အောက်ပါကဲ့သို့ လုံခြုံသော public URL link တစ်ခု ထုတ်ပေးမည်ဖြစ်သည် -)
> **🔗 Your secure tunnel is live at:** `https://your-unique-subdomain.trycloudflare.com`

Copy that link, paste it into your mobile browser or send it to your remote AI agents. You are now live globally!
(ထို link ကို browser တွင်ရိုက်ထည့်၍ ကမ္ဘာပေါ်ရှိ မည်သည့်နေရာမှမဆို သင့် studio ကို အပြည့်အဝ စတင်သုံးစွဲနိုင်ပါပြီ။)

---

## 🐳 4. Part 3: Production Deployment via Docker (Docker ဖြင့် ကွန်တိန်နာအဖြစ် တပ်ဆင်ခြင်း)
*(Best for hosting on Remote Cloud Servers like AWS, DigitalOcean, or Linode)*

### **What is it? (၎င်းသည် ဘာလဲ?)**
**Docker** packages your entire project (Python interpreter, OS libraries like Espeak-NG, FFmpeg, Vosk models, and dependencies) into a single standalone container. It guarantees that the software will run perfectly on any cloud server without any manual environment setup.

### **How to Run it (Docker ဖြင့် မောင်းနှင်ပုံ အဆင့်ဆင့်):**

Make sure Docker and Docker-Compose are installed on your cloud server:
(ကွန်ပျူတာ သို့မဟုတ် Cloud Server တွင် Docker install တင်ထားပြီးပါက အောက်ပါအတိုင်း run နိုင်ပါသည် -)

#### **Step 1: Launch the Docker Container (စနစ်ကို စတင်နှိုးပါ)**
```bash
cd /home/nanaungoo/Desktop/test_for_autowork

# Launch the entire stack in the background (headless)
docker compose up -d --build
```
*Note: This command will automatically compile the environment, install Espeak, setup database registries, and expose the UI safely on port `7860`.*
*(မှတ်ချက် - ဤ command သည် operating system setup, database connections များနှင့် libraries အားလုံးကို container အတွင်း auto တည်ဆောက်ပြီး port `7860` တွင် platform အား ချက်ချင်း expose လုပ်ပေးမည်ဖြစ်သည်)*

#### **Step 2: Verify it is Running (စနစ်မောင်းနှင်မှု စစ်ဆေးခြင်း)**
```bash
docker compose ps
```

#### **Step 3: Shutting Down (စနစ်အား ပြန်လည်ပိတ်သိမ်းခြင်း)**
When you want to stop the background container:
(စနစ်အား ရပ်တန့်ပိတ်သိမ်းလိုပါက အောက်ပါအတိုင်း ရိုက်ထည့်ပါ -)
```bash
docker compose down
```

---

## 🛠️ 5. Basic Troubleshooting (အခြေခံပြဿနာဖြေရှင်းခြင်း)

### **Issue 1: Cloudflare Tunnel prints error "Origin Connection Refused"**
*   **Cause:** Your local Gradio server (`./start`) is offline or crashed.
*   **Fix:** Ensure you run `./start` and verify you can access `http://localhost:7860` locally *before* triggering the Cloudflare tunnel.
*   **အကြောင်းရင်း:** သင့် Gradio server (`./start`) ပိတ်နေခြင်း သို့မဟုတ် မပွင့်သေးခြင်း ဖြစ်သည်။
*   **ဖြေရှင်းနည်း:** Cloudflare Tunnel မ run မီ `./start` သည် workspace port `7860` တွင် အောင်မြင်စွာ တက်နေကြောင်း အရင်သေချာစေရပါမည်။

### **Issue 2: Docker fails to build because of PyTorch memory limits**
*   **Cause:** The build machine has less than 4GB of RAM (PyTorch needs memory to install).
*   **Fix:** Add swap space to your cloud server or build the container locally on your main computer first, then push the prebuilt image to DockerHub.
