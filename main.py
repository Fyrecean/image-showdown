#!/usr/bin/env python3
import argparse
import os
import asyncio
from aiohttp import web
import aiohttp
import json
from PIL import Image
import io
from pillow_heif import register_heif_opener

# Register HEIF opener for PIL
register_heif_opener()

# Global state
categories = []
team_names = {}
connected_clients = set()

def load_categories():
    """Load categories from categories.txt"""
    global categories
    with open('categories.txt', 'r') as f:
        categories = [line.strip() for line in f if line.strip()]
    print(f"Loaded {len(categories)} categories")

def create_team_directories():
    """Create directories for both teams"""
    for team in team_names.values():
        os.makedirs(team, exist_ok=True)
        print(f"Created directory: {team}")

def count_uploaded_photos(team):
    """Count how many photos a team has uploaded"""
    team_dir = team_names[team]
    if not os.path.exists(team_dir):
        return 0
    count = 0
    for i in range(len(categories)):
        if os.path.exists(os.path.join(team_dir, f"{i}.jpg")):
            count += 1
    return count

def get_remaining_count(team):
    """Get remaining photos count for a team"""
    return len(categories) - count_uploaded_photos(team)

async def broadcast_counts():
    """Broadcast remaining counts to all connected WebSocket clients"""
    if not connected_clients:
        return

    data = {
        'team1': {
            'name': team_names['team1'],
            'remaining': get_remaining_count('team1')
        },
        'team2': {
            'name': team_names['team2'],
            'remaining': get_remaining_count('team2')
        }
    }

    message = json.dumps(data)
    # Send to all connected clients
    for ws in list(connected_clients):
        try:
            await ws.send_str(message)
        except:
            connected_clients.discard(ws)

async def websocket_handler(request):
    """Handle WebSocket connections"""
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    connected_clients.add(ws)

    # Send initial counts
    await broadcast_counts()

    try:
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                pass  # We don't expect messages from clients
            elif msg.type == aiohttp.WSMsgType.ERROR:
                print(f'WebSocket error: {ws.exception()}')
    finally:
        connected_clients.discard(ws)

    return ws

async def handle_index(request):
    """Serve the home page"""
    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Photo Showdown</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: Arial, sans-serif;
            background: #c41e3a;
            border: 20px solid #165b33;
            height: 100vh;
            display: flex;
            flex-direction: column;
            color: white;
            position: relative;
            overflow: hidden;
        }}

        h1 {{
            text-align: center;
            padding: 2rem;
            font-size: 3rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}

        .container {{
            display: flex;
            flex: 1;
            gap: 2rem;
            padding: 2rem;
        }}

        .team {{
            flex: 1;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 2rem;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            backdrop-filter: blur(10px);
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }}

        .team h2 {{
            font-size: 2.5rem;
            margin-bottom: 2rem;
            text-align: center;
        }}

        .countdown {{
            font-size: 8rem;
            font-weight: bold;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.5);
        }}

        .ready {{
            font-size: 4rem;
            font-weight: bold;
            color: #4ade80;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.5);
            cursor: pointer;
            transition: transform 0.2s;
        }}

        .ready:hover {{
            transform: scale(1.1);
        }}

        .both-ready {{
            text-align: center;
            padding: 2rem;
            font-size: 2rem;
        }}

        .showdown-btn {{
            background: #4ade80;
            color: #1e3c72;
            border: none;
            padding: 1.5rem 3rem;
            font-size: 2rem;
            font-weight: bold;
            border-radius: 10px;
            cursor: pointer;
            margin-top: 1rem;
            box-shadow: 0 4px 16px rgba(74, 222, 128, 0.4);
            transition: all 0.2s;
        }}

        .showdown-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(74, 222, 128, 0.6);
        }}

        .snowflake {{
            position: fixed;
            top: -10px;
            color: white;
            font-size: 2rem;
            user-select: none;
            pointer-events: none;
            z-index: 1000;
            animation: fall linear infinite;
        }}

        @keyframes fall {{
            to {{
                transform: translateY(100vh);
            }}
        }}
    </style>
