# MEDBOT Server Startup Guide

## Quick Start

### Option 1: Automatic (Windows)
```bash
# Double-click this file:
start_medbot.bat
```

### Option 2: Manual Command Line
```bash
cd c:\Projects\BrainLow_Hostipal\MEDBOT-main
node server.js
```

### Option 3: Background Process
```bash
cd c:\Projects\BrainLow_Hostipal\MEDBOT-main
start /B node server.js
```

## Verification

1. Open browser to: http://localhost:5002
2. You should see the MEDBOT interface
3. Server is ready for report analysis

## Troubleshooting

### If Node.js is not installed:
1. Download from: https://nodejs.org/
2. Install Node.js
3. Restart command prompt
4. Try again

### If dependencies are missing:
```bash
cd c:\Projects\BrainLow_Hostipal\MEDBOT-main
npm install
```

### If port 5002 is in use:
```bash
netstat -ano | findstr :5002
taskkill /PID <process_id> /F
```

## Environment Setup (Optional)

For full AI analysis, create `.env` file in MEDBOT-main folder:
```
HF_API_KEY=your_huggingface_api_key_here
```

Without API key, basic analysis will still work.

## Status Check

MEDBOT server is running when:
- Console shows: "✅ Server running on http://localhost:5002"
- Browser shows MEDBOT interface at http://localhost:5002
- Patient portal report analysis works without errors