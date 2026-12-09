# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

def drop_table() -> dict:
    return {
        "error": (
            "Table deletion is disabled in the "
            "fixed product catalog schema"
        )
    }