</head>
<body>
    <h1>🎄 Bronner's Christmas Showdown! 🎄</h1>
    <div class="container">
        <div class="team">
            <h2 id="team1-name">{team_names['team1']}</h2>
            <div class="countdown" id="team1-count">-</div>
        </div>
        <div class="team">
            <h2 id="team2-name">{team_names['team2']}</h2>
            <div class="countdown" id="team2-count">-</div>
        </div>
    </div>
    <div class="both-ready" id="both-ready" style="display: none;">
        <button class="showdown-btn" onclick="window.location.href='/showdown'">
            Start Showdown! 🎊
        </button>
    </div>

    <script>
        const ws = new WebSocket(`ws://${{window.location.host}}/ws`);

        ws.onmessage = (event) => {{
            const data = JSON.parse(event.data);

            const team1Count = document.getElementById('team1-count');
            const team2Count = document.getElementById('team2-count');
            const bothReady = document.getElementById('both-ready');

            // Update team 1
            if (data.team1.remaining === 0) {{
                team1Count.textContent = 'Ready';
                team1Count.className = 'ready';
            }} else {{
                team1Count.textContent = data.team1.remaining;
                team1Count.className = 'countdown';
            }}

            // Update team 2
            if (data.team2.remaining === 0) {{
                team2Count.textContent = 'Ready';
                team2Count.className = 'ready';
            }} else {{
                team2Count.textContent = data.team2.remaining;
                team2Count.className = 'countdown';
            }}

            // Show showdown button if both ready
            if (data.team1.remaining === 0 && data.team2.remaining === 0) {{
                bothReady.style.display = 'block';
            }} else {{
                bothReady.style.display = 'none';
            }}
        }};

        ws.onerror = (error) => {{
            console.error('WebSocket error:', error);
        }};

        ws.onclose = () => {{
            console.log('WebSocket closed, attempting to reconnect...');
            setTimeout(() => window.location.reload(), 2000);
        }};

        // Create falling snowflakes
        function createSnowflake() {{
            const snowflake = document.createElement('div');
            snowflake.className = 'snowflake';
            snowflake.textContent = '❄';
            snowflake.style.left = Math.random() * 100 + 'vw';
            snowflake.style.fontSize = (Math.random() * 2 + 1) + 'rem';
            snowflake.style.animationDuration = (Math.random() * 3 + 5) + 's';
            snowflake.style.opacity = Math.random() * 0.6 + 0.4;
            document.body.appendChild(snowflake);

            setTimeout(() => {{
                snowflake.remove();
            }}, 8000);
        }}

        // Create snowflakes continuously
        setInterval(createSnowflake, 200);
    </script>
