# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

from core.SQLuser import ask_user
from core.SQLcreate import database
from core.SQLcoder import sql_driver, load_model
from core.AddUser import add_new_user
from core.DebugLog import log_error, current_user
from core.DelUser import delete_user
from core.DelParts import delete_part
from core.UpdParts import update_part
from ui.Utils import clean_rows
from core.UpdUser import update_user
from dotenv import load_dotenv
from core.SchemaBuilder import schema_builder
from core.CheckDB import check_users_table

load_dotenv()

def print_result(result: dict | None) -> None:
    if result is None:
        print("No result returned.")
        return
    if "error" in result:
        print(f"Error: {result['error']}")
        return
    if result.get("ok"):
        print("Operation completed successfully.")
        for key, value in result.items():
            if key != "ok":
                print(f"{key}: {value}")
        return
    print(result)

def cli_event(event: str, text: str) -> None:
    if event == "start":
        print("\nGenerating SQL:\n", flush=True)
    elif event == "delta":
        print(text, end="", flush=True)
    elif event == "discard":
        print("\nSQL discarded.", flush=True)

def main_menu() -> None:
    session_user = current_user.get()
    history = []
    llm = None
    while True:
        current_user.set(session_user)
        print("\n--- Main Menu ---")
        print("1. Run question")
        print("2. Add product (admin only)")
        print("3. Add new user (admin only)")
        print("4. Delete user (admin only)")
        print("5. Delete product (admin only)")
        print("6. Update product (admin only)")
        print("7. Update user (admin only)")
        print("0. Logout / Exit")
        while True:
            try:
                choice = int(input("Choose action: "))
                break

            except ValueError:
                print("Invalid choice. Please enter a number.")

            except EOFError:
                print("Invalid choice. Please enter a number.")
                return

            except KeyboardInterrupt:
                print("Invalid choice. Please enter a number.")
                return

        if choice == 1:
            if llm is None:
                try:
                    print("Loading model...")
                    llm = load_model()
                    print("Model loaded.")

                except Exception as e:
                    log_error(f"Failed to load model: {e}")
                    print(f"Failed to load model: {e}")
                    continue

            result = sql_driver(
                llm,
                history=history,
                on_event=cli_event
            )
            print()
            if "error" in result:
                print(f"Error: {result['error']}")
            else:
                print(clean_rows(result.get("rows", [])))
        elif choice == 2:
            result = database()
            print_result(result)
        elif choice == 3:
            result = add_new_user()
            print_result(result)
        elif choice == 4:
            result = delete_user()
            print_result(result)
        elif choice == 5:
            result = delete_part()
            print_result(result)
        elif choice == 6:
            result = update_part()
            print_result(result)
        elif choice == 7:
            result = update_user()
            print_result(result)
        elif choice == 0:
            print("Logging out. Goodbye!")
            break
        else:
            print("Invalid choice.")

def start() -> None:
    token = current_user.set("Unknown")
    try:
        product_schema = schema_builder()
        if not product_schema.get("ok"):
            print(
                f"Database schema error: "
                f"{product_schema.get('error')}"
            )
            return
        user_schema = check_users_table()
        if not user_schema.get("ok"):
            print(
                f"User table error: "
                f"{user_schema.get('error')}"
            )
            return
        auth = ask_user()
        if auth.get("ok"):
            main_menu()
        else:
            msg = auth.get("error", "Login failure")
            print(msg)
            log_error(msg)

    except KeyboardInterrupt:
        print("\nLogging out. Goodbye!")

    except EOFError:
        print("\nLogging out. Goodbye!")

    except Exception as e:
        log_error(f"Unexpected error in start(): {e}")
        print(f"Unexpected error: {e}")

    finally:
        current_user.reset(token)

if __name__ == '__main__':
    start()
