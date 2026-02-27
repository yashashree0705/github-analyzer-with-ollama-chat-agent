import httpx
import os
from typing import Dict, List
from datetime import datetime, timedelta

async def analyze_github(username: str) -> Dict:
    headers = {
        "Authorization": f"token {os.getenv('GITHUB_TOKEN')}",
        "Accept": "application/vnd.github.v3+json"
    }
    
    async with httpx.AsyncClient(headers=headers, timeout=10.0) as client:
    
        profile = await client.get(f"https://api.github.com/users/{username}")
        profile_data = profile.json()
        
        repos = await client.get(f"https://api.github.com/users/{username}/repos?per_page=100")
        repos_data = repos.json()
   
        stats = {
            "username": profile_data.get("login", username),
            "name": profile_data.get("name", ""),
            "avatar": profile_data.get("avatar_url", ""),                
            "bio": profile_data.get("bio", ""),
            "followers": profile_data.get("followers", 0),
            "following": profile_data.get("following", 0),
            "public_repos": profile_data.get("public_repos", 0),
            "stars_received": sum(repo.get("stargazers_count", 0) for repo in repos_data),
            "forks": sum(repo.get("forks_count", 0) for repo in repos_data),
            "languages": {},
            "recent_activity": []
        }
        
        for repo in repos_data:
            lang = repo.get("language", "Unknown")
            stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
        
        return stats