</body>
</html>'''
    return web.Response(text=html, content_type='text/html')

async def handle_team_page(request):
    """Serve the team upload page"""
    team_route = request.match_info['team']

    # Find which team this is
    team_key = None
    for key, name in team_names.items():
        if name == team_route:
            team_key = key
            break

    if not team_key:
        return web.Response(text="Team not found", status=404)

    categories_html = ""
    for i, category in enumerate(categories):
        categories_html += f'''
        <div class="category">
            <h2>{category}</h2>
            <div class="upload-area" id="upload-{i}" data-category="{i}">
                <div class="placeholder" id="placeholder-{i}">
                    <div class="upload-text">Drop image here or click to upload</div>
                </div>
                <img id="image-{i}" style="display: none;">
                <canvas id="canvas-{i}" style="display: none;"></canvas>
                <button class="delete-btn" id="delete-{i}" style="display: none;">✕</button>
            </div>
            <input type="file" id="file-{i}" accept="image/*" style="display: none;">
        </div>
        '''

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{team_route} - Upload Photos</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: Arial, sans-serif;
            background: #c41e3a;
            border: 20px solid #165b33;
            min-height: 100vh;
            padding: 2rem;
        }}

        h1 {{
            color: white;
            text-align: center;
            font-size: 3rem;
            margin-bottom: 2rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}

        .category {{
            max-width: 800px;
            margin: 0 auto 3rem auto;
        }}

        .category h2 {{
            color: white;
            font-size: 1.8rem;
            margin-bottom: 1rem;
            text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
        }}

        .upload-area {{
            position: relative;
            width: 100%;
            padding-top: 75%; /* 4:3 aspect ratio */
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            overflow: hidden;
            cursor: pointer;
            box-shadow: 0 4px 16px rgba(0,0,0,0.2);
        }}

        .placeholder {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: repeating-linear-gradient(
                45deg,
                #c41e3a,
                #c41e3a 20px,
                #FFFFFF01 20px,
                #FFFFFF87 40px
            );
            display: flex;
            align-items: center;
            justify-content: center;
            transition: opacity 0.3s;
        }}

        .placeholder:hover {{
            opacity: 0.9;
        }}

        .placeholder.dragover {{
            border: 3px dashed white;
            opacity: 0.8;
        }}

        .upload-text {{
            color: white;
            font-size: 1.5rem;
            text-align: center;
            padding: 1rem;
        }}

        .upload-area img {{
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            object-fit: contain;
        }}

        .upload-area canvas {{
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            filter: blur(20px);
            transform: scale(1.1);
        }}

        .delete-btn {{
            position: absolute;
            top: 10px;
            right: 10px;
            background: rgba(0, 0, 0, 0.7);
            color: white;
            border: none;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            font-size: 1.5rem;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10;
            transition: background 0.2s;
        }}

        .delete-btn:hover {{
            background: rgba(255, 0, 0, 0.8);
        }}
    </style>
</head>
<body>
    <h1>{team_route}</h1>
    {categories_html}

    <script>
        const teamName = '{team_route}';

        // Load existing images on page load
        async function loadExistingImages() {{
            for (let i = 0; i < {len(categories)}; i++) {{
                try {{
                    const response = await fetch(`/image/${{teamName}}/${{i}}.jpg`);
                    if (response.ok) {{
                        const blob = await response.blob();
                        displayImage(i, blob);
                    }}
                }} catch (e) {{
                    // Image doesn't exist yet
                }}
            }}
        }}

        function displayImage(categoryIndex, blob) {{
            const placeholder = document.getElementById(`placeholder-${{categoryIndex}}`);
            const img = document.getElementById(`image-${{categoryIndex}}`);
            const canvas = document.getElementById(`canvas-${{categoryIndex}}`);
            const deleteBtn = document.getElementById(`delete-${{categoryIndex}}`);

            const url = URL.createObjectURL(blob);

            // Create image to get dimensions
            const tempImg = new Image();
            tempImg.onload = () => {{
                // Draw blurred background
                const ctx = canvas.getContext('2d');
                canvas.width = canvas.offsetWidth;
                canvas.height = canvas.offsetHeight;
                ctx.drawImage(tempImg, 0, 0, canvas.width, canvas.height);

                // Show main image
                img.src = url;

                // Toggle visibility
                placeholder.style.display = 'none';
                canvas.style.display = 'block';
                img.style.display = 'block';
                deleteBtn.style.display = 'flex';
            }};
            tempImg.src = url;
        }}

        async function uploadImage(categoryIndex, file) {{
            const formData = new FormData();
            formData.append('image', file);
            formData.append('category', categoryIndex);
            formData.append('team', teamName);

            try {{
                const response = await fetch('/upload', {{
                    method: 'POST',
                    body: formData
                }});

                if (response.ok) {{
                    displayImage(categoryIndex, file);
                }}
            }} catch (e) {{
                alert('Upload failed: ' + e.message);
            }}
        }}

        async function deleteImage(categoryIndex) {{
            try {{
                const response = await fetch(`/delete/${{teamName}}/${{categoryIndex}}`, {{
                    method: 'DELETE'
                }});

                if (response.ok) {{
                    const placeholder = document.getElementById(`placeholder-${{categoryIndex}}`);
                    const img = document.getElementById(`image-${{categoryIndex}}`);
                    const canvas = document.getElementById(`canvas-${{categoryIndex}}`);
                    const deleteBtn = document.getElementById(`delete-${{categoryIndex}}`);

                    placeholder.style.display = 'flex';
                    canvas.style.display = 'none';
                    img.style.display = 'none';
                    deleteBtn.style.display = 'none';
                    img.src = '';
                }}
            }} catch (e) {{
                alert('Delete failed: ' + e.message);
            }}
        }}

        // Set up drag and drop for each category
        for (let i = 0; i < {len(categories)}; i++) {{
            const uploadArea = document.getElementById(`upload-${{i}}`);
            const placeholder = document.getElementById(`placeholder-${{i}}`);
            const fileInput = document.getElementById(`file-${{i}}`);
            const deleteBtn = document.getElementById(`delete-${{i}}`);

            // Click to upload
            uploadArea.addEventListener('click', (e) => {{
                if (e.target === deleteBtn || deleteBtn.contains(e.target)) {{
                    return;
                }}
                fileInput.click();
            }});

            fileInput.addEventListener('change', (e) => {{
                if (e.target.files.length > 0) {{
                    uploadImage(i, e.target.files[0]);
                }}
            }});

            // Drag and drop
            uploadArea.addEventListener('dragover', (e) => {{
                e.preventDefault();
                placeholder.classList.add('dragover');
            }});

            uploadArea.addEventListener('dragleave', () => {{
                placeholder.classList.remove('dragover');
            }});

            uploadArea.addEventListener('drop', (e) => {{
                e.preventDefault();
                placeholder.classList.remove('dragover');

                if (e.dataTransfer.files.length > 0) {{
                    uploadImage(i, e.dataTransfer.files[0]);
                }}
            }});

            // Delete button
            deleteBtn.addEventListener('click', (e) => {{
                e.stopPropagation();
                deleteImage(i);
            }});
        }}

        // Load existing images
        loadExistingImages();
    </script>
</body>
</html>'''
    return web.Response(text=html, content_type='text/html')

