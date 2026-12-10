"""Provider clients. Results include only usage metadata returned by the provider."""
from __future__ import annotations
import os
import httpx

class IntegrationUnavailable(RuntimeError): pass

GEMINI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"

def ai_configuration() -> dict:
    """Resolve the configured model provider without returning its secret key."""
    requested=os.getenv("AI_PROVIDER", "").strip().lower()
    openai_key=os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key=os.getenv("GEMINI_API_KEY", "").strip()
    google_key=os.getenv("GOOGLE_API_KEY", "").strip()
    if requested and requested not in {"openai", "gemini"}:
        raise IntegrationUnavailable("AI_PROVIDER must be either 'openai' or 'gemini'.")

    # Accept common Google variable names and the old OPENAI_API_KEY field when
    # Gemini is explicitly selected, so changing providers does not expose keys.
    gemini_key_in_legacy_field=bool(openai_key.startswith("AIza"))
    provider=requested or ("gemini" if gemini_key or google_key or gemini_key_in_legacy_field else "openai")
    if provider=="gemini":
        key=gemini_key or google_key or openai_key
        if not key:
            raise IntegrationUnavailable("Gemini is selected but GEMINI_API_KEY is not configured. Add your Google AI Studio key there; do not paste it into chat.")
        return {"provider":"gemini","key":key,"model":os.getenv("GEMINI_MODEL","gemini-3.1-flash-lite"),"base_url":GEMINI_BASE_URL}

    if not openai_key:
        raise IntegrationUnavailable("OpenAI is selected but OPENAI_API_KEY is not configured. Set AI_PROVIDER=gemini and GEMINI_API_KEY to use Gemini.")
    return {"provider":"openai","key":openai_key,"model":os.getenv("OPENAI_MODEL","gpt-4.1-mini"),"base_url":None}

def ai_is_configured() -> bool:
    try:
        ai_configuration()
        return True
    except IntegrationUnavailable:
        return False

def complete(system_prompt: str, user_content: str, *, json_mode: bool=False, max_tokens: int=4000) -> dict:
    config=ai_configuration()
    from openai import OpenAI
    client_args={"api_key":config["key"],"timeout":75,"max_retries":1}
    if config["base_url"]: client_args["base_url"]=config["base_url"]
    client=OpenAI(**client_args)
    args={"model":config["model"],"messages":[{"role":"system","content":system_prompt},{"role":"user","content":user_content}]}
    args["max_tokens" if config["provider"]=="gemini" else "max_completion_tokens"]=max_tokens
    if json_mode: args["response_format"]={"type":"json_object"}
    try:
        response=client.chat.completions.create(**args)
    except Exception as exc:
        # Convert provider errors to short actionable messages and never include
        # request headers (which contain the API key) in the task checkpoint.
        from openai import APIStatusError, AuthenticationError, RateLimitError
        name=config["provider"].capitalize()
        if isinstance(exc, AuthenticationError):
            raise IntegrationUnavailable(f"{name} rejected the API key. Check AI_PROVIDER and the matching key variable, then restart the backend.") from exc
        if isinstance(exc, RateLimitError):
            raise IntegrationUnavailable(f"{name} rate or quota limit reached. Check the provider project, model access, and current limits; then retry the task.") from exc
        if isinstance(exc, APIStatusError):
            if exc.status_code==404:
                raise IntegrationUnavailable(f"{name} model '{config['model']}' is unavailable to this API key. Set the model supported by your provider project.") from exc
            raise IntegrationUnavailable(f"{name} API returned HTTP {exc.status_code}. Check provider availability and model access, then retry.") from exc
        raise
    usage=response.usage
    return {"text":response.choices[0].message.content or "","model":response.model,"input_tokens":usage.prompt_tokens if usage else None,"output_tokens":usage.completion_tokens if usage else None,"cached_tokens":getattr(getattr(usage,"prompt_tokens_details",None),"cached_tokens",None) if usage else None}

def search_web(query: str) -> list[dict]:
    key=os.getenv("TAVILY_API_KEY")
    if not key: raise IntegrationUnavailable("TAVILY_API_KEY is not configured. Mercury research was not run.")
    with httpx.Client(timeout=httpx.Timeout(25.0,connect=8.0)) as client:
        response=client.post("https://api.tavily.com/search",json={"api_key":key,"query":query,"search_depth":"advanced","max_results":6,"include_answer":False,"include_raw_content":False})
        response.raise_for_status()
        payload=response.json()
    return [{"title":r.get("title","Untitled"),"url":r.get("url",""),"snippet":r.get("content","")[:1800],"published_date":r.get("published_date")} for r in payload.get("results",[]) if r.get("url")]
