# AI Email Agent

An AI-powered email agent that reads, summarizes, and drafts replies to Gmail emails.

## Features
- Read unread Gmail emails
- AI-powered summaries
- Generate smart replies
- Send replies directly from the UI

## Stack
- **Backend:** Flask, Python
- **LLM:** Llama 3.3 70B via Groq API
- **Email:** Gmail API (Google OAuth)

## Setup
```bash
pip install flask groq google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client python-dotenv
```

Add your Groq API key to `.env`:
