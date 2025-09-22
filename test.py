import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
import sys
import json
import requests

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
TOKEN = "eyJ0eXAiOiJKV1QiLCJub25jZSI6ImszdFJPbUtIeURIRTdEN2hWLWFMb2VkX0h5VEhHbTFjMGxjZWNvNWtGWHciLCJhbGciOiJSUzI1NiIsIng1dCI6IkpZaEFjVFBNWl9MWDZEQmxPV1E3SG4wTmVYRSIsImtpZCI6IkpZaEFjVFBNWl9MWDZEQmxPV1E3SG4wTmVYRSJ9.eyJhdWQiOiIwMDAwMDAwMy0wMDAwLTAwMDAtYzAwMC0wMDAwMDAwMDAwMDAiLCJpc3MiOiJodHRwczovL3N0cy53aW5kb3dzLm5ldC82ZmU0OGFkMi04YjdiLTQ4M2EtOGYyNS0yOGZlMWEwMzBhNzQvIiwiaWF0IjoxNzU2OTA2NzM4LCJuYmYiOjE3NTY5MDY3MzgsImV4cCI6MTc1NjkxMDk1OSwiYWNjdCI6MCwiYWNyIjoiMSIsImFjcnMiOlsicDEiXSwiYWlvIjoiQVlRQWUvOFpBQUFBQzdkRkE1MkZOWjVUSzhLWGJEQ3RLdXFpd1VWMnBidVdnbDRvVzJFTCsvZTYrUW1XWVdJSk1WcXpCVGlzemVud1NkSjZibU5rT3crVWFpWmdocXlHZzNCRnNlMjJoekZiemdZL25INjNvWkU2L1czM0x2Kzd2VDlPT0JSZUMvUTZyRFhWN0t6Y1ppYmo4THJEejVUWTk0OG1SZ3FablRCOTJQcmxlVGFwQ0tnPSIsImFtciI6WyJwd2QiLCJyc2EiLCJtZmEiXSwiYXBwX2Rpc3BsYXluYW1lIjoiR3JhcGggRXhwbG9yZXIiLCJhcHBpZCI6ImRlOGJjOGI1LWQ5ZjktNDhiMS1hOGFkLWI3NDhkYTcyNTA2NCIsImFwcGlkYWNyIjoiMCIsImRldmljZWlkIjoiMDk5YWZiMmQtMDMzOC00ZmEwLTk3ZTktMmE2YzY0ZDhmNzQ5IiwiZmFtaWx5X25hbWUiOiJDYW1wdXphbm8gTWFydGluZXoiLCJnaXZlbl9uYW1lIjoiQW50b25pbyIsImlkdHlwIjoidXNlciIsImlwYWRkciI6Ijc5LjExNi4yMzguMTgzIiwibmFtZSI6IkFudG9uaW8gQ2FtcHV6YW5vIE1hcnRpbmV6Iiwib2lkIjoiMGFkNjI0MjMtZmZhNi00MDc1LTk0ZmYtYjljOTE4NmNhZmE1Iiwib25wcmVtX3NpZCI6IlMtMS01LTIxLTEwNTYwNzY3MC0xMTEwMDYzMzEzLTMxMzA3MzA5My00NjE5NCIsInBsYXRmIjoiMyIsInB1aWQiOiIxMDAzMjAwNDc4MzkxQUMzIiwicmgiOiIxLkFWZ0Ewb3JrYjN1TE9raVBKU2otR2dNS2RBTUFBQUFBQUFBQXdBQUFBQUFBQUFCWUFKdFlBQS4iLCJzY3AiOiJBcHBsaWNhdGlvbi5SZWFkV3JpdGUuQWxsIERldmljZU1hbmFnZW1lbnRNYW5hZ2VkRGV2aWNlcy5SZWFkLkFsbCBEaXJlY3RvcnkuUmVhZC5BbGwgb3BlbmlkIFBlb3BsZVNldHRpbmdzLlJlYWQuQWxsIFBlb3BsZVNldHRpbmdzLlJlYWRXcml0ZS5BbGwgUG9saWN5LlJlYWQuQWxsIFBvbGljeS5SZWFkV3JpdGUuQXBwbGljYXRpb25Db25maWd1cmF0aW9uIHByb2ZpbGUgU2l0ZXMuRnVsbENvbnRyb2wuQWxsIFNpdGVzLk1hbmFnZS5BbGwgU2l0ZXMuUmVhZC5BbGwgVXNlci5SZWFkIFVzZXIuUmVhZC5BbGwgVXNlci5SZWFkQmFzaWMuQWxsIFVzZXIuUmVhZFdyaXRlIFVzZXIuUmVhZFdyaXRlLkFsbCBlbWFpbCIsInNpZCI6IjAwNjAyOTQ5LWYwNWYtYjA2Yi05NmQzLWU2ZWQyODljZWQ4NyIsInNpZ25pbl9zdGF0ZSI6WyJkdmNfbW5nZCIsImR2Y19jbXAiLCJrbXNpIl0sInN1YiI6Ik5kcE9vTnBIWE0zRjhzOFFjU2hNMGtyemVlVWlSN2pQY3VUNVN3ZmY0cFUiLCJ0ZW5hbnRfcmVnaW9uX3Njb3BlIjoiTkEiLCJ0aWQiOiI2ZmU0OGFkMi04YjdiLTQ4M2EtOGYyNS0yOGZlMWEwMzBhNzQiLCJ1bmlxdWVfbmFtZSI6ImFudG9uaW8uY2FtcHV6YW5vQHJpdGh1bS5jb20iLCJ1cG4iOiJhbnRvbmlvLmNhbXB1emFub0ByaXRodW0uY29tIiwidXRpIjoiNTI4WVc2a2ZYVW1uS25nMDY3TXdBQSIsInZlciI6IjEuMCIsIndpZHMiOlsiYjc5ZmJmNGQtM2VmOS00Njg5LTgxNDMtNzZiMTk0ZTg1NTA5Il0sInhtc19jYyI6WyJDUDEiXSwieG1zX2Z0ZCI6IklDNTZnaDQxSmJVSXBNUVVSQjNDLUl4b19rQWs5MDdURlBIeVNqLVRHdllCZFhObFlYTjBMV1J6YlhNIiwieG1zX2lkcmVsIjoiMTIgMSIsInhtc19zc20iOiIxIiwieG1zX3N0Ijp7InN1YiI6IjBwU3QwSkNhRF80YmlJekstSko5MG5rbWEwck5DeFdqb1pORjZHQ3ZUSlEifSwieG1zX3RjZHQiOjE0Mzg3OTEwMjV9.nHCqv4caedWQI0hXOAEwx1QY-pFH5STfblNEd6SH-YY7lF5T1vcL74uKY-2WOUdkFVZAmpgtD10UGTqYRtvOQcXM67awyCMTgpchTy3giXSSU7X4382IeWWZygTAokXo5vg3J46sLDM0LfhT9tKSHJC61pgxbD7ICe_rjy-5OyM0XnPEVuaFa2GfaA_2xXpSxV5lpLD7GX04ghwd7LCKQh8CxUpEtE39MCswsgistnAEENXyNFHVy8ERkuPvP7uOjeHSErW54jrQaYe6-Y8iBKc8WodnKNmoS-4ZXPDEOTL37Yr9v7nXpcCmlJUC7VpBhDpSW-GBh0UAhFs2zXsbOg"
client = WebClient(token="xoxe.xoxp-1-Mi0yLTM4MDg2ODE3NDctODY4NjE5MDYxMDc1Ny05NDQ5MDEyODUxMzc5LTk0NDkwMTI4NTIwMDMtM2FmMzMxMDY4ZWM1NDdmNDBlMzE0MTYxYWYxZDFlMWU3ZjgxNGJkYmU4ZTNmY2NjMzllMjFkYmFkMWNiZjhlMg")

