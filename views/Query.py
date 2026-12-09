# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import flet as ft
from ui.Utils import clean_rows
from core.DebugLog import log_error

def show_query(page: ft.Page, state, api, go) -> None:
    page.clean()
    page.scroll = ft.ScrollMode.ALWAYS
    question_tf = ft.TextField(label="Question", multiline=True, min_lines=3, max_lines=6, width=600)
    status_txt = ft.Text("")
    result_tf = ft.Text("")

    async def run_click(e) -> None:
        if not question_tf.value or not question_tf.value.strip():
            status_txt.value = "Question is missing"
            page.update()
            return
        if run_button.disabled:
            return
        run_button.disabled = True
        status_txt.value = "Running..."
        result_tf.value = ""
        page.update()
        try:
            finished = False

            async for message in api.aisql_stream(
                    state.token,
                    question_tf.value
            ):
                event = message["event"]
                data = message["data"]
                if event == "start":
                    status_txt.value = "Generating SQL..."
                    result_tf.value = ""
                elif event == "delta":
                    result_tf.value += data
                elif event == "discard":
                    status_txt.value = "Regenerating SQL..."
                    result_tf.value = ""
                elif event == "result":
                    sql = data["sql"]
                    answer = clean_rows(data["rows"])
                    result_tf.value = f"Generated SQL:\n{sql}\n\nAnswer:\n{answer}"
                    status_txt.value = "OK"
                    finished = True
                elif event == "error":
                    result_tf.value = ""
                    status_txt.value = f"Error: {data}"
                    finished = True
                page.update()
            if not finished:
                raise RuntimeError("Stream ended without result")

        except Exception as ex:
            log_error(f"Request failed: {ex}")
            result_tf.value = ""
            status_txt.value = f"Request failed: {ex}"

        finally:
            run_button.disabled = False
            page.update()

    async def logout_click(e) -> None:
        if run_button.disabled:
            return
        try:
            response = await api.logout(state.token)
            response.raise_for_status()

        except Exception as ex:
            log_error(f"Logout failed: {ex}")

        finally:
            state.username = ""
            state.password = ""
            state.token = ""
            go("login")

    async def exit_click(e) -> None:
        if run_button.disabled:
            return
        await page.window.destroy()

    async def back_click(e) -> None:
        if run_button.disabled:
            return
        go("main menu")

    run_button = ft.Button("Run", on_click=run_click)
    page.add(
        ft.Column(
            [
                ft.Text(f"Logged in as: {state.username}"),
                question_tf,
                ft.Row(
                    [
                        run_button,
                        ft.Button("Back", on_click=back_click),
                        ft.Button("Logout", on_click=logout_click),
                        ft.Button("Exit", on_click=exit_click)
                    ],
                    alignment=ft.MainAxisAlignment.CENTER
                ),
                status_txt,
                result_tf
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
    )
    page.update()