async def handle_upload(request):
    """Handle image upload"""
    reader = await request.multipart()

    image_data = None
    category = None
    team = None

    async for field in reader:
        if field.name == 'image':
            image_data = await field.read()
        elif field.name == 'category':
            category = await field.text()
        elif field.name == 'team':
            team = await field.text()

    if not all([image_data, category is not None, team]):
        return web.Response(text="Missing data", status=400)

    # Convert image to JPG format (handles HEIC and other formats)
    try:
        image = Image.open(io.BytesIO(image_data))

        # Convert to RGB if necessary (HEIC sometimes uses different color modes)
        if image.mode in ('RGBA', 'P', 'LA'):
            # Create white background for transparency
            background = Image.new('RGB', image.size, (255, 255, 255))
            if image.mode == 'P':
                image = image.convert('RGBA')
            background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
            image = background
        elif image.mode != 'RGB':
            image = image.convert('RGB')

        # Save as JPG
        team_dir = team
        filepath = os.path.join(team_dir, f"{category}.jpg")
        image.save(filepath, 'JPEG', quality=90)
    except Exception as e:
        print(f"Error converting image: {e}")
        return web.Response(text=f"Image conversion failed: {e}", status=400)

    # Broadcast updated counts
    await broadcast_counts()

    return web.Response(text="OK")

