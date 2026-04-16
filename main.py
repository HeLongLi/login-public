from common.config import load_env_config


def main() -> None:
    env = load_env_config()
    print(
        "API automation test project is ready. "
        f"Current environment: {env['current_env']}. "
        "Run pytest to execute the demo suites."
    )


if __name__ == "__main__":
    main()
