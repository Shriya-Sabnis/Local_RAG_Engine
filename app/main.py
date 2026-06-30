#This file is the simplest runnable program for the project right now. It calls the CLI scan function so you can execute the scanner end-to-end and confirm your config plus directory traversal work correctly.
#Until you build a more complete CLI argument parser, the fastest way to test is to call it directly from app/main.py. Your recap shows app.main already serves as the current entrypoint, so this is fine for now.


import sys


from app.cli.app import run_ask, run_parse_preview, run_query_search
from app.cli.app import run_watch
def main() -> None:
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m app.main parse-preview")
        print('  python -m app.main query-search "your query here"')
        return

    command = sys.argv[1].strip().lower()

    if command == "parse-preview":
        run_parse_preview()
        return

    if command == "query-search":
        if len(sys.argv) >= 3:
            query = " ".join(sys.argv[2:]).strip()
        else:
            query = input("Enter search query: ").strip()

        if not query:
            print("Search query cannot be empty.")
            return

        run_query_search(query)
        return

    if command == "ask":
        if len(sys.argv) >= 3:
            query = " ".join(sys.argv[2:]).strip()
        else:
            query = input("Enter question: ").strip()

        if not query:
            print("Question cannot be empty.")
            return

        run_ask(query)
        return
    
    if command == "watch":
        if len(sys.argv) < 3:
            print("Usage: python -m app.main watch <path1> [path2] [...]")
            return
        run_watch(sys.argv[2:])
    print(f"Unknown command: {command}")
    print("Available commands: parse-preview, query-search, ask")


if __name__ == "__main__":
    main()