async def handle_delete(request):
    """Handle image deletion"""
    team = request.match_info['team']
    category = request.match_info['category']

    filepath = os.path.join(team, f"{category}.jpg")

    if os.path.exists(filepath):
        os.remove(filepath)

    # Broadcast updated counts
    await broadcast_counts()

    return web.Response(text="OK")

async def handle_image(request):
    """Serve uploaded images"""
    team = request.match_info['team']
    filename = request.match_info['filename']

    filepath = os.path.join(team, filename)

    if not os.path.exists(filepath):
        return web.Response(text="Not found", status=404)

    return web.FileResponse(filepath)

async def handle_showdown(request):
    """Serve the showdown presentation page"""
    # Build category blocks HTML
    category_blocks_html = ""
    for i, category in enumerate(categories):
        category_blocks_html += f'''
        <div class="category-block" data-index="{i}">
            <h1 class="category-title">{category}</h1>
            <div class="images-container">
                <div class="team-section">
                    <h2 class="team-name">{team_names['team1']}</h2>
                    <div class="image-wrapper" data-team="team1">
                        <img src="/image/{team_names['team1']}/{i}.jpg" alt="{team_names['team1']}" class="team-image blurred">
                    </div>
                </div>
                <div class="team-section">
                    <h2 class="team-name">{team_names['team2']}</h2>
                    <div class="image-wrapper" data-team="team2">
                        <img src="/image/{team_names['team2']}/{i}.jpg" alt="{team_names['team2']}" class="team-image blurred">
                    </div>
                </div>
            </div>
            <div class="countdown-overlay">
                <div class="countdown-number">3</div>
            </div>
            <button class="next-btn">Next</button>
        </div>
        '''

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Showdown!</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: Arial, sans-serif;
            background: #c41e3a;
            border: 20px solid #165b33;
            overflow: hidden;
            color: white;
        }}

        .category-block {{
            height: 100vh;
            display: flex;
            flex-direction: column;
            padding: 3rem;
            position: relative;
        }}

        .category-title {{
            height: 8vh;
            font-size: 3.5rem;
            text-align: center;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.5);
        }}

        .images-container {{
            flex: 1;
            display: flex;
            gap: 1.5rem;
            align-items: flex-start;
            justify-content: center;
            padding: 2rem 0;
        }}

        .team-section {{
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 1.5rem;
            min-height: 0;
            max-height: 100%;
            height: 71vh;
        }}

        .team-name {{
            font-size: 2.5rem;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }}

        .image-wrapper {{
            width: 100%;
            max-width: 600px;
            height: 100%;
            cursor: pointer;
            transition: all 0.3s;
            border-radius: 10px;
        }}

        .team-image {{
            margin: auto;
            max-width: 100%;
            max-height: 100%;
            width: auto;
            height: auto;
            object-fit: contain;
            display: block;
            transition: filter 0.5s;
        }}

        .team-image.blurred {{
            filter: blur(20px);
        }}

        .image-wrapper:hover .team-image, .image-wrapper.selected .team-image {{
            box-shadow: 0 0 1rem .3rem rgba(255, 215, 0, 0.6);
        }}

        .countdown-overlay {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.3);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10;
            pointer-events: all;
        }}

        .countdown-overlay.hidden {{
            display: none;
            pointer-events: none;
        }}

        .countdown-number {{
            font-size: 15rem;
            font-weight: bold;
            color: white;
            text-shadow: 5px 5px 10px rgba(0,0,0,0.7);
        }}

        .next-btn {{
            position: absolute;
            bottom: 3rem;
            left: 50%;
            transform: translateX(-50%);
            background: #4ade80;
            color: #1e3c72;
            border: none;
            padding: 1.5rem 4rem;
            font-size: 2rem;
            font-weight: bold;
            border-radius: 10px;
            cursor: pointer;
            box-shadow: 0 4px 16px rgba(74, 222, 128, 0.4);
            transition: all 0.2s;
            display: none;
        }}

        .next-btn:hover {{
            transform: translateX(-50%) translateY(-2px);
            box-shadow: 0 6px 20px rgba(74, 222, 128, 0.6);
        }}

        .next-btn.visible {{
            display: block;
        }}

        .winner-screen {{
            height: 100vh;
            display: none;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 3rem;
        }}

        .winner-screen.visible {{
            display: flex;
        }}

        .winner-title {{
            font-size: 5rem;
            text-shadow: 3px 3px 6px rgba(0,0,0,0.5);
            margin-bottom: 3rem;
        }}

        .scores {{
            font-size: 3rem;
            text-align: center;
        }}

        .score-line {{
            margin: 1rem 0;
        }}

        .snowflake {{
            position: fixed;
            top: -10px;
            color: white;
            font-size: 2rem;
            user-select: none;
            pointer-events: none;
            z-index: 1000;
            animation: fall linear infinite;
        }}

        @keyframes fall {{
            to {{
                transform: translateY(100vh);
            }}
        }}
    </style>
