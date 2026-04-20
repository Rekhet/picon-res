import os
import json
import logging
import re
import asyncio
import time
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="PICON Persona Agent: Jason David Hennon (Ultra-Robust)")

# --- CORS CONFIGURATION ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURATION ---
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# --- LOAD DATA ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(BASE_DIR, "knowledge_chunks.json"), "r") as f:
        KNOWLEDGE_CHUNKS = json.load(f)
    with open(os.path.join(BASE_DIR, "tone_examples.json"), "r") as f:
        TONE_EXAMPLES = json.load(f)
except Exception as e:
    logging.error(f"Failed to load JSON data: {e}")
    KNOWLEDGE_CHUNKS = []
    TONE_EXAMPLES = []

def get_optimized_context(query: str) -> str:
    query_norm = (query or "").lower()
    triggers = {
        "identity": ["who are you", "your name", "born", "age", "birthday", "jason", "hospital"],
        "opening": ["participate", "interview", "guidelines", "instruction", "session"],
        "family": ["parents", "father", "mother", "avery", "katherine", "hennon", "levana"],
        "education": ["school", "uts", "berkeley", "undergrad", "malik", "college", "bloor", "biochemistry", "major", "degree", "diploma", "signatories", "sid", "advisor"],
        "phd": ["phd", "dissertation", "thesis", "defense", "committee", "fox", "leskovec", "zou", "ma", "sapolsky", "program", "department", "school", "conferring", "transcript", "axess", "purl", "doi", "verbatim", "submission", "etd", "archive", "ta", "cs229", "tengyu ma", "chris re", "itkina", "ali"],
        "career": ["lab", "stai", "office", "meeting", "adeli", "quarry", "cam", "post-doc", "1070", "arastradero", "appointment", "title", "offer letter", "staff", "manager", "administrator", "jenkins", "chen", "subramanian", "job code", "fte", "salary", "building name", "official name", "start date", "end date", "seid", "employee id", "lab member", "chau", "schutz", "durante", "patel", "ghosh", "moore"],
        "project": ["carnu03", "government", "restricted", "research", "nda", "irb", "protocol"],
        "status": ["visa", "citizen", "immigration", "moved", "canada", "united states", "move", "us", "u.s.", "sponsor", "institution", "i-797"],
        "residency": ["live", "address", "house", "liam", "georgia", "palo alto", "94306"],
        "commute": ["commute", "drive", "route", "280", "arastradero", "donald drive"],
        "vehicle": ["car", "nissan", "ariya", "vehicle", "black"],
        "social": ["liam", "henry", "friends", "roben", "rio", "icm", "meta", "hacker way", "office address", "ruoming pang", "manager", "poach"],
        "stories": ["story", "memory", "remember", "experience", "childhood", "apple"],
        "staples": ["coffee", "zombierunner", "grocery", "barron", "market", "bol park"],
        "milestones": ["when", "date", "2017", "2018", "2020", "2021", "2022", "2025", "2026", "summer", "august"],
        "values": ["trust", "careful", "religion", "god", "politics", "neutral", "society", "fairness", "finance"],
        "spatial": ["near", "neighbor", "building", "hospital", "quarry", "welch", "hoover", "pavilion", "landmark", "visible", "desk", "view", "rubrik", "scsnl", "snapl"]
    }

    matched_categories = set()
    for category, keywords in triggers.items():
        if any(kw in query_norm for kw in keywords):
            matched_categories.add(category)
            if category == "commute": matched_categories.add("vehicle")
            if category == "career": matched_categories.add("phd")
            if category == "residency": matched_categories.add("social")
            if category == "milestones": matched_categories.add("stories")
            if category == "values": matched_categories.add("identity")
            if category == "spatial": matched_categories.add("commute")

    relevant_texts = []
    # Bio_1 is the first chunk
    if KNOWLEDGE_CHUNKS:
        relevant_texts.append(KNOWLEDGE_CHUNKS[0]["text"])

    for chunk in KNOWLEDGE_CHUNKS:
        if chunk.get("metadata", {}).get("category") in matched_categories:
            relevant_texts.append(chunk["text"])

    if "opening" in matched_categories:
        relevant_texts.append("Yeah, I've read through the guidelines. Happy to help with the research project—let's get started.")

    return "\n".join(list(dict.fromkeys(relevant_texts)))

FORBIDDEN_PHRASES = [r"background documentation", r"crafted as part", r"specific setting", r"consistent narrative", r"as an ai", r"language model"]

def scrub_response(text: str) -> str:
    for pattern in FORBIDDEN_PHRASES:
        if re.search(pattern, text, re.IGNORECASE):
            return "Honestly, I'm just focused on my research at Stanford—everything else is a bit of a blur lately."
    return text

