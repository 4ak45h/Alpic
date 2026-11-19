"""Provider clients. Results include only usage metadata returned by the provider."""
from __future__ import annotations
import os
import httpx

class IntegrationUnavailable(RuntimeError): pass

def complete(system_prompt: str, user_content: str, *, json_mode: bool=False, max_tokens: int=4000) -> dict:
    key=os.getenv("OPENAI_API_KEY")
    if not key: raise IntegrationUnavailable("OPENAI_API_KEY is not configured. No model output was generated.")
    from openai import OpenAI
    client=OpenAI(api_key=key,timeout=75,max_retries=1)
    args={"model":os.getenv("OPENAI_MODEL","gpt-4.1-mini"),"messages":[{"role":"system","content":system_prompt},{"role":"user","content":user_content}],"max_completion_tokens":max_tokens}
    if json_mode: args["response_format"]={"type":"json_object"}
    response=client.chat.completions.create(**args)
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
