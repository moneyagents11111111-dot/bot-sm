# Setup: Dark Psychology Shorts Bot (do once, on a computer)

You need: a computer, Python (python.org; on Windows tick "Add Python to PATH"),
and logins for Google (the account that owns your YouTube channel) and Buffer.

## A. Get the files
1. Unzip shorts-bot.zip.
2. Show hidden files so you can see the `.github` folder
   (Mac: Cmd+Shift+. / Windows: File Explorer > View > Show > Hidden items).

## B. GitHub
3. Make a free account at github.com.
4. New repository. Set it to PUBLIC and tick "Add a README".
5. Add file > Upload files. Drag in everything from the unzipped folder
   (bot.py, render.py, auth.py, requirements.txt, SETUP.md and the .github folder). Commit.
6. Check `.github/workflows/post.yml` appears in the repo. If not: Add file > Create new file,
   type `.github/workflows/post.yml` as the name, paste in the file's contents, commit.
7. Settings > Actions > General > Workflow permissions > "Read and write permissions" > Save.

## C. Keys (keep private, never paste them in chat)
8. Gemini key: aistudio.google.com > Get API key.
9. Buffer key: publish.buffer.com/settings/api > create a key.

## D. YouTube stats access (so it learns where people click off)
10. console.cloud.google.com > create a new project.
11. Search "YouTube Analytics API" > Enable.
12. OAuth consent screen (or "Google Auth Platform"): choose External, fill in app name and your email.
13. Audience > click Publish app, so it says "In production" (otherwise logins expire after 7 days).
14. Clients > Create client > type "Desktop app". Download the JSON, rename it `client_secret.json`,
    put it in the unzipped folder. DO NOT upload it to GitHub.
15. Open Terminal (Mac) / Command Prompt (Windows). Type `cd ` then drag the folder into the window, press Enter.
16. Run: `pip install google-auth-oauthlib` (Mac: `pip3`).
17. Run: `python auth.py` (Mac: `python3 auth.py`).
18. Sign in and choose the DarkMindUK channel. If Google warns "unverified app",
    click Advanced > continue.
19. It prints three values: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN. Copy them.

## E. Add the keys to GitHub
20. Repo > Settings > Secrets and variables > Actions > New repository secret.
21. Add these five, names exactly as written:
    GEMINI_API_KEY, BUFFER_API_KEY, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN

## F. Run it
22. Actions tab (enable workflows if asked) > post-short > Run workflow.
23. After a few minutes check TikTok, YouTube and Instagram.
24. If the run has a red cross, open it, copy the error (remove any keys) and send it to Claude.

After that it posts daily at 17:00 UTC. Check it about once a week.
