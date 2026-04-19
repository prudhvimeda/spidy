#!/usr/bin/env python3
import asyncio
import json
import os
import sys

# Ensure project root is on sys.path so local packages can be imported when
# the script is executed from an external shell/terminal.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.model_selector import ModelSelector

def main():
    sel = ModelSelector()
    info = {
        "model_id": sel.current_model.model_id,
        "base_url": sel.current_model.base_url,
        "is_local": sel.current_model.is_local,
    }
    print(json.dumps(info))
    health = asyncio.run(sel.check_health())
    print(json.dumps(health))

if __name__ == '__main__':
    main()
