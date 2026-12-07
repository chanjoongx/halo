"""The Space's code with the real endpoint stopped: every recorded task renders, and a live run ends with the notice."""

import os
import sys
import time

root, key_file, url = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]
with open(key_file, encoding="utf-8") as handle:
    os.environ["DEMO_ENDPOINT_TOKEN"] = handle.read().strip()
os.environ["DEMO_ENDPOINT_URL"] = url
os.chdir(root)
sys.path.insert(0, root)
import app  # noqa: E402

shown = 0
for group in app._GROUPS:
    for _, key in app._task_choices(group):
        out = app.show_recorded(key)
        assert out[1].startswith("**Verified success") and out[3].startswith("**Verified success"), key
        shown += 1
print(f"recorded: {shown} tasks in {len(app._GROUPS)} groups render both sides")  # noqa: T201
began = time.monotonic()
*_, last = app.live("hotel", "open", 7)
print(  # noqa: T201
    f"live with the endpoint stopped: {time.monotonic() - began:.1f} s | {last[0]} | tabs: {getattr(last[-1], 'selected', None)}"
)
