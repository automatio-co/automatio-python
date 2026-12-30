"""All calls on the live API: python tests/live.py <file with a task key> <file with a data key>"""

import asyncio
import pathlib
import sys

from automatio import AsyncAutomatio, Automatio

task_key, data_key = (pathlib.Path(path).read_text().strip() for path in sys.argv[1:3])
data = Automatio(data_key)
print("me", list(data.me()))
print("search", data.search("heat pumps", country="de")[0])
print("read", data.read_page("https://example.com").title)
print("shot", data.screenshot("https://example.com", device="mobile"))
print("task", asyncio.run(AsyncAutomatio(task_key).run_task("Reply with the word ok. Use no tools.")))
