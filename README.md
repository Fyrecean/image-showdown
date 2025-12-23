# Photo Showdown - LAN Christmas Competition

A simple web application for running a Christmas photo competition on your local network.

## Setup

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Edit `categories.txt` to add your competition categories (one per line)

## Running the Server

```bash
python main.py --team1="Best Team" --team2="Cookies"
```

Or with different team names:
```bash
python main.py --team1="Woogies" --team2="Carin"
```

Optional: Specify a custom port (default is 8080)
```bash
python main.py --team1="Team A" --team2="Team B" --port=3000
```

## Usage

1. **Projector/Display Computer**: Navigate to `http://localhost:8080/` to show the countdown
2. **Team 1 Computer**: Navigate to `http://localhost:8080/Woogies` (or your team name)
3. **Team 2 Computer**: Navigate to `http://localhost:8080/Carin` (or your team name)

Each team uploads one photo per category. The home page shows a live countdown of remaining photos. Once both teams finish, click "Start Showdown!" to begin the presentation.

## Features

- ✅ Drag and drop image upload
- ✅ Click to upload from file browser
- ✅ Live countdown via WebSocket
- ✅ Images preserved on page reload
- ✅ Delete and re-upload capability
- ✅ Aspect ratio preservation with blurred background