"""Writes, renders, uploads a Short, then learns from its stats."""
import json, os, random, re, time, subprocess, sys, textwrap, wave, datetime as dt
from pathlib import Path
import requests
from render import render

STATE = Path("state.json")
CHANNELS = {"youtube": "6b22f839b77058c040ed0a31",
            "instagram": "6b22f818b77058c040ed08f9",
            "tiktok": "6b22f85eb77058c040ed0b9b"}
TECHNIQUES = """gaslighting; love bombing; DARVO; foot-in-the-door; door-in-the-face; anchoring;
false scarcity; social proof; reciprocity trap; triangulation; the silent treatment; guilt-tripping;
mirroring; hot and cold treatment; future faking; moving the goalposts; flying monkeys;
intermittent reinforcement; sunk cost trap; authority bias; fear of missing out; negging;
hoovering; word salad; projection; playing the victim; false urgency; the low-ball; love testing;
isolation from friends; the foot-in-the-mouth compliment; strategic helplessness; smear campaigns;
cold reading; the Benjamin Franklin effect; decoy pricing; manufactured outrage;
the nice-guy mask; weaponised vulnerability; trauma bonding; the Barnum effect""".replace("\n", " ").split(";")
TECHNIQUES = [t.strip() for t in TECHNIQUES]
MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
VOICE = "en_US-ryan-high"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
STYLES = ["question hook", "story hook", "warning-sign hook", "myth-busting hook", "scenario quiz hook"]

def ask_ai(prompt):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}},
        timeout=120)
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

def youtube():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                    client_id=os.environ["YT_CLIENT_ID"],
                    client_secret=os.environ["YT_CLIENT_SECRET"],
                    token_uri="https://oauth2.googleapis.com/token")
    return build("youtubeAnalytics", "v2", credentials=c)

def update_stats(videos, analytics):
    today = dt.date.today()
    for v in videos:
        if (today - dt.date.fromisoformat(v["date"])).days < 3:
            continue
        q = dict(ids="channel==MINE", startDate=v["date"], endDate=str(today),
                 filters=f"video=={v['id']}")
        try:
            rows = analytics.reports().query(metrics="views,averageViewPercentage", **q).execute().get("rows")
            if rows:
                v["views"], v["watched_pct"] = rows[0]
            curve = analytics.reports().query(metrics="audienceWatchRatio",
                    dimensions="elapsedVideoTimeRatio", **q).execute().get("rows")
            if curve:
                # where the biggest drop happens, as a fraction of the video
                drops = [(curve[i-1][1] - curve[i][1], curve[i][0]) for i in range(1, len(curve))]
                at = max(drops)[1]
                v["drop_at"] = at
                v["drop_line"] = v["lines"][min(int(at * len(v["lines"])), len(v["lines"]) - 1)]
        except Exception as e:
            print("stats skipped:", v["id"], e)

def write_script(videos):
    scored = [v for v in videos if "watched_pct" in v]
    scored.sort(key=lambda v: (v["watched_pct"], v["views"]), reverse=True)
    keep = ("topic", "style", "lines", "views", "watched_pct", "drop_line")
    slim = lambda vs: [{k: v.get(k) for k in keep} for v in vs]
    used = {v["topic"].lower() for v in videos}
    fresh = [t for t in TECHNIQUES if t.lower() not in used]
    tactic = random.choice(fresh) if fresh else "a manipulation technique not in this list: " + str([v["topic"] for v in videos])
    # mostly use the best style, sometimes explore a new one
    style = scored[0]["style"] if scored and random.random() > 0.3 else random.choice(STYLES)
    return style, ask_ai(f"""Write a 25-35 second YouTube Short (45-60 seconds) about dark psychology,
that teaches this tactic: {tactic}. Name it, explain how it
works and why it affects people, give a short everyday example, then how to spot it and
respond. Frame it for self-protection, not as steps for using it on someone.
No invented studies or statistics. No claims about real people.
Opening style: {style}. First line under 10 words.
Best past videos (learn what worked): {json.dumps(slim(scored[:4]))}
Worst (avoid their weaknesses): {json.dumps(slim(scored[-3:] if len(scored) > 6 else []))}
In the JSON, set topic to exactly: {tactic} (or the technique's name if you chose it).
The video is 45-60 seconds, calm and serious. Return JSON:
{{"topic": str, "title": str (under 80 chars), "description": str,
"scenes": [10 to 14 objects, one short spoken sentence each (max 14 words):
 {{"text": str,
  "visual": "two" | "one" | "bars" | "network" | "brain" | "chat",
  "tag": short HUD label of 1-3 words, e.g. "Cognitive empathy",
  "icon": "heart" | "eye" | "pause" | "none"   (only for two/one),
  "bars": [[label, 0 to 1, status word]] (only for bars, max 3),
  "chat": text of a message, under 40 characters (only for chat)}}]}}
Use "two" for scenes about two people, "brain" only for what the mind does, "bars" for
reactions and effects, "chat" for an example sentence someone would say.""")