def get_access_token() -> str:
    return TOKEN


def graph_get(path: str, access_token: str, params: dict | None = None) -> dict:
    url = f"{GRAPH_BASE}{path}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }
    resp = requests.get(url, headers=headers, params=params, timeout=30)
    try:
        resp.raise_for_status()
    except requests.HTTPError as e:
        print(f"Request failed: {e} ({resp.status_code})\n{resp.text}")
        sys.exit(1)
    return resp.json()


def list_me_events(access_token: str, top: int = 10):
    params = {
        "$top": top,
        "$orderby": "start/dateTime ASC",
    }
    data = graph_get("/me/events", access_token, params=params)
    return data.get("value", [])


def print_events(events):
    if not events:
        print("No events found.")
        return
    for e in events:
        subject = e.get("subject") or "(no subject)"
        start = e.get("start", {}).get("dateTime")
        end = e.get("end", {}).get("dateTime")
        link = e.get("webLink")
        print(f"- {subject}\n  start: {start}\n  end  : {end}\n  link : {link}\n")


def main():
    # token = get_access_token()
    # events = list_me_events(token, top=10)
    # print_events(events)
    try:
        # list all conversations you (the user) are in
        response = client.users_conversations(
            types="im,mpim,private_channel,public_channel",
            exclude_archived=True
        )
        for c in response["channels"]:
            print(f"{c['id']} {c['name']} unread={c.get('unread_count_display', 0)}")
    except SlackApiError as e:
        print("Error:", e.response["error"])

if __name__ == "__main__":
    main()