# saturn employee entrypoint and provider availability check.
from agents.base import instructions, require_provider
EMPLOYEE_ID = 'EMP 008'
SLUG = 'saturn'
def system_instructions() -> str:
    return instructions(SLUG)
def ensure_model_available() -> None:
    require_provider()
