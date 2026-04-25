import imaplib
import email
from email.header import decode_header
import os
from dotenv import load_dotenv

load_dotenv()
def fetch_unread_emails(imap_url, username, password):
    """
    Connects to the specified IMAP server and fetches unread emails.
    Returns a list of dictionaries containing the email details.
    """
    try:
        mail = imaplib.IMAP4_SSL(imap_url)
        mail.login(username, password)
    except Exception as e:
        print(f"Failed to connect or login: {e}")
        return []

    # Select the mailbox you want to check
    mail.select("inbox")

    # Search for unread emails
    status, messages = mail.search(None, "UNSEEN")

    emails = []
    if status == "OK":
        # messages is a string of space separated IDs
        email_ids = messages[0].split()
        for eid in email_ids:
            # fetch the email message by ID
            res, msg = mail.fetch(eid, "(RFC822)")
            for response in msg:
                if isinstance(response, tuple):
                    # parse a bytes email into a message object
                    msg = email.message_from_bytes(response[1])
                    
                    # decode the email subject
                    subject_header = decode_header(msg.get("Subject", ""))[0]
                    subject, encoding = subject_header
                    if isinstance(subject, bytes):
                        # if it's a bytes, decode to str
                        subject = subject.decode(encoding if encoding else "utf-8", errors="ignore")
                    
                    # decode email sender
                    from_header = decode_header(msg.get("From", ""))[0]
                    from_, encoding = from_header
                    if isinstance(from_, bytes):
                        from_ = from_.decode(encoding if encoding else "utf-8", errors="ignore")
                    
                    # extract content
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            content_type = part.get_content_type()
                            content_disposition = str(part.get("Content-Disposition"))
                            
                            if content_type == "text/plain" and "attachment" not in content_disposition:
                                body_bytes = part.get_payload(decode=True)
                                if body_bytes:
                                    body = body_bytes.decode(errors="ignore")
                                break # just get the first text/plain part
                    else:
                        content_type = msg.get_content_type()
                        if content_type == "text/plain":
                            body_bytes = msg.get_payload(decode=True)
                            if body_bytes:
                                body = body_bytes.decode(errors="ignore")
                            
                    emails.append({
                        "id": eid.decode(),
                        "subject": subject,
                        "from": from_,
                        "body": body[:1000] # truncate body to first 1000 chars for summarization
                    })
    mail.logout()
    return emails

if __name__ == "__main__":
    # Example usage
    # Ensure you set your IMAP server and credentials in your environment variables
    # For Gmail, you will need to use an App Password.
    IMAP_SERVER = os.environ.get("IMAP_SERVER", "imap.gmail.com")
    EMAIL_ACCOUNT = os.environ.get("EMAIL_ACCOUNT", "your_email@gmail.com")
    EMAIL_PASSWORD = os.environ.get("EMAIL_PASSWORD", "your_app_password")

    print(f"Fetching unread emails from {IMAP_SERVER} for {EMAIL_ACCOUNT}...")
    unread_emails = fetch_unread_emails(IMAP_SERVER, EMAIL_ACCOUNT, EMAIL_PASSWORD)
    
    print(f"Found {len(unread_emails)} unread emails.")
    for em in unread_emails:
        print(f"From: {em['from']}")
        print(f"Subject: {em['subject']}")
        print("---")
