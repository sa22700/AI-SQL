# SPDX-FileCopyrightText: 2026 Pirkka Toivakka
# SPDX-License-Identifier: AGPL-3.0-only

import traceback
import os
from datetime import datetime
from contextvars import ContextVar

current_user = ContextVar("current_user", default="Unknown")

def log_error(error_message) -> dict:
    try:
        timestamp = datetime.now().replace(microsecond=0)
        with open(os.getenv('ERROR_LOG'), "a", encoding="utf-8") as log:
            log.write(f"Error: {timestamp}, User: {current_user.get()}, {error_message}\n")
            log.write(traceback.format_exc())
            log.write("\n" + "=" * 40 + "\n")
        return {"ok": True}

    except (OSError, TypeError, ValueError) as e:
        return {"error": f"Logging failed: {e}"}