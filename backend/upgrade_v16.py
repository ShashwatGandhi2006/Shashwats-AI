
from pathlib import Path
import re
import ast

path = Path(__file__).resolve().parent / "main.py"
backup = path.with_name("main_v1_5_backup.py")

source = path.read_text(encoding="utf-8-sig")

if not backup.exists():
    backup.write_text(source, encoding="utf-8")

source = re.sub(
    r'version\s*=\s*["\']1\.5\.0["\']',
    'version="1.6.0"',
    source
)

source = re.sub(
    r'(["\']version["\']\s*:\s*)["\']1\.5\.0["\']',
    r'\g<1>"1.6.0"',
    source
)

if "app.include_router(programming_router)" not in source:
    source += '''

from programming_api import router as programming_router

app.include_router(programming_router)
'''

ast.parse(source)

path.write_text(source, encoding="utf-8")

print("Nexus AI v1.6 main.py generated successfully.")
print("Original backend saved:", backup)
print("Updated backend saved:", path)
