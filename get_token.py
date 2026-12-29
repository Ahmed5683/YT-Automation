from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

flow = InstalledAppFlow.from_client_secrets_file("client_secrets.json", SCOPES)

# open_browser=False tells it NOT to try launching a browser
creds = flow.run_local_server(port=8080, open_browser=False)

with open("token.json", "w") as f:
    f.write(creds.to_json())

print("✅ token.json created!")