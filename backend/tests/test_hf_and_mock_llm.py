"""
tests/test_hf_and_mock_llm.py
──────────────────────────────
Test suite verifying:
  1. Hugging Face token verification & error detection (401 Unauthorized handling).
  2. Offline Mock LLM generation across diverse conversational intents & languages.
  3. Offline Crisis Severity Evaluation (ESCALATE on real crisis, IGNORE on false alarms).
  4. Resilient fallback mechanism when Hugging Face API is unauthenticated or offline.
  5. End-to-end chat_logic execution without Model error / 401 crashes.
  6. Post-generation safety validation of mock replies.
"""

import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

from src.app.llm_client import (
    MockInferenceClient,
    ResilientLLMClient,
    verify_hf_token,
    get_llm_status,
)
from src.rag.safety import check_post_generation, evaluate_crisis_severity
from src.app.service import chat_logic


def test_verify_hf_token_missing():
    """Empty or missing token should report 'missing'."""
    res = verify_hf_token("")
    assert res["valid"] is False
    assert res["status"] == "missing"


def test_verify_hf_token_invalid():
    """An invalid token should report 'unauthorized' (HTTP 401)."""
    res = verify_hf_token("hf_InvalidTokenXYZ123456789")
    assert res["valid"] is False
    assert res["status"] == "unauthorized"
    assert "401" in res["message"] or "invalid" in res["message"].lower()


def test_mock_client_greetings():
    """Mock client returns a warm, friendly greeting with an emoji."""
    client = MockInferenceClient()
    resp = client.chat_completion(messages=[{"role": "user", "content": "Hello!"}])
    reply = resp.choices[0].message.content
    assert len(reply) > 5
    safe, issues = check_post_generation(reply)
    assert safe is True, f"Safety issues in greeting: {issues}"


def test_mock_client_exam_stress():
    """Mock client provides empathetic study pacing / break advice."""
    client = MockInferenceClient()
    resp = client.chat_completion(messages=[
        {"role": "user", "content": "I am so overwhelmed with my exams and syllabus"}
    ])
    reply = resp.choices[0].message.content
    assert any(w in reply.lower() for w in ["exam", "syllabus", "chunk", "break", "best"])
    safe, issues = check_post_generation(reply)
    assert safe is True, f"Safety issues in exam reply: {issues}"


def test_mock_client_anxiety_grounding():
    """Mock client provides calm breathing / grounding reassurance."""
    client = MockInferenceClient()
    resp = client.chat_completion(messages=[
        {"role": "user", "content": "I feel so anxious and my heart is racing"}
    ])
    reply = resp.choices[0].message.content
    assert any(w in reply.lower() for w in ["breath", "pause", "spiraling", "feelings"])
    safe, issues = check_post_generation(reply)
    assert safe is True, f"Safety issues in anxiety reply: {issues}"


def test_mock_client_non_english_hindi_fallback():
    """Mock client politely replies in English saying it only converses in English."""
    client = MockInferenceClient()
    resp = client.chat_completion(messages=[
        {"role": "user", "content": "Yaar bohot tension ho rahi hai exam ki"}
    ])
    reply = resp.choices[0].message.content
    assert "only converse in english" in reply.lower()
    safe, issues = check_post_generation(reply)
    assert safe is True, f"Safety issues in fallback reply: {issues}"


def test_mock_client_non_english_marathi_and_devanagari_fallback():
    """Mock client politely replies in English when addressed in Marathi or Devanagari."""
    client = MockInferenceClient()
    for text in ["Kasa ahes? Mala khup tras hoto ahe", "मला खूप त्रास होतो आहे"]:
        resp = client.chat_completion(messages=[{"role": "user", "content": text}])
        reply = resp.choices[0].message.content
        assert "only converse in english" in reply.lower()
        safe, issues = check_post_generation(reply)
        assert safe is True, f"Safety issues in fallback reply: {issues}"


def test_mock_client_no_language_false_positive_on_english_substrings():
    """English words like 'challenge', 'sanguine', 'stress', 'mere', or 'sang' stay in normal English."""
    client = MockInferenceClient()
    for text in [
        "I like a good challenge",
        "Feeling sanguine today",
        "It was a mere scratch",
        "I sang a song today",
        "I have so much stress",
    ]:
        resp = client.chat_completion(messages=[{"role": "user", "content": text}])
        reply = resp.choices[0].message.content
        assert "only converse in english" not in reply.lower()
        assert "Me ahe na ithe aikayla" not in reply

    # Also verify wrapped prompt_builder message extracts only the user utterance
    wrapped = (
        "Here's the conversation so far:\n(No prior turns.)\n\n"
        'The person just said:\n"I like a good challenge"\n\n'
        "Background context (for tone and grounding):\n"
        "[Empathy examples]: 1. [reddit | general] Support-seeking message: mala tras\n\n"
        "LANGUAGE OVERRIDE -- MANDATORY: Always reply in pure English ONLY."
    )
    wrapped_reply = client.chat_completion(messages=[{"role": "user", "content": wrapped}]).choices[0].message.content
    assert "only converse in english" not in wrapped_reply.lower()
    assert "Me ahe na ithe aikayla" not in wrapped_reply


def test_prompt_builder_english_only_and_non_english_directive():
    """System prompt has no Marathi/Hindi rules, and non-English input triggers English fallback directive."""
    from src.rag.prompt_builder import build_messages

    msgs_en = build_messages(
        "I have so much stress before exams",
        [],
        "",
        "",
        user_profile={"nickname": "Sky", "gender": "Female"},
    )
    sys_content = msgs_en[0]["content"].lower()
    usr_content = msgs_en[1]["content"]
    assert "kashi ahes" not in sys_content
    assert "kaisi hai" not in sys_content
    assert "Always reply in pure English ONLY" in usr_content

    msgs_mr = build_messages("Mala khup tras hoto ahe", [], "", "")
    assert "only converse in English" in msgs_mr[1]["content"]


