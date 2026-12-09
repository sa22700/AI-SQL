# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

from dataclasses import dataclass

@dataclass
class AppState:
    username: str = ""
    password: str = ""
    token: str = ""
