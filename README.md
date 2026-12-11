# 🚗 Shehan Smart Car Audio System

### Raspberry Pi-Based Smart Audio Platform with Spotify Integration, Bluetooth Connectivity & Automated Self-Recovery

\<p align="center">
&#x20; \<img src="[https://img.shields.io/badge/Platform-Raspberry%20Pi%203B-C51A4A?style=for-the-badge&logo=raspberrypi&logoColor=white](https://img.shields.io/badge/Platform-Raspberry%20Pi%203B-C51A4A?style=for-the-badge\&logo=raspberrypi\&logoColor=white)"/>
&#x20; \<img src="[https://img.shields.io/badge/OS-Raspberry%20Pi%20OS-A22846?style=for-the-badge&logo=linux&logoColor=white](https://img.shields.io/badge/OS-Raspberry%20Pi%20OS-A22846?style=for-the-badge\&logo=linux\&logoColor=white)"/>
&#x20; \<img src="[https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge&logo=python&logoColor=white](https://img.shields.io/badge/Language-Python-3776AB?style=for-the-badge\&logo=python\&logoColor=white)"/>
&#x20; \<img src="[https://img.shields.io/badge/Audio-Bluetooth%20A2DP-0082FC?style=for-the-badge&logo=bluetooth&logoColor=white](https://img.shields.io/badge/Audio-Bluetooth%20A2DP-0082FC?style=for-the-badge\&logo=bluetooth\&logoColor=white)"/>
\</p>

\<p align="center">
&#x20; \<b>Building a smarter, automated and self-recovering car audio experience.\</b>
\</p>

---

## 🌟 Project Overview

**Shehan Smart Car Audio System** is a custom-built smart car audio platform powered by a Raspberry Pi 3B.

The project aims to transform a conventional car audio system into an intelligent music platform by combining Spotify streaming, Bluetooth audio communication, Python automation and Embedded Linux technologies.

The most significant engineering aspect is its **Automated Monitoring & Self-Recovery Architecture**, designed to continuously monitor system behaviour, detect potential failures and automatically initiate recovery procedures.

Unlike a conventional music player, this project focuses on automation, reliability and independent system management.

## 🚀 Key Features

| Feature                  | Description                                       |
| ------------------------ | ------------------------------------------------- |
| 🎵 Spotify Integration   | Online music streaming through Spotify Web Player |
| 🔵 Bluetooth Audio       | Wireless audio streaming using A2DP               |
| 🎛️ Media Control        | Bluetooth AVRCP integration                       |
| 🤖 System Automation     | Automated startup and background operations       |
| 🔍 Continuous Monitoring | Internet, browser and playback monitoring         |
| 🔄 Self-Recovery         | Automated browser and playback recovery attempts  |
| 💾 Playback Memory       | Persistent playback information using JSON        |
| ⚙️ Service Management    | Independent Linux background services             |

---

## 🤖 Automated Monitoring & Self-Recovery Architecture

\<blockquote>
The primary engineering focus of this project is developing an automated audio platform capable of monitoring its own operation, detecting potential failures and initiating recovery procedures without requiring manual intervention.
\</blockquote>

### 1. Continuous System Monitoring

Python-based monitoring scripts check important system components:

- Internet connectivity.
- Spotify browser availability.
- Spotify playback behaviour.
- Background service operation.
- Potential audio-streaming interruptions.

### 2. Intelligent Fault Detection

The system checks for abnormal operating conditions, including:

- Internet connectivity interruptions.
- Spotify browser availability issues.
- Unexpected playback interruptions.
- Browser automation failures.

### 3. Automated Recovery Mechanism

When potential failures are identified, automated recovery procedures can be initiated.

- Browser refresh and recovery.
- Automated browser interaction through Chrome DevTools Protocol (CDP).
- Spotify playback recovery attempts.
- Background service management.
- Rechecking system conditions after recovery attempts.

### 4. Persistent State Management

- Saves the last known playback information.
- Stores playback data in JSON format.
- Uses an independent background service.
- Helps preserve playback information across system interruptions.

### 5. Linux Service Orchestration

The project uses `systemd` to manage independent background services.

This separates monitoring, playback management, state saving and recovery into individual processes.

### 🔄 Self-Recovery Workflow

```mermaid
flowchart TD
    A([System Startup]) --> B[Start Background Services]
    B --> C[Continuous System Monitoring]
    C --> D{Internet Available?}
    D -- No --> E[Wait and Retry Connectivity]
    E --> C
    D -- Yes --> F{Spotify Browser Available?}
    F -- No --> G[Initiate Browser Recovery]
    G --> C
    F -- Yes --> H{Playback Operating Normally?}
    H -- No --> I[Execute Playback Recovery]
    I --> J[Verify Playback Behaviour]
    H -- Yes --> K[System Operating Normally]
    J --> C
    K --> C
```

