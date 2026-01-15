# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Python web application for running a LAN-based Christmas photo competition. Teams compete by uploading photos for different categories, with a live countdown display and presentation mode.

## Running the Application

Start the server with team names:
```bash
python main.py --team1="Woogies" --team2="Carin"
```

Optional port specification (default: 8080):
```bash
python main.py --team1="Team A" --team2="Team B" --port=3000
```

Install dependencies:
```bash
pip install -r requirements.txt
```

## Architecture

**Single-file application** (`main.py`) using aiohttp web framework with WebSocket support for real-time updates.

### Key Components

- **Global State**: Three shared variables manage application state:
  - `categories`: List loaded from `categories.txt`
  - `team_names`: Dictionary mapping 'team1'/'team2' to their display names
  - `connected_clients`: Set of active WebSocket connections

- **File Storage**: Photos stored in team-named directories (created at startup) as `{category_index}.jpg` (e.g., `Woogies/0.jpg`, `Woogies/1.jpg`)

- **WebSocket Broadcasting**: `broadcast_counts()` sends remaining photo counts to all connected clients whenever uploads/deletes occur

### Route Structure

- `/` - Home page with live countdown display (connects to WebSocket)
- `/ws` - WebSocket endpoint for real-time count updates
- `/{team}` - Team upload page (dynamic route matching team names)
- `/upload` - POST endpoint for image uploads (multipart form data)
- `/delete/{team}/{category}` - DELETE endpoint to remove images
- `/image/{team}/{filename}` - Serves uploaded image files
- `/showdown` - Presentation mode (placeholder implementation)

### Upload/Display Flow

1. Team pages use drag-and-drop or click-to-upload for images
2. Images uploaded as multipart form data with team name and category index
3. Server saves as JPG, broadcasts new counts via WebSocket
4. Client-side JavaScript displays images with blurred background effect using canvas
5. Delete button removes image, broadcasts updated counts

## Configuration

Edit `categories.txt` to modify competition categories (one per line). Categories are loaded at server startup and determine the number of photos each team must upload.
