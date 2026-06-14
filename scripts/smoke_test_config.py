from app.core.config import settings


def main() -> None:
    print("APP_NAME:", settings.app_name)
    print("APP_ENV:", settings.app_env)
    print("POSTGRES_HOST:", settings.postgres_host)
    print("POSTGRES_PORT:", settings.postgres_port)
    print("QDRANT_URL:", settings.qdrant_url)
    print("QDRANT_COLLECTION:", settings.qdrant_collection)
    print("TEXTUAL_JSON_DIR:", settings.textual_json_dir)
    print("VISUAL_JSON_DIR:", settings.visual_json_dir)


if __name__ == "__main__":
    main()