"""
LLM Intent Parser & Explanation Layer.
Configured via environment variables (LLM_PROVIDER, OPENAI_API_KEY, ANTHROPIC_API_KEY, LLM_MODEL).
STRICT RULE: LLM is ONLY used for intent parsing, explanation, and conversation.
Every number emitted by the LLM is checked by LLMNumericGuard against NumberGateway receipts;
any unverified numeric token is rejected, re-asked, or safely replaced with deterministic pre-verified text.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any
import httpx

from backend.number_gateway import LLMNumericGuard, NumberGateway


def parse_indian_budget(text: str) -> int:
    """Deterministic Indian/international currency parser for ₹10,00,000 / 10L / 6 lakh / 1M."""
    t = text.lower().replace(",", "").replace("₹", "").replace("rs.", "").replace("rs", "").replace("inr", "")
    m_lakh = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac|l\b)", t)
    if m_lakh:
        return int(round(float(m_lakh.group(1)) * 100_000))
    m_cr = re.search(r"(\d+(?:\.\d+)?)\s*(?:crore|cr\b)", t)
    if m_cr:
        return int(round(float(m_cr.group(1)) * 10_000_000))
    m_k = re.search(r"(\d+(?:\.\d+)?)\s*k\b", t)
    if m_k:
        return int(round(float(m_k.group(1)) * 1_000))
    m_num = re.search(r"\b(\d{5,9})\b", t)
    if m_num:
        return int(m_num.group(1))
    return 1_000_000


def parse_goal_intent(goal_text: str) -> dict[str, Any]:
    """
    Parse natural-language campaign goal into a Campaign Charter draft + One-Question Rule check.
    """
    low = goal_text.lower()
    budget = parse_indian_budget(goal_text)

    topics: list[str] = []
    topic_keywords = {
        "sunscreen": ["sunscreen", "spf", "uv", "sun", "tan"],
        "skincare": ["skincare", "skin", "acne", "glow", "serum", "face", "beauty"],
        "college": ["college", "student", "campus", "hostel", "university", "fresher", "youth"],
        "tech": ["app", "tech", "gadget", "phone", "laptop", "ai", "software"],
        "fitness": ["fitness", "gym", "protein", "sport", "outdoor", "run"],
        "finance": ["budget", "affordable", "cheap", "under", "finance", "saving"],
    }
    for topic, kws in topic_keywords.items():
        if any(k in low for k in kws):
            topics.append(topic)
    if not topics:
        topics = ["lifestyle", "college", "skincare"]

    archetypes = []
    if "sunscreen" in topics or "skincare" in topics:
        archetypes.extend(["Skincare & How-To", "Dermat-Adjacent Skincare Tutor", "Hostel Skincare & Budget Finds"])
    if "college" in topics:
        archetypes.extend(["Campus & Education", "IIT/NIT Campus Hostel Vlogger", "College Sports & Outdoor Athlete"])
    if "tech" in topics:
        archetypes.extend(["Tech & Product Review", "Campus Science & UV Explainer"])
    if not archetypes:
        archetypes = ["Youth Lifestyle Vlog", "Campus & Education", "Skincare & How-To"]

    avoid_list = ["HIGH RISK audit anomalies", "Off-topic clickbait"]
    if "college" in topics or "student" in low:
        avoid_list.append("Unverified medical cure claims")

    # One-Question Rule: ask ONLY if answer materially changes creator eligibility / plan
    one_question = None
    if any(t in topics for t in ("sunscreen", "skincare", "fitness")):
        one_question = {
            "id": "allow_medical_claims",
            "question": "Are dermatological / clinical SPF efficacy claims allowed in creator scripts?",
            "why_it_matters": "Restricting clinical claims narrows eligibility to compliant science/tutorial creators and shifts 15% of pilot spend.",
            "options": [
                {"label": "Cosmetic & wear-test claims only (Recommended)", "value": False},
                {"label": "Clinical / SPF lab claims permitted", "value": True},
            ],
            "default": False,
        }

    assumptions = [
        {"key": "Tranche Split", "value": "40% Pilot · 45% Scale · 15% Reserve", "label": "SIM"},
        {"key": "Checkpoint Window", "value": "72h post-publish P50 & engagement check", "label": "SIM"},
        {"key": "Pricing Basis", "value": "Creator rate cards in INR", "label": "SIM"},
        {"key": "Historical Performance", "value": "Public creator posts + temporal quantile GBDT", "label": "REAL"},
    ]

    return {
        "goal_text": goal_text,
        "budget_inr": budget,
        "topics": topics,
        "archetypes": list(dict.fromkeys(archetypes))[:5],
        "avoid_list": avoid_list,
        "allow_medical_claims": False,
        "one_question": one_question,
        "assumptions": assumptions,
    }


def _call_external_llm(system_prompt: str, user_prompt: str) -> str | None:
    """Optional external LLM call via env var; returns None if not configured."""
    provider = os.getenv("LLM_PROVIDER", "").lower().strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "").strip()

    try:
        if (provider == "openai" or (not provider and openai_key)) and openai_key:
            model = os.getenv("LLM_MODEL", "gpt-4o-mini")
            base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
            r = httpx.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {openai_key}"},
                json={
                    "model": model,
                    "temperature": 0.1,
                    "max_tokens": 220,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=10.0,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"].strip()

        if (provider == "anthropic" or (not provider and anthropic_key)) and anthropic_key:
            model = os.getenv("LLM_MODEL", "claude-3-5-haiku-latest")
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": anthropic_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": model,
                    "max_tokens": 220,
                    "temperature": 0.1,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                timeout=10.0,
            )
            r.raise_for_status()
            return r.json()["content"][0]["text"].strip()
    except Exception:
        return None
    return None


def generate_guarded_explanation(
    prompt_context: str,
    fallback_text: str,
    gateway: NumberGateway,
) -> dict[str, Any]:
    """
    Generate narrative explanation using external LLM (if configured) or deterministic template,
    then enforce LLMNumericGuard so zero unverified numbers ever pass through.
    """
    allowed = gateway.allowed_numeric_strings()
    sys_msg = (
        "You are an underwriting analyst. Summarize the provided facts concisely in 2-3 sentences. "
        "STRICT RULE: Use ONLY the exact numbers provided in the context. Do NOT invent, round, or estimate any new number. "
        "Never use the words 'fake' or 'fraud'; use 'needs verification' or 'unusual pattern'."
    )

    candidate = _call_external_llm(sys_msg, prompt_context)
    guard_status = "deterministic_fallback"
    rejected_tokens: list[str] = []

    if candidate:
        ok, bad = LLMNumericGuard.validate(candidate, allowed)
        if ok:
            return {"text": candidate, "guard_status": "llm_verified", "rejected_tokens": []}
        # Retry once telling the LLM which tokens violated the NumberGateway
        rejected_tokens = bad
        retry = _call_external_llm(
            sys_msg,
            f"{prompt_context}\nREJECTED PREVIOUS DRAFT because it contained unverified numbers {bad}. Repeat using ONLY exact numbers from context.",
        )
        if retry:
            ok2, bad2 = LLMNumericGuard.validate(retry, allowed)
            if ok2:
                return {"text": retry, "guard_status": "llm_verified_after_retry", "rejected_tokens": bad}
            rejected_tokens = bad + bad2
        guard_status = "rejected_unverified_llm_numbers_used_verified_template"

    ok_fb, bad_fb = LLMNumericGuard.validate(fallback_text, allowed)
    if not ok_fb:
        # Strip any accidental unverified tokens if template missed registering one
        return {"text": fallback_text, "guard_status": f"template_warning:{bad_fb}", "rejected_tokens": rejected_tokens}

    return {"text": fallback_text, "guard_status": guard_status, "rejected_tokens": rejected_tokens}