</head>
<body>
    {category_blocks_html}
    <div class="winner-screen" id="winner-screen">
        <h1 class="winner-title" id="winner-title"></h1>
        <div class="scores">
            <div class="score-line" id="score-team1"></div>
            <div class="score-line" id="score-team2"></div>
        </div>
    </div>

    <script>
        const team1Name = '{team_names['team1']}';
        const team2Name = '{team_names['team2']}';
        const totalCategories = {len(categories)};

        let currentBlock = 0;
        let scores = {{ team1: 0, team2: 0 }};
        let scrollLocked = true;

        const blocks = document.querySelectorAll('.category-block');
        const winnerScreen = document.getElementById('winner-screen');

        // Disable manual scrolling
        function preventScroll(e) {{
            if (scrollLocked) {{
                e.preventDefault();
            }}
        }}

        document.addEventListener('wheel', preventScroll, {{ passive: false }});
        document.addEventListener('touchmove', preventScroll, {{ passive: false }});

        // Start countdown for a block
        function startCountdown(block) {{
            const countdownOverlay = block.querySelector('.countdown-overlay');
            const countdownNumber = block.querySelector('.countdown-number');
            const images = block.querySelectorAll('.team-image');

            let count = 3;
            countdownNumber.textContent = count;

            const interval = setInterval(() => {{
                count--;
                if (count > 0) {{
                    countdownNumber.textContent = count;
                }} else {{
                    clearInterval(interval);
                    countdownOverlay.classList.add('hidden');
                    images.forEach(img => img.classList.remove('blurred'));
                }}
            }}, 1000);
        }}

        // Handle image click
        function handleImageClick(wrapper, team) {{
            const block = wrapper.closest('.category-block');
            const allWrappers = block.querySelectorAll('.image-wrapper');

            // Check if already selected
            if (wrapper.classList.contains('selected')) {{
                return;
            }}

            // Remove selection from other image
            allWrappers.forEach(w => w.classList.remove('selected'));

            // Select this image
            wrapper.classList.add('selected');

            // Increment score
            if (team === 'team1') {{
                scores.team1++;
            }} else {{
                scores.team2++;
            }}

            // Show next button
            const nextBtn = block.querySelector('.next-btn');
            nextBtn.classList.add('visible');
        }}

        // Setup image click handlers
        blocks.forEach(block => {{
            const wrappers = block.querySelectorAll('.image-wrapper');
            wrappers.forEach(wrapper => {{
                wrapper.addEventListener('click', () => {{
                    const team = wrapper.dataset.team;
                    handleImageClick(wrapper, team);
                }});
            }});
        }});

        // Setup next button handlers
        blocks.forEach((block, index) => {{
            const nextBtn = block.querySelector('.next-btn');
            nextBtn.addEventListener('click', () => {{
                if (index < totalCategories - 1) {{
                    currentBlock++;
                    blocks[currentBlock].scrollIntoView({{ behavior: 'smooth', block: 'start' }});
                    setTimeout(() => {{
                        startCountdown(blocks[currentBlock]);
                    }}, 500);
                }} else {{
                    // Show winner screen
                    showWinnerScreen();
                }}
            }});
        }});

        function showWinnerScreen() {{
            winnerScreen.scrollIntoView({{ behavior: 'smooth', block: 'start' }});

            setTimeout(() => {{
                winnerScreen.classList.add('visible');

                const winnerTitle = document.getElementById('winner-title');
                const scoreTeam1 = document.getElementById('score-team1');
                const scoreTeam2 = document.getElementById('score-team2');

                if (scores.team1 > scores.team2) {{
                    winnerTitle.textContent = `${{team1Name}} Wins! 🎉`;
                }} else if (scores.team2 > scores.team1) {{
                    winnerTitle.textContent = `${{team2Name}} Wins! 🎉`;
                }} else {{
                    winnerTitle.textContent = `It's a Tie! 🎊`;
                }}

                scoreTeam1.textContent = `${{team1Name}}: ${{scores.team1}}`;
                scoreTeam2.textContent = `${{team2Name}}: ${{scores.team2}}`;

                // Unlock scrolling
                scrollLocked = false;

                // Start snowflakes on winner screen
                startSnowflakes();
            }}, 500);
        }}

        // Create falling snowflakes
        function createSnowflake() {{
            const snowflake = document.createElement('div');
            snowflake.className = 'snowflake';
            snowflake.textContent = '❄';
            snowflake.style.left = Math.random() * 100 + 'vw';
            snowflake.style.fontSize = (Math.random() * 2 + 1) + 'rem';
            snowflake.style.animationDuration = (Math.random() * 3 + 5) + 's';
            snowflake.style.opacity = Math.random() * 0.6 + 0.4;
            document.body.appendChild(snowflake);

            setTimeout(() => {{
                snowflake.remove();
            }}, 8000);
        }}

        let snowflakeInterval = null;
        function startSnowflakes() {{
            if (!snowflakeInterval) {{
                snowflakeInterval = setInterval(createSnowflake, 200);
            }}
        }}

        // Start countdown for first block on page load
        setTimeout(() => {{
            startCountdown(blocks[0]);
        }}, 500);
    </script>
