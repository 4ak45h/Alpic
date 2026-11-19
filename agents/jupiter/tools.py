# jupiter authorized capability boundary.
CAPABILITY = 'Provider-gated tool interface; execution adapter pending.'
EXTERNAL_ACTIONS_REQUIRE_CEO_APPROVAL = True
def available() -> bool:
    return False  # Do not claim results until an adapter is configured.
