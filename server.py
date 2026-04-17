"""
YouTube NLP Bot Detector — Backend Server
==========================================
Run this instead of opening the HTML file directly.

SETUP (one time):
  pip install flask flask-cors google-api-python-client

RUN:
  python server.py

Then open:  http://localhost:5000
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os, re, math, datetime
from collections import defaultdict

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    print("ERROR: Run:  pip install google-api-python-client")
    exit(1)

app = Flask(__name__, static_folder=".")
CORS(app)

# ── Serve frontend ────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(".", "index.html")

# ── Video info endpoint ───────────────────────────────────────────────────
@app.route("/api/video")
def get_video():
    api_key  = request.args.get("key", "")
    video_id = request.args.get("id",  "")
    if not api_key or not video_id:
        return jsonify({"error": "Missing key or id"}), 400
    try:
        yt   = build("youtube", "v3", developerKey=api_key)
        resp = yt.videos().list(part="snippet,statistics", id=video_id).execute()
        if not resp.get("items"):
            return jsonify({"error": "Video not found"}), 404
        item    = resp["items"][0]
        snippet = item["snippet"]
        stats   = item["statistics"]
        thumbs  = snippet.get("thumbnails", {})
        thumb   = (thumbs.get("maxres") or thumbs.get("high") or thumbs.get("medium") or {}).get("url", "")
        return jsonify({
            "title":        snippet.get("title", ""),
            "channel":      snippet.get("channelTitle", ""),
            "thumbnail":    thumb,
            "views":        int(stats.get("viewCount",  0)),
            "likes":        int(stats.get("likeCount",  0)),
            "commentCount": int(stats.get("commentCount", 0)),
        })
    except HttpError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ── Comments endpoint ─────────────────────────────────────────────────────
@app.route("/api/comments")
def get_comments():
    api_key   = request.args.get("key",  "")
    video_id  = request.args.get("id",   "")
    max_count = int(request.args.get("max", 200))
    if not api_key or not video_id:
        return jsonify({"error": "Missing key or id"}), 400
    try:
        yt       = build("youtube", "v3", developerKey=api_key)
        comments = []
        page_token = None
        target   = min(max_count, 500)

        while len(comments) < target:
            kwargs = dict(
                part="snippet",
                videoId=video_id,
                maxResults=min(100, target - len(comments)),
                textFormat="plainText",
                order="time",
            )
            if page_token:
                kwargs["pageToken"] = page_token

            resp = yt.commentThreads().list(**kwargs).execute()

            for item in resp.get("items", []):
                top = item["snippet"]["topLevelComment"]["snippet"]
                published = top.get("publishedAt", "")
                try:
                    dt = datetime.datetime.fromisoformat(published.replace("Z", "+00:00"))
                    time_str = dt.strftime("%H:%M")
                    date_str = dt.strftime("%Y-%m-%d")
                except Exception:
                    time_str = "00:00"
                    date_str = "2025-01-01"

                comments.append({
                    "username": "@" + re.sub(r"\s+", "_", top.get("authorDisplayName") or "user"),
                    "comment":  top.get("textDisplay") or "",
                    "time":     time_str,
                    "date":     date_str,
                    "likes":    int(top.get("likeCount", 0)),
                })

            page_token = resp.get("nextPageToken")
            if not page_token:
                break

        return jsonify({"comments": comments, "total": len(comments)})

    except HttpError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("\n" + "="*50)
    print("  YouTube NLP Bot Detector — Server")
    print("="*50)
    print("  Open this in your browser:")
    print("  http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
