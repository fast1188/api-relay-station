import secrets
def generate_api_key() -> str:
    return "sk-" + secrets.token_urlsafe(48)

def mask_key(key: str) -> str:
    if len(key) > 12:
        return key[:7] + "..." + key[-4:]
    return key