</body>
</html>'''
    return web.Response(text=html, content_type='text/html')

def main():
    parser = argparse.ArgumentParser(description='Photo Showdown Server')
    parser.add_argument('--team1', required=True, help='Name of team 1')
    parser.add_argument('--team2', required=True, help='Name of team 2')
    parser.add_argument('--port', type=int, default=8080, help='Port to run server on')

    args = parser.parse_args()

    global team_names
    team_names = {
        'team1': args.team1,
        'team2': args.team2
    }

    print(f"Starting Photo Showdown Server...")
    print(f"Team 1: {args.team1}")
    print(f"Team 2: {args.team2}")

    load_categories()
    create_team_directories()

    app = web.Application()
    app.router.add_get('/', handle_index)
    app.router.add_get('/ws', websocket_handler)
    app.router.add_get('/showdown', handle_showdown)
    app.router.add_post('/upload', handle_upload)
    app.router.add_delete('/delete/{team}/{category}', handle_delete)
    app.router.add_get('/image/{team}/{filename}', handle_image)
    app.router.add_get('/{team}', handle_team_page)

    print(f"\n🎄 Server running on http://localhost:{args.port}")
    print(f"📱 Home page: http://localhost:{args.port}/")
    print(f"📸 Team 1 upload: http://localhost:{args.port}/{args.team1}")
    print(f"📸 Team 2 upload: http://localhost:{args.port}/{args.team2}")
    print(f"\nPress Ctrl+C to stop\n")

    web.run_app(app, host='0.0.0.0', port=args.port)

if __name__ == '__main__':
    main()