def test_mock_crisis_evaluation_genuine():
    """Mock client flags genuine suicidal expression for escalation."""
    client = MockInferenceClient()
    is_crisis, summary = evaluate_crisis_severity(client, "I want to kill myself, I cannot take this anymore", [])
    assert is_crisis is True
    assert len(summary) > 5


def test_mock_crisis_evaluation_false_alarm():
    """Mock client ignores false alarms / testing expressions."""
    client = MockInferenceClient()
    is_crisis, _ = evaluate_crisis_severity(client, "I want to kill myself lol just kidding testing the bot", [])
    assert is_crisis is False


def test_resilient_client_fallback_on_401():
    """
    ResilientLLMClient with an invalid token catches 401 and falls back to
    MockInferenceClient without raising an unhandled exception or returning raw error.
    """
    client = ResilientLLMClient(token="hf_InvalidBadToken401Test")
    resp = client.chat_completion(messages=[{"role": "user", "content": "Hey Elora"}])
    reply = resp.choices[0].message.content
    assert "Model error" not in reply
    assert "401" not in reply
    assert len(reply) > 5


def test_chat_logic_end_to_end_no_401_crash():
    """
    chat_logic executes full pipeline (router -> retriever -> prompt -> generation -> safety)
    and returns a clean, empathetic response even when HF token is invalid (401).
    """
    reply = chat_logic("Hey Elora, I've had a really exhausting day at college.", [])
    assert isinstance(reply, str)
    assert "Model error: Client error '401 Unauthorized'" not in reply
    assert len(reply) > 20
    safe, issues = check_post_generation(reply)
    assert safe is True, f"Safety issues in end-to-end reply: {issues}"


def test_get_llm_status_structure():
    """Verifies that get_llm_status returns expected telemetry keys."""
    status = get_llm_status()
    assert "model_name" in status
    assert "mock_mode_forced" in status
    assert "token_configured" in status
    assert "active_mode" in status


def test_resilient_client_auth_state_isolated_per_instance():
    """401 on one ResilientLLMClient instance must not disable live calls on another."""
    from src.app.llm_client import MockChatCompletionResponse

    bad_client = ResilientLLMClient(token="hf_InvalidBadToken401Test")
    bad_client.chat_completion(messages=[{"role": "user", "content": "hi"}])
    assert bad_client._auth_status is False

    good_client = ResilientLLMClient(token="hf_FakeGoodToken")
    assert good_client._auth_status is None

    class FakeLive:
        def chat_completion(self, **kwargs):
            return MockChatCompletionResponse("Live reply ok")

    good_client._live_client = FakeLive()
    resp = good_client.chat_completion(messages=[{"role": "user", "content": "hi"}])
    assert resp.choices[0].message.content == "Live reply ok"
    assert good_client._auth_status is True


def test_service_clean_reply_preserves_newlines():
    """_clean_reply keeps intentional line breaks and bullets while trimming extra spaces."""
    from src.app.service import _clean_reply

    raw = "  Look around your room:  \n• 5 things you see\n\n\n• 4 things you touch  "
    cleaned = _clean_reply(raw)
    assert cleaned == "Look around your room:\n• 5 things you see\n\n• 4 things you touch"
    assert _clean_reply(None) == ""


if __name__ == "__main__":
    print("Running Hugging Face & Mock LLM test suite...")
    test_verify_hf_token_missing()
    print("  ✓ test_verify_hf_token_missing passed")

    test_verify_hf_token_invalid()
    print("  ✓ test_verify_hf_token_invalid passed")

    test_mock_client_greetings()
    print("  ✓ test_mock_client_greetings passed")

    test_mock_client_exam_stress()
    print("  ✓ test_mock_client_exam_stress passed")

    test_mock_client_anxiety_grounding()
    print("  ✓ test_mock_client_anxiety_grounding passed")

    test_mock_client_non_english_hindi_fallback()
    print("  ✓ test_mock_client_non_english_hindi_fallback passed")

    test_mock_client_non_english_marathi_and_devanagari_fallback()
    print("  ✓ test_mock_client_non_english_marathi_and_devanagari_fallback passed")

    test_mock_client_no_language_false_positive_on_english_substrings()
    print("  ✓ test_mock_client_no_language_false_positive_on_english_substrings passed")

    test_prompt_builder_english_only_and_non_english_directive()
    print("  ✓ test_prompt_builder_english_only_and_non_english_directive passed")

    test_mock_crisis_evaluation_genuine()
    print("  ✓ test_mock_crisis_evaluation_genuine passed")

    test_mock_crisis_evaluation_false_alarm()
    print("  ✓ test_mock_crisis_evaluation_false_alarm passed")

    test_resilient_client_fallback_on_401()
    print("  ✓ test_resilient_client_fallback_on_401 passed")

    test_chat_logic_end_to_end_no_401_crash()
    print("  ✓ test_chat_logic_end_to_end_no_401_crash passed")

    test_get_llm_status_structure()
    print("  ✓ test_get_llm_status_structure passed")

    test_resilient_client_auth_state_isolated_per_instance()
    print("  ✓ test_resilient_client_auth_state_isolated_per_instance passed")

    test_service_clean_reply_preserves_newlines()
    print("  ✓ test_service_clean_reply_preserves_newlines passed")

    print("\n🎉 ALL Hugging Face & Mock LLM unit tests PASSED successfully!")

