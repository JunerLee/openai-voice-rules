# openai-voice-rules

Automated mirror of OpenAI's official ChatGPT Voice IP list (`https://openai.com/chatgpt-voice.json`), compiled into multi-client rule formats via GitHub Actions twice weekly (Monday & Thursday 04:00 UTC) with strict schema/count safety checks and Mihomo MRS round-trip verification.

## Rule URLs

| Client | Format | Raw URL |
| :--- | :--- | :--- |
| **OpenClash / Mihomo / Clash Party / Verge / Stash** | Binary MRS (`behavior: ipcidr`, `format: mrs`) | `https://raw.githubusercontent.com/JunerLee/openai-voice-rules/main/openai-voice.mrs` |
| **Mihomo / Clash (YAML)** | YAML (`behavior: ipcidr`, `format: yaml`) | `https://raw.githubusercontent.com/JunerLee/openai-voice-rules/main/openai-voice.yaml` |
| **Mihomo / Clash (Text)** | Plain text (`behavior: ipcidr`, `format: text`) | `https://raw.githubusercontent.com/JunerLee/openai-voice-rules/main/openai-voice.list` |
| **Loon iOS (`[Remote Rule]`)** | `IP-CIDR` / `IP-CIDR6` (`no-resolve`) | `https://raw.githubusercontent.com/JunerLee/openai-voice-rules/main/openai-voice-loon.list` |
| **Metadata Snapshot** | JSON | `https://raw.githubusercontent.com/JunerLee/openai-voice-rules/main/openai-voice.json` |
