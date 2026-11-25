"""Authorize the local application using the account holder's browser."""
import argparse
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
DEFAULT_SECRETS = Path(__file__).resolve().parent / ".secrets"


def authorize(secrets_dir: Path) -> Credentials:
    token_path = secrets_dir / "token.json"
    if token_path.exists():
        credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if credentials.valid:
            return credentials
        if credentials.refresh_token:
            try:
                credentials.refresh(Request())
            except RefreshError:
                credentials = None
    else:
        credentials = None
    if not credentials or not credentials.valid:
        client_file = secrets_dir / "credentials.json"
        if not client_file.is_file():
            raise ValueError(f"請把 Desktop OAuth 用戶端放在 {client_file}")
        config = json.loads(client_file.read_text(encoding="utf-8-sig"))
        if "installed" not in config:
            raise ValueError("請選用 Google Cloud 的桌面應用程式 OAuth 用戶端。")
        flow = InstalledAppFlow.from_client_config(config, SCOPES)
        credentials = flow.run_local_server(
            host="127.0.0.1", port=0, timeout_seconds=300,
            authorization_prompt_message="請在開啟的瀏覽器選擇帳號並同意試算表權限。",
            success_message="Google returned your choice. You can return to the classroom app.",
        )
    with NamedTemporaryFile("w", dir=secrets_dir, delete=False, encoding="utf-8") as temp:
        temp.write(credentials.to_json())
    try:
        os.replace(temp.name, token_path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return credentials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--secrets-dir", type=Path,
                        default=Path(os.environ.get("CLASSROOM_SECRETS_DIR", DEFAULT_SECRETS)))
    args = parser.parse_args()
    try:
        authorize(args.secrets_dir)
    except Exception as error:
        # Provider exceptions can contain the callback URL or request metadata.
        print(f"OAuth 未完成（{type(error).__name__}）。請確認桌面用戶端、網路及帳號同意後再試。", flush=True)
        return 1
    print("OAuth 完成；可開始測試此帳號有權編輯的試算表。", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
