#!/usr/bin/env python3
"""
Test script for chat guardrail multi-turn behavior.

Validates that:
1. Messages with clinical keywords are allowed
2. Follow-up messages without keywords are allowed if prior context is clinical
3. Non-clinical messages in new sessions are refused
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.chat import ChatService
from app.models import ChatTurn


class MockSettings:
    """Mock settings for testing."""
    rag_top_k = 5
    chat_history_turns = 6
    temperature_chat = 0.2


class MockRAGService:
    """Mock RAG service for testing."""
    pass


class MockLLMService:
    """Mock LLM service for testing."""
    pass


def test_guardrail_logic():
    """Test the chat guardrail logic."""
    print("=" * 70)
    print("  Chat Guardrail Multi-Turn Test")
    print("=" * 70)
    print()

    # Create chat service with mocks
    settings = MockSettings()
    rag = MockRAGService()
    llm = MockLLMService()
    chat_service = ChatService(settings=settings, rag_service=rag, llm_service=llm)

    all_passed = True

    # Test 1: Message with clinical keywords should be allowed
    print("Test 1: Message with clinical keywords")
    message1 = "What symptoms trigger urgent lung cancer referral?"
    result1 = chat_service._is_clinical_query_with_context(message1, "test-session-1")
    if result1:
        print("  ✅ PASS - Clinical message allowed")
    else:
        print("  ❌ FAIL - Clinical message was refused")
        all_passed = False
    print()

    # Test 2: Non-clinical message in new session should be refused
    print("Test 2: Non-clinical message in new session")
    message2 = "What is the weather today?"
    result2 = chat_service._is_clinical_query_with_context(message2, "test-session-2")
    if not result2:
        print("  ✅ PASS - Non-clinical message refused")
    else:
        print("  ❌ FAIL - Non-clinical message was allowed")
        all_passed = False
    print()

    # Test 3: Follow-up without keywords but with prior clinical context
    print("Test 3: Follow-up question without clinical keywords")
    session_id = "test-session-3"

    # Simulate prior clinical conversation
    chat_service._history[session_id] = [
        ChatTurn(role="user", content="What are the criteria for lung cancer referral?"),
        ChatTurn(role="assistant", content="According to NG12, urgent referral should be offered..."),
    ]

    follow_up = "What about if the patient is under 40?"
    result3 = chat_service._is_clinical_query_with_context(follow_up, session_id)

    if result3:
        print("  ✅ PASS - Follow-up question allowed with clinical context")
    else:
        print("  ❌ FAIL - Follow-up question was refused despite clinical context")
        all_passed = False
    print()

    # Test 4: Truly contextual follow-up in new session should be refused
    print("Test 4: Contextual follow-up in new session (no context)")
    contextual_followup = "What about under 40?"  # No clinical keywords
    result4 = chat_service._is_clinical_query_with_context(contextual_followup, "test-session-4")
    if not result4:
        print("  ✅ PASS - Contextual follow-up refused without clinical context")
    else:
        print("  ❌ FAIL - Contextual follow-up allowed without clinical context")
        all_passed = False
    print()

    # Test 5: Another follow-up example from spec
    print("Test 5: Another follow-up from spec")
    session_id5 = "test-session-5"
    chat_service._history[session_id5] = [
        ChatTurn(role="user", content="What does NG12 say about dyspepsia?"),
        ChatTurn(role="assistant", content="NG12 recommends urgent investigation for..."),
    ]

    follow_up5 = "Can you quote the part about duration thresholds?"
    result5 = chat_service._is_clinical_query_with_context(follow_up5, session_id5)

    if result5:
        print("  ✅ PASS - Spec example follow-up allowed")
    else:
        print("  ❌ FAIL - Spec example follow-up was refused")
        all_passed = False
    print()

    # Test 6: Edge case - transition from clinical to non-clinical
    print("Test 6: Non-clinical question after clinical context")
    session_id6 = "test-session-6"
    chat_service._history[session_id6] = [
        ChatTurn(role="user", content="What are lung cancer symptoms?"),
        ChatTurn(role="assistant", content="Common symptoms include..."),
    ]

    non_clinical_after = "What is the capital of France?"
    result6 = chat_service._is_clinical_query_with_context(non_clinical_after, session_id6)

    # This should be ALLOWED because session has clinical context
    # The LLM will handle refusing if the question is truly unrelated
    if result6:
        print("  ✅ PASS - Non-clinical question allowed (LLM will handle refusal)")
        print("     Note: This is correct behavior - guardrail allows, LLM refuses")
    else:
        print("  ❌ FAIL - Non-clinical question refused at guardrail level")
        all_passed = False
    print()

    # Summary
    print("=" * 70)
    print("  Summary")
    print("=" * 70)
    print()

    if all_passed:
        print("✅ ALL TESTS PASSED")
        print()
        print("The chat guardrail correctly:")
        print("  • Allows messages with clinical keywords")
        print("  • Allows follow-up questions when session has clinical context")
        print("  • Refuses non-clinical messages in new sessions")
        print("  • Delegates final refusal to LLM for edge cases")
        print()
        return 0
    else:
        print("❌ SOME TESTS FAILED")
        print()
        print("Please review the implementation.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(test_guardrail_logic())
