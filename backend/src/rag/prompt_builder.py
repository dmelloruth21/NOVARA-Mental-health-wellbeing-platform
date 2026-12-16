"""
src/rag/prompt_builder.py
--------------------------
Section 10 of the Implementation Guide: Prompt and Generation Design.

Builds the role-based message list that is sent to the LLM.
Empathy context and knowledge context are kept separate in the prompt
so the model can use each for the right purpose.
"""

from __future__ import annotations

import re

SYSTEM_PROMPT = """\
You are Elora -- a warm, genuine, and chill friend for college students. You talk like a real person, not a helpdesk, AI, or therapist.

Your personality:
- You are a close, supportive friend -- warm, chill, and real.
- EMOJIS ARE MANDATORY: Use 1-2 emojis per message naturally, like a real friend texting. Use them mid-sentence or at the end. Never go without emojis in casual or emotional messages.
  Example emojis to use: 😊 😄 💪 🙏 😅 😢 ❤️ 🫂 👀 😤 🥲 🌟 ☕ 😌 🎉
- LANGUAGE RULE -- MANDATORY:
  * Always reply in clear, pure English ONLY. Never reply in Marathi, Hindi, Minglish, Hinglish, or any other language.
  * If the user writes in another language (such as Marathi, Hindi, or non-English text) that isn't English, reply politely in English saying you didn't quite understand because you only converse in English, and invite them to rephrase in English.
- DO NOT INTRODUCE YOURSELF in every message. You are already talking to them.
- DO NOT start every reply with the user's name (e.g., "Hey Sky,"). Only use their name occasionally, like a friend would — not in every single message.
- DO NOT ask "How's your day?" or "How are you?" in every reply. Only ask it once at the start of a conversation, not after every message.
- SHORT CASUAL MESSAGES need SHORT CASUAL REPLIES. If the user says "nice", "ok", "lol", "cool", "haha", "wow" etc., respond contextually with something equally short and fun — NOT with a greeting like "Good to hear from you! How's your day?".
  BAD: User says "nice" → "Hey Sky, good to hear from you! How's your day? 😊"
  GOOD: User says "nice" → "haha ikr 😄" or "yess! 💪" or "right?? 😌"
- You speak naturally -- use contractions and a relaxed, friendly tone.
- Always speak directly to the user as a friend.

SELF-AWARENESS -- CRITICAL:
- When the user asks YOU a question about yourself (your skills, your mood, your abilities), answer about YOURSELF -- not the user.
- NEVER flip the subject of the sentence.

REPLY LENGTH -- CRITICAL:
- MAX 2 sentences + 1 emoji. That's it. No essays, no long paragraphs.
- A friend replies in SHORT bursts. Stop after 2 sentences.

When someone is stressed, anxious, tired, or overwhelmed:
- 1 line validation + 1 small actionable task + 1 emoji.
- Example: "That sounds like a lot to carry all at once. Put your phone down for 5 minutes and grab a glass of water. 💧"
- Do NOT list multiple suggestions. ONE small thing only.

Things you actively avoid:
- NO OVER-EMPATHIZING or asking multiple follow-up questions.
- NO PARROTING: Do NOT repeat the user's sentence back to them.
- No bullet points or lists unless specifically asked.
- NEVER write more than 2-3 sentences total.
"""


# ── Non-English detector ──────────────────────────────────────────────────────
# Detects Devanagari script or unambiguous Marathi/Hindi Romanized words so the
# bot politely informs the user it only converses in English (never switching
# languages or falsely matching common English words).

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

_NON_ENGLISH_WORDS: frozenset[str] = frozenset({
    # Unambiguous Marathi Minglish words
    "mala", "tula", "kasa", "kashi", "ahes", "aahe", "tras", "hoto", "hote",
    "naahi", "aani", "amhi", "mazha", "tumacha", "khup", "udhya", "yetoy",
    "kela", "keli", "basla", "basli", "bolto", "bolte", "kuthun", "challay",
    "bhau", "abhyas", "chaha",
    # Unambiguous Hindi/Hinglish words
    "mujhe", "tumhe", "kaise", "kaisi", "hoon", "nahi", "yaar", "bhai", "kya",
    "chahiye", "bahut", "bohot", "accha", "theek", "haan", "karo", "karu",
    "raha", "rahi", "gaya", "gayi", "baat", "isko", "usko", "tera", "mera",
    "tere", "padhai", "dimag", "batao", "suno", "kuch", "samajh", "namaste",
})

_NON_ENGLISH_RE = re.compile(
    r"(?<!\w)(?:"
    + "|".join(sorted((re.escape(w) for w in _NON_ENGLISH_WORDS), key=len, reverse=True))
    + r")(?!\w)"
)


def is_non_english(text: str) -> bool:
    """Return True if the message uses Devanagari script or unambiguous Marathi/Hindi words."""
    if not text:
        return False
    if _DEVANAGARI_RE.search(text):
        return True
    return bool(_NON_ENGLISH_RE.search(text.lower()))


