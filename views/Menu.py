# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import flet as ft
from core.DebugLog import log_error

def show_page(page: ft.Page, state, api, go) -> None:
    page.clean()
    status_txt = ft.Text("")

    async def logout_click(e) -> None:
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
        await page.window.destroy()

    def nav(route: str):
        async def _handler(e) -> None:
            go(route)
        return _handler

    page.add(
        ft.Column(
            [
                ft.Text(f"Logged in as: {state.username}"),
                ft.Row(
                    [
                        ft.Button("Query", on_click=nav("query")),
                        ft.Button("Add product", on_click=nav("database")),
                        ft.Button("Add user", on_click=nav("register")),
                        ft.Button("Delete user", on_click=nav("delete")),
                        ft.Button("Delete product", on_click=nav("parts")),
                        ft.Button("Update product", on_click=nav("update")),
                        ft.Button("Update user", on_click=nav("update-user")),
                        ft.Button("Logout", on_click=logout_click),
                        ft.Button("Exit", on_click=exit_click),
                    ],
                    wrap=True,
                    spacing=10,
                    run_spacing=10,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                status_txt,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        )
    )
    page.update()
