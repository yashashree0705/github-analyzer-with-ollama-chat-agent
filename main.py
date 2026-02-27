from fastapi import FastAPI, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import httpx
import os
import traceback
from typing import Dict, Any
from datetime import datetime

app = FastAPI(title=" GitHub Analyzer + AI Chat", debug=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    context: str = ""

@app.post("/api/chat")
async def chat_with_ai(request: ChatRequest):
    """AI Chat - Native Ollama"""
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "http://localhost:11434/api/chat",
                json={
                    "model": "llama3.2:1b",
                    "messages": [{"role": "user", "content": request.message}],
                    "stream": False
                }
            )
            return {"reply": response.json()["message"]["content"]}
    except Exception as e:
        return {"reply": f"Ollama error: {str(e)}"}

@app.post("/analyze")
async def analyze_profile(username: str = Form(...)):
    """ FIXED GitHub Analyzer with FULL logging"""
    print(f" ANALYZING USER: {username}")  # Debug log
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    try:
        async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
            print("Fetching profile...")
            profile_response = await client.get(f"https://api.github.com/users/{username}")
            print(f" Profile status: {profile_response.status_code}")
            
            if profile_response.status_code != 200:
                return JSONResponse(
                    status_code=404,
                    content={"success": False, "error": f"User {username} not found (HTTP {profile_response.status_code})"}
                )
            
            profile_data = profile_response.json()
            
            print("Fetching repos...")
            repos_response = await client.get(f"https://api.github.com/users/{username}/repos?per_page=30")
            print(f" Repos status: {repos_response.status_code}")
            repos_data = repos_response.json()
            
            stats = {
                "username": profile_data.get("login", username),
                "name": profile_data.get("name", "No name"),
                "avatar": profile_data.get("avatar_url", ""),
                "bio": profile_data.get("bio", "No bio"),
                "followers": profile_data.get("followers", 0),
                "following": profile_data.get("following", 0),
                "public_repos": profile_data.get("public_repos", 0),
                "stars": sum(repo.get("stargazers_count", 0) for repo in repos_data),
                "languages": {}
            }
            
            # Count languages
            for repo in repos_data:
                lang = repo.get("language", "Other")
                stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
            
            print(f"SUCCESS: {stats['username']} - {stats['followers']} followers")
            return {"success": True, "data": stats}
            
    except httpx.TimeoutException:
        print(" TIMEOUT ERROR")
        return JSONResponse(
            status_code=408,
            content={"success": False, "error": "GitHub API timeout - try again"}
        )
    except Exception as e:
        error_msg = f"ERROR: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": f"Network error: {str(e)}"}
        )

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return """
<!DOCTYPE html>
<html>
<head>
    <title> GitHub Profile Analyzer + AI</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body class="bg-gradient-to-br from-gray-50 to-gray-100 min-h-screen py-12 px-4">
    <div class="max-w-4xl mx-auto">
        <div class="text-center mb-16">
            <h1 class="text-5xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent mb-4">
                GitHub Profile Analyzer
            </h1>
            <p class="text-xl text-gray-600 max-w-2xl mx-auto">Try "torvalds" or "microsoft"</p>
        </div>

        <div class="bg-white rounded-3xl shadow-2xl p-12 mb-12 max-w-2xl mx-auto">
            <form id="analyzeForm" class="flex flex-col sm:flex-row gap-4">
                <input type="text" name="username" placeholder="torvalds" value="torvalds"
                       class="flex-1 px-6 py-4 border-2 border-gray-200 rounded-2xl focus:ring-4 focus:ring-blue-500 text-lg font-medium" required>
                <button type="submit" class="px-12 py-4 bg-gradient-to-r from-purple-600 to-blue-600 text-white font-bold rounded-2xl shadow-xl hover:shadow-2xl transition-all text-lg">
                    Analyze Now
                </button>
            </form>
        </div>

        <div id="results" class="hidden space-y-8">
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div class="bg-gradient-to-br from-blue-500 to-blue-600 p-8 rounded-3xl text-white shadow-2xl">
                    <div class="text-4xl font-black mb-2" id="followers">0</div><div class="text-lg opacity-90">Followers</div>
                </div>
                <div class="bg-gradient-to-br from-green-500 to-green-600 p-8 rounded-3xl text-white shadow-2xl">
                    <div class="text-4xl font-black mb-2" id="repos">0</div><div class="text-lg opacity-90">Repos</div>
                </div>
                <div class="bg-gradient-to-br from-purple-500 to-purple-600 p-8 rounded-3xl text-white shadow-2xl">
                    <div class="text-4xl font-black mb-2" id="stars">0</div><div class="text-lg opacity-90">Stars</div>
                </div>
                <div class="bg-gradient-to-br from-orange-500 to-orange-600 p-8 rounded-3xl text-white shadow-2xl">
                    <div class="text-4xl font-black mb-2" id="languages">0</div><div class="text-lg opacity-90">Languages</div>
                </div>
            </div>

            <div class="bg-white rounded-3xl shadow-2xl p-10">
                <div class="flex flex-col lg:flex-row gap-8 items-center text-center lg:text-left">
                    <img id="avatar" class="w-32 h-32 rounded-3xl shadow-2xl ring-4 ring-white" alt="Avatar">
                    <div>
                        <h2 id="username" class="text-4xl font-black text-gray-900 mb-3"></h2>
                        <p id="name" class="text-2xl text-gray-700 mb-4 font-semibold"></p>
                        <p id="bio" class="text-lg text-gray-600 max-w-2xl leading-relaxed"></p>
                    </div>
                </div>
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
                <div class="bg-white p-8 rounded-3xl shadow-xl">
                    <h3 class="text-2xl font-bold text-gray-900 mb-6"> Language Usage</h3>
                    <canvas id="langChart" width="400" height="300"></canvas>
                </div>
                <div class="bg-gradient-to-br from-blue-50 to-indigo-50 p-8 rounded-3xl shadow-xl border-2 border-blue-100">
                    <h3 class="text-2xl font-bold text-gray-900 mb-6"> Recommendations</h3>
                    <div id="recommendations" class="space-y-4"></div>
                </div>
            </div>
        </div>
    </div>

    <!-- AI Chat Widget -->
    <button onclick="toggleChat()" id="chatBtn" class="fixed bottom-6 right-6 w-16 h-16 bg-blue-600 text-white rounded-full shadow-2xl z-50 flex items-center justify-center text-2xl">💬</button>
    <div id="chatModal" class="fixed bottom-24 right-6 w-80 h-96 bg-white rounded-3xl shadow-2xl flex flex-col hidden z-50 border">
        <div class="p-4 bg-gradient-to-r from-blue-500 to-purple-600 text-white flex items-center justify-between">
            <div class="flex items-center gap-2">
                <div class="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center">🤖</div>
                <div><div class="font-bold">ASE AI</div><div class="text-sm opacity-90">Billing Assistant</div></div>
            </div>
            <button onclick="toggleChat()" class="hover:bg-white/20 p-1 rounded-full">✕</button>
        </div>
        <div id="chatMessages" class="flex-1 p-4 overflow-y-auto space-y-3 bg-gray-50">
            <div class="text-xs text-gray-500 text-center">Ask about billing data!</div>
        </div>
        <div class="p-4 border-t">
            <div class="flex gap-2">
                <input id="chatInput" placeholder="Top salesrep?" class="flex-1 px-4 py-3 border rounded-2xl focus:ring-2 focus:ring-blue-500 outline-none">
                <button onclick="sendMessage()" class="w-12 bg-blue-600 text-white rounded-2xl hover:bg-blue-700 flex items-center justify-center">➤</button>
            </div>
        </div>
    </div>

    <script>
        let chatOpen = false;
        function toggleChat() {
            document.getElementById('chatModal').classList.toggle('hidden');
            document.getElementById('chatBtn').innerHTML = chatOpen ? '💬' : '✕';
            chatOpen = !chatOpen;
        }

        async function sendMessage() {
            const input = document.getElementById('chatInput');
            const messages = document.getElementById('chatMessages');
            const msg = input.value.trim();
            if (!msg) return;
            
            messages.innerHTML += `<div class="flex justify-end"><div class="bg-blue-600 text-white px-4 py-2 rounded-2xl max-w-xs">${msg}</div></div>`;
            input.value = ''; messages.scrollTop = messages.scrollHeight;
            
            messages.innerHTML += `<div class="flex"><div class="bg-gray-200 px-4 py-2 rounded-2xl max-w-xs">🤖 Thinking...</div></div>`;
            messages.scrollTop = messages.scrollHeight;
            
            try {
                const res = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({message: msg, context: 'test'})
                });
                const data = await res.json();
                messages.innerHTML = messages.innerHTML.replace('Thinking...', data.reply);
            } catch(e) {
                messages.innerHTML += `<div class="flex"><div class="bg-red-100 text-red-800 px-4 py-3 rounded-2xl max-w-xs">Ollama offline</div></div>`;
            }
            messages.scrollTop = messages.scrollHeight;
        }
        document.getElementById('chatInput').addEventListener('keypress', e => e.key === 'Enter' && sendMessage());

        //  FIXED ANALYZER
        document.getElementById('analyzeForm').addEventListener('submit', async e => {
            e.preventDefault();
            const formData = new FormData(e.target);
            const username = formData.get('username').trim();
            const btn = e.target.querySelector('button');
            btn.textContent = 'Analyzing...'; btn.disabled = true;
            
            try {
                console.log('Sending request for:', username);
                const res = await fetch('/analyze', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: new URLSearchParams({username: username})
                });
                const data = await res.json();
                console.log(' Response:', data);
                
                if (data.success) {
                    displayResults(data.data);
                    document.getElementById('results').classList.remove('hidden');
                } else {
                    alert(' ' + data.error);
                }
            } catch (error) {
                console.error('Network error:', error);
                alert(' Network error: ' + error.message);
            }
            
            btn.textContent = 'Analyze Now'; btn.disabled = false;
        });

        function displayResults(stats) {
            document.getElementById('followers').textContent = stats.followers?.toLocaleString() || 0;
            document.getElementById('repos').textContent = stats.public_repos || 0;
            document.getElementById('stars').textContent = stats.stars?.toLocaleString() || 0;
            document.getElementById('languages').textContent = Object.keys(stats.languages || {}).length;
            
            document.getElementById('avatar').src = stats.avatar + '?s=200';
            document.getElementById('username').textContent = '@' + stats.username;
            document.getElementById('name').textContent = stats.name;
            document.getElementById('bio').textContent = stats.bio;
            
            const ctx = document.getElementById('langChart').getContext('2d');
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: Object.keys(stats.languages || {}),
                    datasets: [{data: Object.values(stats.languages || {}), backgroundColor: ['#EF4444','#F59E0B','#10B981','#3B82F6','#8B5CF6','#EC4899','#06B6D4']}]
                },
                options: {responsive: true, plugins: {legend: {position: 'bottom'}}}
            });
        }
    </script>
</body>
</html>
    """

@app.get("/health")
async def health():
    return {"status": "OK", "timestamp": str(datetime.now())}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
