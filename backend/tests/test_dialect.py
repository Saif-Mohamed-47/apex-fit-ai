"""The coach speaks Egyptian Arabic, and a فصحى reply does not reach the user."""
import pytest

from app.ai import reply_audit
from app.ai.context_builder import build_system_instructions
from app.ai_chat import keep_it_egyptian, RETRY_INSTRUCTION


def test_the_prompt_shows_the_dialect_instead_of_describing_it():
    prompt = build_system_instructions(language="ar")
    assert "DIALECT" in prompt
    # The three shapes the model actually produced are named as wrong.
    assert "عشان لازم تبدأ من الأول" in prompt
    assert "وأنا مشغّل معاك" in prompt
    assert "شبه أسوأ" in prompt
    assert prompt.count("غلط:") >= 4 and prompt.count("صح:") >= 4


def test_clear_fusha_is_caught_and_the_mixed_shape_is_known_to_slip_through():
    """The audit catches فصحى, not a dialect word welded onto a فصحى sentence.

    «عشان لازم تبدأ من الأول» reads as Egyptian to the detector because عشان is
    an Egyptian marker. That sentence is why the prompt shows the shape as wrong
    instead of describing it: the retry cannot be relied on for it.
    """
    assert reply_audit.dialect_report("يجب أن تتناول كمية كافية من البروتين.")["verdict"] == "fusha"
    assert reply_audit.dialect_report("عشان لازم تبدأ من الأول.")["verdict"] != "fusha"


def test_a_good_egyptian_reply_is_left_alone():
    class NeverCalled:
        calls = 0

        async def generate_response(self, messages):
            NeverCalled.calls += 1
            return "ماكانش المفروض"

    reply = "خد بروتينك، متسيبهوش. فاضلك ٤٠ جرام النهاردة."
    result = pytest.importorskip("asyncio").run(
        keep_it_egyptian(reply, [{"role": "user", "content": "ايه الاخبار"}], NeverCalled())
    )
    assert result == reply
    assert NeverCalled.calls == 0


def test_a_fusha_reply_is_asked_again_once():
    class TwiceProvider:
        def __init__(self):
            self.messages = []

        async def generate_response(self, messages):
            self.messages.append(messages)
            return "خد بروتينك، متسيبهوش."

    provider = TwiceProvider()
    result = pytest.importorskip("asyncio").run(
        keep_it_egyptian("يجب أن تتناول البروتين.", [{"role": "user", "content": "ايه الاخبار"}], provider)
    )
    assert result == "خد بروتينك، متسيبهوش."
    assert len(provider.messages) == 1, "only the retry goes through the provider"
    assert provider.messages[0][-1]["content"] == RETRY_INSTRUCTION


def test_a_retry_that_is_still_fusha_keeps_the_first_answer():
    class StillFusha:
        async def generate_response(self, messages):
            return "عليك أن تأكل البروتين."

    result = pytest.importorskip("asyncio").run(
        keep_it_egyptian("يجب أن تتناول البروتين.", [{"role": "user", "content": "ايه الاخبار"}], StillFusha())
    )
    assert result == "يجب أن تتناول البروتين."


def test_the_prompt_names_the_spelling_and_the_spacing_shapes():
    prompt = build_system_instructions(language="ar")
    assert "رابح الجيم" in prompt, "the misspelling the model produced is named as wrong"
    assert "تمرين دفع ، صدر وكتف" in prompt
    assert "تمرين دفع، صدر وكتف" in prompt
    assert "مفيش مسافة قبل أي علامة ترقيم" in prompt


def test_a_space_before_a_comma_or_a_stop_is_a_defect():
    assert reply_audit.spacing_defects("تمرين دفع ، صدر وكتف.") == [" ،"]
    assert reply_audit.spacing_defects("ولا سيت متسجل .") == [" ."]
    assert reply_audit.spacing_defects("خد بروتينك، متسيبهوش. فاضلك ٤٠ جرام.") == []
    assert reply_audit.spacing_defects("") == []
    assert reply_audit.spacing_defects(None) == []


def test_a_reply_with_bad_punctuation_spacing_is_asked_again_once():
    class FixesIt:
        def __init__(self):
            self.calls = 0

        async def generate_response(self, messages):
            self.calls += 1
            return "تمرين دفع، صدر وكتف. ولا سيت متسجل."

    provider = FixesIt()
    result = pytest.importorskip("asyncio").run(
        keep_it_egyptian("تمرين دفع ، صدر وكتف. ولا سيت متسجل .", [{"role": "user", "content": "ايه النهاردة"}], provider)
    )
    assert result == "تمرين دفع، صدر وكتف. ولا سيت متسجل."
    assert provider.calls == 1


def test_a_retry_that_still_has_the_spacing_keeps_the_first_answer():
    class NoFix:
        async def generate_response(self, messages):
            return "تمرين دفع ، صدر وكتف."

    result = pytest.importorskip("asyncio").run(
        keep_it_egyptian("تمرين سحب ، ظهر.", [{"role": "user", "content": "ايه النهاردة"}], NoFix())
    )
    assert result == "تمرين سحب ، ظهر."


def test_the_punctuation_tidy_only_moves_the_space():
    assert reply_audit.normalize_punctuation_spacing("تمرين دفع ، صدر وكتف .") == "تمرين دفع، صدر وكتف."
    assert reply_audit.normalize_punctuation_spacing("خد بروتينك، متسيبهوش.") == "خد بروتينك، متسيبهوش."
    assert reply_audit.normalize_punctuation_spacing("") == ""
