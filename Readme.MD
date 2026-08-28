aily News Agent — Setup Guide

This project fetches your daily news (general headlines + topics/keywords you choose), has Claude write a clean digest, and emails it to you every morning via Gmail — fully automated on your Windows machine.

How it works, in one sentence: a Python script pulls articles from NewsAPI → sends them to Claude to summarize → emails the result to you → Windows Task Scheduler runs the script automatically every day.

Total setup time: ~20-30 minutes, one time only.

Step 1 — Install Python (skip if already installed)
Go to https://www.python.org/downloads/
Download the latest Python 3 installer for Windows.
Run it. Important: on the first install screen, check the box "Add python.exe to PATH" before clicking Install.
Verify it worked: open Command Prompt (search "cmd" in the Start menu) and type:
   python --version

You should see something like Python 3.12.x.

Step 2 — Get your NewsAPI key (free)

This is the service that supplies the raw news articles.

Go to https://newsapi.org/register and sign up (free tier gives you 100 requests/day, more than enough for one digest a day).
After signing up, your API key is shown on your account page. Copy it.

Free tier limitation: articles are delayed ~24h on the "everything" endpoint, which is fine for a daily digest that runs once a day.

Step 3 — Get your Groq API key

This is what lets the script use an LLM (via Groq) to write the digest.

Go to https://console.groq.com/keys
Sign in / create an account, click "Create API Key", and copy it.
Groq's free tier is generous and plenty for one digest a day — you likely won't need to add billing at all for this use case.
The default model in .env is llama-3.3-70b-versatile. You can swap it for any other model Groq supports (check https://console.groq.com/docs/models) by changing GROQ_MODEL in .env.
Step 4 — Create a Gmail "App Password"

Gmail won't let scripts log in with your normal password. You need a special 16-character App Password instead.

Go to https://myaccount.google.com/security
Turn on 2-Step Verification if it isn't already on (App Passwords require this).
Go to https://myaccount.google.com/apppasswords
Under "App name", type something like news-agent and click Create.
Google will show you a 16-character password (e.g. abcd efgh ijkl mnop). Copy it — you won't be able to see it again. Remove the spaces when you paste it into the .env file later.
Step 5 — Download and set up the project
Save the project files below into a folder, e.g. C:\Users\<you>\news-agent\
Open Command Prompt and navigate there:
   cd C:\Users\<you>\news-agent
Install the required Python packages:
   pip install -r requirements.txt
Rename .env.example to .env (in File Explorer, or run ren .env.example .env in Command Prompt).
Open .env in Notepad and fill in:
NEWSAPI_KEY — from Step 2
GROQ_API_KEY — from Step 3
GMAIL_ADDRESS — the Gmail account sending the email
GMAIL_APP_PASSWORD — the 16-character password from Step 4 (no spaces)
RECIPIENT_EMAIL — where you want the digest delivered
TOPICS — broad interests, comma-separated (e.g. technology,finance)
KEYWORDS — specific companies/people/terms, comma-separated (e.g. OpenAI,Tesla,Nepal)
Save the file.
Step 6 — Test it manually

Still in Command Prompt, in the project folder, run:

python news_agent.py

You should see log lines about fetching articles, summarizing, and sending the email. Check your inbox — you should get a digest within a minute or two. A news_agent.log file is also created in the folder for troubleshooting.

Common issues:

SMTPAuthenticationError → double-check the App Password has no spaces and 2-Step Verification is on.
401 from NewsAPI → key typo, or you're on a network that blocks it.
No articles fetched → check your TOPICS/KEYWORDS spelling, or NewsAPI daily quota.
Step 7 — Automate it with Windows Task Scheduler

This makes it run every day without you touching it.

Search "Task Scheduler" in the Start menu and open it.
Click Create Basic Task (right panel).
Name it Daily News Agent, click Next.
Trigger: choose Daily, click Next, set your preferred time (e.g. 7:00 AM), click Next.
Action: choose Start a program, click Next.
In "Program/script", find your Python path by running where python in Command Prompt and pasting the result here (e.g. C:\Users\<you>\AppData\Local\Programs\Python\Python312\python.exe).
In "Add arguments", put:
   news_agent.py
In "Start in", put your project folder path, e.g.:
   C:\Users\<you>\news-agent
Click Next, then Finish.

Make it work even if you're not logged in (optional): right-click the task in Task Scheduler → Properties → check "Run whether user is logged on or not." You'll be prompted for your Windows password once.

Your computer does need to be turned on (not asleep) at the scheduled time for this to run — if that's a problem, let me know and I can help you move this to a cheap always-on cloud server instead.

Customizing later
Change TOPICS / KEYWORDS / send time any time by editing .env or the Task Scheduler trigger — no code changes needed.
Want a different tone or format for the digest (e.g. shorter, bullet-only, no descriptions)? Edit the system_prompt text inside news_agent.py in the summarize_with_groq function — it's plain English instructions to the model, easy to tweak.
Want a different/faster/higher-quality Groq model? Just change GROQ_MODEL in .env — no code changes needed.
Project files
news_agent.py — the main script
requirements.txt — Python package list
.env.example — template for your secrets/settings (rename to .env)
README.md — this guide