---

## 🛠️ Hardware Architecture

| Component                  | Function                 |
| -------------------------- | ------------------------ |
| Raspberry Pi 3B (1 GB RAM) | Main processing platform |
| Car Bluetooth Audio System | Wireless audio output    |
| Internet Connection        | Spotify streaming        |
| Power Supply               | Raspberry Pi power       |

## 💻 Software & Technologies

\<p>   \<img src="[https://img.shields.io/badge/Python-Automation-3776AB?logo=python&logoColor=white](https://img.shields.io/badge/Python-Automation-3776AB?logo=python\&logoColor=white)"/>   \<img src="[https://img.shields.io/badge/Linux-Embedded%20OS-FCC624?logo=linux&logoColor=black](https://img.shields.io/badge/Linux-Embedded%20OS-FCC624?logo=linux\&logoColor=black)"/>   \<img src="[https://img.shields.io/badge/systemd-Service%20Management-222222](https://img.shields.io/badge/systemd-Service%20Management-222222)"/>   \<img src="[https://img.shields.io/badge/Chromium-Browser%20Automation-4285F4?logo=googlechrome&logoColor=white](https://img.shields.io/badge/Chromium-Browser%20Automation-4285F4?logo=googlechrome\&logoColor=white)"/>   \<img src="[https://img.shields.io/badge/WebSocket-Communication-000000](https://img.shields.io/badge/WebSocket-Communication-000000)"/>   \<img src="[https://img.shields.io/badge/JSON-State%20Storage-000000?logo=json&logoColor=white](https://img.shields.io/badge/JSON-State%20Storage-000000?logo=json\&logoColor=white)"/>   \<img src="[https://img.shields.io/badge/Bluetooth-A2DP%20%7C%20AVRCP-0082FC?logo=bluetooth&logoColor=white](https://img.shields.io/badge/Bluetooth-A2DP%20%7C%20AVRCP-0082FC?logo=bluetooth\&logoColor=white)"/> \</p>

| Technology               | Application                   |
| ------------------------ | ----------------------------- |
| Raspberry Pi OS          | Embedded Linux platform       |
| Python                   | Automation and monitoring     |
| systemd                  | Background service management |
| Chromium                 | Spotify Web Player            |
| WebSocket                | Browser communication         |
| Chrome DevTools Protocol | Browser automation            |
| JSON                     | Playback-state storage        |
| Bluetooth A2DP           | Wireless audio streaming      |
| Bluetooth AVRCP          | Media-control communication   |

---

## ⚙️ System Services

The system uses independent Linux services to automate different operations.

| Service            | Responsibility                      |
| ------------------ | ----------------------------------- |
| Spotify Recovery   | Monitoring and recovery procedures  |
| Spotify Save State | Playback-state storage              |
| Spotify AVRCP      | Bluetooth media-control integration |

These services are designed to operate independently and support the overall automation architecture.

---

## 📂 Project Structure

```text
Shehan-Smart-Car-Audio-System/
│
├── README.md
│
├── scripts/
│   ├── spotify_autoplay.py
│   └── spotify_recovery.py
│
├── services/
│   ├── spotify-recovery.service
│   ├── spotify-save-state.service
│   └── spotify-avrcp.service
│
├── config/
│
├── data/
│   └── last_state.json
│
├── logs/
│
└── screenshots/
```

*Illustrative project structure; adjust filenames to match the actual repository.*

---

## 🚧 Development Status

\<kbd>IN DEVELOPMENT\</kbd>

Current development priorities:

- Improving Spotify automatic playback reliability.
- Refining browser recovery mechanisms.
- Improving recovery verification.
- Enhancing background service coordination.
- Improving overall system stability.

## 🔮 Future Improvements

- Custom touchscreen graphical interface.
- Dedicated car audio control dashboard.
- Enhanced system health monitoring.
- Improved automatic recovery verification.
- Advanced audio processing and equalisation.
- Customised boot interface.

## 🧠 Engineering Skills Demonstrated

- Embedded Linux Development
- Python Automation
- System Monitoring
- Fault Detection & Recovery
- Browser Automation
- Bluetooth Communication
- Linux Service Management
- Software Integration
- Debugging & Troubleshooting

---

## 👨‍💻 Developer

**Shehan Lakshitha Bamunusinghe**

Electrical & Electronic Technology Undergraduate
Faculty of Technology
Rajarata University of Sri Lanka

Interested in Embedded Systems, Electronics, Automation, Robotics and Intelligent Engineering Solutions.

---

\<p align="center">
&#x20; \<b>Designed, developed and tested by Shehan Lakshitha Bamunusinghe.\</b>
&#x20; \<br/>
&#x20; \<i>Building practical engineering solutions through experimentation and innovation.\</i>
\</p>
