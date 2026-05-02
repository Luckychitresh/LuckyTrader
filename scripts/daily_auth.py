from __future__ import annotations

from settings import load_config


def main() -> None:
    config = load_config()
    if not config.kite_api_key or not config.kite_api_secret:
        raise SystemExit("KITE_API_KEY and KITE_API_SECRET are required in .env")

    from kiteconnect import KiteConnect

    kite = KiteConnect(api_key=config.kite_api_key)
    print("Open this login URL and complete Zerodha login:")
    print(kite.login_url())
    request_token = input("Paste request_token: ").strip()
    session = kite.generate_session(request_token, api_secret=config.kite_api_secret)
    print("KITE_ACCESS_TOKEN=" + session["access_token"])


if __name__ == "__main__":
    main()

