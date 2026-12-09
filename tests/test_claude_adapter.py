from types import SimpleNamespace as NS

import pytest

from career_agent.claude_llm import extract_text


def test_skips_thinking_block():
    resp = NS(content=[NS(type="thinking", thinking="hmm"), NS(type="text", text=' {"final": "x"} ')])
    assert extract_text(resp) == '{"final": "x"}'


def test_joins_multiple_text_blocks():
    assert extract_text(NS(content=[NS(type="text", text="a"), NS(type="text", text="b")])) == "a\nb"


def test_no_text_block_gives_clear_error():
    with pytest.raises(RuntimeError, match="no text block"):
        extract_text(NS(content=[NS(type="thinking", thinking="hmm")], stop_reason="max_tokens"))


def test_empty_search_result_gets_stop_hint_but_real_results_do_not():
    from career_agent.claude_llm import render
    assert "NOT_ENOUGH_INFO" in render({"role": "tool", "name": "search_wiki", "content": "[]"})
    assert "NOT_ENOUGH_INFO" not in render({"role": "tool", "name": "search_wiki", "content": '[{"id": "n01"}]'})
    assert render({"role": "user", "content": "task"}) == "task"


def test_system_prompt_tells_model_to_stop_after_empty_searches():
    from career_agent.claude_llm import SYSTEM
    assert "ONE different query" in SYSTEM and "exactly that word" in SYSTEM
