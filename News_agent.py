import os
import sys
import smtplib
import logging
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import requests
from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # reads variables from the .env file sitting next to this script

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("news_agent.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("news_agent")

NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL", GMAIL_ADDRESS)

TOPICS = [t.strip() for t in os.getenv("TOPICS", "").split(",") if t.strip()]
KEYWORDS = [k.strip() for k in os.getenv("KEYWORDS", "").split(",") if k.strip()]
COUNTRY = os.getenv("NEWS_COUNTRY", "us")
ARTICLES_PER_SOURCE = int(os.getenv("ARTICLES_PER_SOURCE", "8"))

REQUIRED = {
    "NEWSAPI_KEY": NEWSAPI_KEY,
    "GROQ_API_KEY": GROQ_API_KEY,
    "GMAIL_ADDRESS": GMAIL_ADDRESS,
    "GMAIL_APP_PASSWORD": GMAIL_APP_PASSWORD,
}
missing = [k for k, v in REQUIRED.items() if not v]
if missing:
    log.error(f"Missing required settings in .env: {', '.join(missing)}")
    sys.exit(1)


def fetch_top_headlines():
    url = "https://newsapi.org/v2/top-headlines"
    params = {"country": COUNTRY, "pageSize": ARTICLES_PER_SOURCE, "apiKey": NEWSAPI_KEY}
    return _get_articles(url, params, label="Top Headlines")


def fetch_topic(topic: str):
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": topic,
        "sortBy": "publishedAt",
        "language": "en",
        "pageSize": ARTICLES_PER_SOURCE,
        "apiKey": NEWSAPI_KEY,
    }
    return _get_articles(url, params, label=f"Topic: {topic}")


def fetch_keyword(keyword: str):
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": f'"{keyword}"',
        "sortBy": "publishedAt",
        "language": "en",
        "pageSize": ARTICLES_PER_SOURCE,
        "apiKey": NEWSAPI_KEY,
    }
    return _get_articles(url, params, label=f"Keyword: {keyword}")


def _get_articles(url, params, label):
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        articles = data.get("articles", [])
        log.info(f"Fetched {len(articles)} articles for [{label}]")
        return {
            "label": label,
            "articles": [
                {
                    "title": a.get("title"),
                    "source": (a.get("source") or {}).get("name"),
                    "url": a.get("url"),
                    "description": a.get("description"),
                    "publishedAt": a.get("publishedAt"),
                }
                for a in articles
                if a.get("title") and a.get("title") != "[Removed]"
            ],
        }
    except requests.RequestException as e:
        log.error(f"Failed to fetch [{label}]: {e}")
        return {"label": label, "articles": []}


def gather_all_news():
    sections = [fetch_top_headlines()]
    for topic in TOPICS:
        sections.append(fetch_topic(topic))
    for keyword in KEYWORDS:
        sections.append(fetch_keyword(keyword))
    return sections



def build_raw_digest_text(sections):
    chunks = []
    for section in sections:
        if not section["articles"]:
            continue
        chunks.append(f"\n### {section['label']}")
        for a in section["articles"]:
            chunks.append(
                f"- {a['title']} ({a['source']})\n  {a['description'] or ''}\n  Link: {a['url']}"
            )
    return "\n".join(chunks)


def summarize_with_groq(raw_text: str) -> str:
    client = Groq(api_key=GROQ_API_KEY)

    system_prompt = (
        "You are a personal news editor. You will be given raw news articles "
        "grouped by section (top headlines, topics, and tracked keywords). "
        "Write a clean, skimmable daily digest in HTML.\n\n"
        "Rules:\n"
        "- Keep each section from the input as its own section in the output, "
        "using the same section titles.\n"
        "- Under each section, give 3-6 bullet points. Each bullet: a short bolded "
        "headline-style summary (your own words, not copied from the source) "
        "followed by 1 sentence of context, then a link.\n"
        "- Skip near-duplicate stories.\n"
        "- If a section has no real articles, omit it entirely.\n"
        "- Output ONLY valid HTML body content (no <html> or <head> tags) using "
        "<h2>, <ul>, <li>, <a>, <b> tags. No preamble, no markdown, no code fences."
    )

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        max_tokens=4000,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text},
        ],
    )

    html = response.choices[0].message.content.strip()

    # Some models wrap output in ```html fences despite instructions — strip if present
    if html.startswith("```"):
        html = html.split("```")[1]
        if html.startswith("html"):
            html = html[4:]
        html = html.strip()

    return html


def send_email(html_body: str):
    today = datetime.now().strftime("%B %d, %Y")
    subject = f"Your News Digest — {today}"

    full_html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; max-width: 700px; margin: auto; color:#222;">
        <h1 style="border-bottom:2px solid #333; padding-bottom:8px;">📰 Daily Digest — {today}</h1>
        {html_body}
        <p style="color:#888; font-size:12px; margin-top:30px;">
          Generated automatically by your News Agent.
        </p>
      </body>
    </html>
    """

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    msg.attach(MIMEText(full_html, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_ADDRESS, RECIPIENT_EMAIL, msg.as_string())

    log.info(f"Email sent to {RECIPIENT_EMAIL}")



def main():
    log.info("Starting daily news agent run...")

    sections = gather_all_news()
    total_articles = sum(len(s["articles"]) for s in sections)
    if total_articles == 0:
        log.warning("No articles fetched at all — check your NewsAPI key/quota. Aborting.")
        return

    raw_text = build_raw_digest_text(sections)
    log.info("Summarizing with Groq...")
    digest_html = summarize_with_groq(raw_text)

    log.info("Sending email...")
    send_email(digest_html)

    log.info("Done.")


if __name__ == "__main__":
    main()