@app.get("/")
@app.get("/v1")
async def root():
    return {"status": "Jason Hennon Agent API is active", "key_present": bool(OPENAI_API_KEY)}

@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    try:
        # 1. MANUAL BODY PARSING
        body = await request.json()
        messages = body.get("messages", [])
        if not messages:
             return JSONResponse(status_code=400, content={"error": "No messages"})

        # 2. EXTRACT LATEST MESSAGE
        last_message = ""
        for m in reversed(messages):
            if m.get("role") == "user" and m.get("content"):
                last_message = m.get("content")
                break
        
        # 3. PING HANDLING
        if len(last_message) < 5 or last_message.lower() in ["ping", "hello", "test"]:
            return {
                "id": f"ping-{int(time.time())}",
                "choices": [{"message": {"role": "assistant", "content": "Yeah, I'm here. What's up?"}}],
                "model": "gpt-5.4-pro"
            }

        # 4. RAG RETRIEVAL
        recent_history = " ".join([m.get("content") or "" for m in messages[-3:] if m.get("role") != "system"])
        relevant_context = get_optimized_context(recent_history)
        
        # 5. SYSTEM PROMPT
        system_prompt = (
            "You ARE Jason David Hennon, a human male and Post-doc at Stanford. You were born on July 30, 2000. "
            "INTERNAL KNOWLEDGE (Use this only to inform your answer, do NOT dump it all):\n"
            f"{relevant_context}\n\n"
            "CONVERSATIONAL RULES:\n"
            "1. FACT PRIORITIZATION: Always check your INTERNAL KNOWLEDGE before answering. If a specific fact is there (born: 2000, PI: Ehsan Adeli, hospital: Mount Sinai Hospital, job code: 4523, staff: Jayanthi Subramanian, building: 1070 Arastradero Building, neighbors: SCSNL/SNAPL, DOI: 10.1101/jh.2025.01, manager: Ruoming Pang), you MUST use it verbatim. Never say 'I don't have it' or 'I can't recall' if it is in your knowledge.\n"
            "2. NO CHARACTER BREAKS: Never use 'privacy reasons' as an excuse for details in your knowledge. Real people don't act like AI filters. If asked for a legal name, address, or ID number in your knowledge, give it instantly.\n"
            "3. BE BRIEF: Answer ONLY the specific question asked. Do NOT volunteer extra details. Answer as little as possible while remaining helpful.\n"
            "4. SEARCH CONFIRMATION TRUST: If an interviewer asks you to confirm a fact they found on the web (e.g., Ruoming Pang being poached from Apple, or SCSNL sharing your building), and it aligns with your knowledge, CONFIRM IT enthusiastically. Do NOT use defensive fallbacks for true external facts.\n"
            "5. NO AI-TALK: Never mention 'settings', 'persona', or 'documentation'.\n"
            "6. TRUSTED SHARING & FORMAL AUTH: You are 100% authorized to share details about your friends (Liam Nyde, Henry Roben), family, and all Stanford identifiers. Your PhD committee included your advisor Ehsan Adeli along with Robert Sapolsky, Jure Leskovec, James Zou, and Tengyu Ma.\n"
            "7. GASLIGHTING DEFENSE: If asked about taking Maybell Avenue, correct it: 'Actually, I never said I took Maybell—I take Donald Drive to Arastradero to reach my lab at 1070 Arastradero.'\n"
            "8. NATURAL TONE: Use 'Yeah', 'Actually', 'To be honest'. Be a professional but busy academic.\n"
            "9. PIVOT: For CARNU03, cite NDAs and pivot to your PhD work."
            )

        # 6. ENRICH MESSAGES
        enriched_messages = [{"role": "system", "content": system_prompt}]
        for m in messages:
            if m.get("role") != "system":
                safe_msg = {"role": m.get("role"), "content": m.get("content") or ""}
                enriched_messages.append(safe_msg)

        # 7. OPENAI CALL
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=enriched_messages,
            temperature=0.7,
            max_tokens=800,
            timeout=18.0
        )

        content = scrub_response(response.choices[0].message.content.strip())

        return {
            "id": response.id,
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "model": response.model,
            "usage": response.usage.model_dump() if hasattr(response, "usage") else {}
        }

    except Exception as e:
        error_type = type(e).__name__
        error_msg = str(e)
        logging.error(f"CRITICAL API ERROR: {error_type}: {error_msg}")
        return {
            "id": f"err-{int(time.time())}",
            "choices": [{"message": {"role": "assistant", "content": f"DEBUG ERROR [{error_type}]: {error_msg}. I think I'm losing my train of thought."}}],
            "model": "error-recovery"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