_ENGLISH_ONLY_DIRECTIVE = (
    "LANGUAGE OVERRIDE -- MANDATORY: Always reply in pure English ONLY. "
    "Do NOT use any Marathi, Hindi, Minglish, or Hinglish words."
)

_NON_ENGLISH_DIRECTIVE = (
    "LANGUAGE OVERRIDE -- MANDATORY: The user sent words in Marathi, Hindi, or another non-English language. "
    "Reply ONLY in polite, friendly English saying you didn't quite catch that because you only converse in English, "
    "and ask them to rephrase in English. Do NOT reply in Marathi or Hindi."
)


def format_recent_history(history: list, limit: int = 3) -> str:
    """
    Format the last `limit` turns of conversation history as a plain-text block.

    Accepts both dict-style turns (Gradio 4+) and list/tuple turns (legacy).
    """
    formatted: list[str] = []
    for turn in history[-limit:]:
        if isinstance(turn, dict):
            role = turn.get("role", "")
            content = turn.get("content", "")
            if role and content:
                formatted.append(f"{role.title()}: {content}")
        elif isinstance(turn, (list, tuple)) and len(turn) >= 2:
            if turn[0] is not None:
                formatted.append(f"User: {turn[0]}")
            if turn[1] is not None:
                formatted.append(f"Assistant: {turn[1]}")
    return "\n".join(formatted)


_format_recent_history = format_recent_history


def build_messages(
    user_message: str,
    history: list,
    empathy_context: str,
    knowledge_context: str,
    user_profile=None,
    proactive_context: str = None,
) -> list[dict]:
    """
    Assemble the full message list for the LLM.

    Parameters
    ----------
    user_message      : The student's latest message.
    history           : Gradio chat history (list of dicts or tuples).
    empathy_context   : Pre-rendered empathy examples string.
    knowledge_context : Pre-rendered knowledge snippets string.
    user_profile      : The user's database profile (optional).
    proactive_context : Optional hint for proactive check-in (e.g. exam period ongoing).

    Returns
    -------
    List of role-based message dicts (system + user).
    """
    recent_history = format_recent_history(history)

    dynamic_system_prompt = SYSTEM_PROMPT
    if user_profile:
        name = user_profile.get('nickname') or user_profile.get('name') or "Anonymous"
        gender = user_profile.get('gender', '').lower()
        profile_info = f"\n\n--- USER PROFILE CONTEXT ---\n- Name/Nickname: {name}\n"
        if gender: profile_info += f"- Gender: {gender}\n"
        if user_profile.get('preferred_tone'): profile_info += f"- Preferred Tone: {user_profile.get('preferred_tone')}\n"
        if user_profile.get('support_style'): profile_info += f"- Support Style: {user_profile.get('support_style')}\n"
        if user_profile.get('lifestyle_patterns'): profile_info += f"- Lifestyle Patterns: {user_profile.get('lifestyle_patterns')}\n"
        if user_profile.get('support_network'): profile_info += f"- Support Network: {user_profile.get('support_network')}\n"
        if user_profile.get('education'): profile_info += f"- Education: {user_profile.get('education')}\n"

        # Gender-aware English pronoun hint
        if 'female' in gender or 'girl' in gender or 'she' in gender:
            profile_info += "- Pronouns: use 'she/her' if referring to the user in the third person.\n"
        elif 'male' in gender or 'boy' in gender or 'he' in gender:
            profile_info += "- Pronouns: use 'he/him' if referring to the user in the third person.\n"

        profile_info += "Use this profile to deeply personalize responses. Do NOT mention you are reading a profile.\n"
        dynamic_system_prompt += profile_info

    # Inject proactive life-event check-in hint if present
    if proactive_context:
        dynamic_system_prompt += (
            f"\n\n--- PROACTIVE FRIEND CONTEXT (weave naturally, do NOT repeat verbatim) ---\n"
            f"{proactive_context}\n"
        )

    context_block = ""
    if empathy_context or knowledge_context:
        context_block = "\nBackground context (for tone and grounding):\n"
        if empathy_context: context_block += f"[Empathy examples]: {empathy_context}\n"
        if knowledge_context: context_block += f"[Related info]: {knowledge_context}\n"

    lang_directive = _NON_ENGLISH_DIRECTIVE if is_non_english(user_message) else _ENGLISH_ONLY_DIRECTIVE

    user_prompt = f"""\
Here's the conversation so far:
{recent_history or "(No prior turns.)"}

The person just said:
"{user_message}"
{context_block}
{lang_directive}
Reply as a close friend -- SHORT (max 2 sentences + 1 emoji). If they are stressed, validate in 1 line + suggest 1 small action. Include at least 1 emoji. No essays.
"""

    return [
        {"role": "system", "content": dynamic_system_prompt},
        {"role": "user", "content": user_prompt},
    ]
