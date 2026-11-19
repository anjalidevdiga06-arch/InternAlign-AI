
import os

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

TOKEN_FILE = os.path.join(
    BASE_DIR, "google_auth", "token.json"
)

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def get_gmail_service():

    if not os.path.exists(TOKEN_FILE):
        return None

    creds = Credentials.from_authorized_user_file(
        TOKEN_FILE, SCOPES
    )

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    if not creds or not creds.valid:
        return None

    return build("gmail", "v1", credentials=creds)


def identify_status(subject):
    subject = subject.lower()

    if any(word in subject for word in [
        "rejected", "not selected", "unsuccessful"
    ]):
        return "Rejected"

    if any(word in subject for word in [
        "shortlisted", "shortlisted for"
    ]):
        return "Shortlisted"

    if any(word in subject for word in [
        "interview", "schedule a call"
    ]):
        return "Interview Invitation"

    if any(word in subject for word in [
        "assessment", "coding test", "test invitation"
    ]):
        return "Assessment Invitation"

    if any(word in subject for word in [
        "application received", "successfully applied",
        "application confirmation"
    ]):
        return "Application Received"

    if any(word in subject for word in [
        "application submitted", "thank you for applying",
        "we received your application"
    ]):
        return "Applied"

    return "Needs Review"


def detect_applications():
    service = get_gmail_service()

    if service is None:
        return []

    query = (
    'newer_than:90d '
    '{ "thank you for applying" '
    '"application received" '
    '"application submitted" '
    '"successfully applied" '
    '"interview invitation" '
    '"assessment invitation" '
    'shortlisted }'
)

    results = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=50
    ).execute()

    applications = []

    for message in results.get("messages", []):
        details = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="metadata",
            metadataHeaders=["From", "Subject", "Date"]
        ).execute()

        headers = {
            h["name"].lower(): h["value"]
            for h in details.get("payload", {}).get("headers", [])
        }

        subject = headers.get("subject", "")

        applications.append({
            "email_id": message["id"],
            "sender": headers.get("from", "Unknown"),
            "subject": subject,
            "date": headers.get("date", "Unknown"),
            "status": identify_status(subject)
        })

    return applications


def detect_applications_for_user(credentials):

    service = build(
        "gmail",
        "v1",
        credentials=credentials
    )

    query = (
        'newer_than:90d '
        '{ "thank you for applying" '
        '"application received" '
        '"application submitted" '
        '"successfully applied" '
        '"interview invitation" '
        '"assessment invitation" '
        'shortlisted }'
    )

    results = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=50
    ).execute()

    applications = []

    for message in results.get("messages", []):

        details = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="metadata",
            metadataHeaders=["From", "Subject", "Date"]
        ).execute()

        headers = {
            h["name"].lower(): h["value"]
            for h in details.get("payload", {}).get("headers", [])
        }

        subject = headers.get("subject", "")

        applications.append({
            "email_id": message["id"],
            "sender": headers.get("from", "Unknown"),
            "subject": subject,
            "date": headers.get("date", "Unknown"),
            "status": identify_status(subject)
        })

    return applications