def host(path):
    """Commit the video to this PUBLIC repo so Buffer can download it."""
    Path("media").mkdir(exist_ok=True)
    for f in Path("media").glob("*.mp4"):
        f.unlink()
    name = f"media/{dt.datetime.now():%Y%m%d%H%M%S}.mp4"
    Path(path).rename(name)
    git = lambda *a: subprocess.run(["git", *a], check=True, capture_output=True, text=True).stdout.strip()
    git("add", "-A", "media"); git("commit", "-m", "video"); git("push")
    return f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{git('rev-parse', 'HEAD')}/{name}"

def buffer(query, variables):
    r = requests.post("https://api.buffer.com", json={"query": query, "variables": variables},
                      headers={"Authorization": "Bearer " + os.environ["BUFFER_API_KEY"]}, timeout=120)
    r.raise_for_status()
    body = r.json()
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]

def publish(url, s):
    caption = s["description"] + "\n#psychology #manipulation"
    meta = {
        "youtube": {"youtube": {"type": "short", "title": s["title"][:95], "categoryId": "27",
                    "privacy": "public", "madeForKids": False, "isAiGenerated": True}},
        "instagram": {"instagram": {"type": "reel", "shouldShareToFeed": True, "isAiGenerated": True}},
        "tiktok": {"tiktok": {"isAiGenerated": True}},
    }
    posts = {}
    for service, channel in CHANNELS.items():
        try:
            res = buffer("""mutation($input: CreatePostInput!) { createPost(input: $input) {
                ... on PostActionSuccess { post { id } } ... on MutationError { message } } }""",
                {"input": {"channelId": channel, "text": caption, "schedulingType": "automatic",
                           "mode": "shareNow", "assets": [{"video": {"url": url}}],
                           "metadata": meta[service]}})["createPost"]
            if "post" not in res:
                raise RuntimeError(res.get("message"))
            posts[service] = res["post"]["id"]
        except Exception as e:
            print("FAILED on", service, e)
    return posts

def youtube_id(post_id):
    for _ in range(30):
        post = buffer("query($input: PostInput!) { post(input: $input) { status externalLink } }",
                      {"input": {"id": post_id}})["post"]
        if post["externalLink"]:
            return re.split(r"[/=]", post["externalLink"].split("&")[0])[-1]
        if post["status"] == "error":
            break
        time.sleep(30)

def main():
    videos = json.loads(STATE.read_text()) if STATE.exists() else []
    analytics = youtube()
    update_stats([v for v in videos if v.get("id")], analytics)
    style, s = write_script(videos)
    s["lines"] = [x["text"] for x in s["scenes"]]
    posts = publish(host(render(s["scenes"])), s)
    if not posts:
        sys.exit("nothing was posted")
    vid = None
    try:
        vid = youtube_id(posts["youtube"]) if "youtube" in posts else None
    except Exception as e:
        print("could not get YouTube link:", e)
    videos.append({"id": vid, "buffer": posts, "date": str(dt.date.today()), "style": style,
                   "topic": s["topic"], "lines": s["lines"]})
    STATE.write_text(json.dumps(videos, indent=1))
    if len(posts) < len(CHANNELS):
        Path("failed").touch()

if __name__ == "__main__":
    main()
