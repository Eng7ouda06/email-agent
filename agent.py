import os
import json
import base64
from groq import Groq
from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def get_gmail_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def get_unread_emails(service, max_results=5):
    results = service.users().messages().list(
        userId='me', labelIds=['INBOX'], q='is:unread', maxResults=max_results
    ).execute()
    messages = results.get('messages', [])
    emails = []
    for msg in messages:
        txt = service.users().messages().get(userId='me', id=msg['id']).execute()
        payload = txt['payload']
        headers = payload['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown')
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                    break
        elif 'body' in payload:
            data = payload['body'].get('data', '')
            if data:
                body = base64.urlsafe_b64decode(data).decode('utf-8')
        emails.append({
            'id': msg['id'],
            'subject': subject,
            'from': sender,
            'body': body[:500]
        })
    return emails

def summarize_emails(emails):
    if not emails:
        print("No unread emails found.")
        return
    for i, email in enumerate(emails):
        print(f"\n{'='*50}")
        print(f"Email {i+1}: {email['subject']}")
        print(f"From: {email['from']}")
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Summarize this email in 2-3 sentences. Be concise."},
                {"role": "user", "content": f"Subject: {email['subject']}\n\nBody: {email['body']}"}
            ]
        )
        print(f"Summary: {response.choices[0].message.content}")
        print(f"Email ID: {email['id']}")

def draft_reply(service, email_id, reply_text):
    original = service.users().messages().get(userId='me', id=email_id).execute()
    headers = original['payload']['headers']
    subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
    to = next((h['value'] for h in headers if h['name'] == 'From'), '')
    thread_id = original['threadId']

    message_text = f"To: {to}\nSubject: Re: {subject}\n\n{reply_text}"
    encoded = base64.urlsafe_b64encode(message_text.encode()).decode()
    
    service.users().messages().send(
        userId='me',
        body={'raw': encoded, 'threadId': thread_id}
    ).execute()
    print("Reply sent!")

def generate_reply(email):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "Write a professional email reply. Be concise and polite."},
            {"role": "user", "content": f"Subject: {email['subject']}\nFrom: {email['from']}\nBody: {email['body']}"}
        ]
    )
    return response.choices[0].message.content

# ── Main ──
print("Connecting to Gmail...")
service = get_gmail_service()
print("Connected!\n")

print("Fetching unread emails...")
emails = get_unread_emails(service)
summarize_emails(emails)

if emails:
    print("\n" + "="*50)
    reply_choice = input("\nDo you want to reply to any email? (yes/no): ")
    if reply_choice.lower() == 'yes':
        email_num = int(input(f"Which email? (1-{len(emails)}): ")) - 1
        selected = emails[email_num]
        print("\nGenerating reply...")
        reply = generate_reply(selected)
        print(f"\nGenerated reply:\n{reply}")
        confirm = input("\nSend this reply? (yes/no): ")
        if confirm.lower() == 'yes':
            draft_reply(service, selected['id'], reply)