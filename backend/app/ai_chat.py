import json
import logging
import asyncio
from sqlalchemy.orm import Session
from typing import Optional, List, Any, AsyncGenerator
from . import models, nutrition, workout
from . import user_level
from .ai.factory import get_llm_provider
from .ai.providers.base import BaseLLMProvider
from .ai.failover import AllProvidersFailedError, QUOTA_EXHAUSTED_MESSAGE, failures_are_all_quota
from .ai.context_builder import (
    build_coach_messages,
    build_system_instructions,
    build_user_context_block,
    equipment_keys_for,
)
from .ai.validator import validate_number_fidelity
from .ai import reply_audit

logger = logging.getLogger(__name__)

def build_system_prompt(user: models.User, db: Session) -> str:
    """Legacy helper maintained for backwards compatibility."""
    instructions = build_system_instructions(language="en", equipment_keys=equipment_keys_for(user))
    user_context = build_user_context_block(user, db)
    return f"{instructions}\n\n{user_context}"

async def chat_with_coach(
    user_message: str, 
    conversation_history: List[Any], 
    system_prompt: Optional[str] = None,
    provider: Optional[BaseLLMProvider] = None,
    user: Optional[models.User] = None,
    db: Optional[Session] = None
) -> str:
    if provider is None:
        provider = get_llm_provider()

    if user is not None and db is not None:
        messages = build_coach_messages(
            user=user,
            db=db,
            user_message=user_message,
            raw_history=conversation_history
        )
    else:
        prompt = system_prompt or "You are a fitness coach."
        messages = [{"role": "system", "content": prompt}]
        for msg in conversation_history:
            role = getattr(msg, "role", None) or (msg.get("role") if isinstance(msg, dict) else None)
            content = getattr(msg, "content", None) or (msg.get("content") if isinstance(msg, dict) else None)
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": str(content)})
        messages.append({"role": "user", "content": user_message})

    reply = await provider.generate_response(messages)
    return reply_audit.normalize_arabic_letters(
        await keep_it_egyptian(reply, messages, provider)
    )


# One retry, in the user's own voice, when the reply came back in فصحى.
RETRY_INSTRUCTION = (
    "اكتب نفس الرد تاني بس بالمصري العامي زي ما بتتكلم في الشارع. "
    "مفيش فصحى خالص، ومتغيّرش أي رقم. والفاصلة والنقطة بتلزق في الكلمة اللي "
    "قبلها: «تمرين دفع، صدر وكتف» مش «تمرين دفع ، صدر وكتف»."
)


def needs_another_try(reply: str) -> bool:
    """True when the reply came back in فصحى, or with a space before a comma or stop."""
    if reply_audit.dialect_report(reply)["verdict"] == "fusha":
        return True
    return bool(reply_audit.spacing_defects(reply))


async def keep_it_egyptian(reply: str, messages: List[Any], provider: BaseLLMProvider) -> str:
    """A فصحى reply, or one with broken punctuation spacing, gets one more try."""
    if not needs_another_try(reply):
        return reply
    try:
        second = await provider.generate_response(
            list(messages)
            + [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": RETRY_INSTRUCTION},
            ]
        )
    except Exception as exc:  # a failed retry must not lose the first answer
        logger.warning("dialect retry failed: %s", exc)
        return reply
    if not needs_another_try(second):
        return second
    logger.info("reply kept its فصحى or its punctuation spacing after one retry")
    return reply


async def keep_the_stream_egyptian(reply: str, messages: List[Any], provider: BaseLLMProvider) -> str:
    """The reply the stream should show, after the same checks the plain chat gets.

    A streamed answer cannot be taken back once a token has left, so the reply is
    held until it is complete and then checked: فصحى or a space in front of a
    comma or a stop earns one retry. A retry that comes back clean is used; one
    that is still فصحى leaves the first answer in place. Either way the spacing is
    tidied mechanically at the end, because that edit cannot change a word.
    """
    if not needs_another_try(reply):
        return reply
    try:
        second = await provider.generate_response(
            list(messages)
            + [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": RETRY_INSTRUCTION},
            ]
        )
    except Exception as exc:  # a failed retry must not lose the first answer
        logger.warning("streamed reply retry failed: %s", exc)
        return reply_audit.normalize_punctuation_spacing(reply)
    if second and reply_audit.dialect_report(second)["verdict"] != "fusha":
        return reply_audit.normalize_punctuation_spacing(second)
    logger.info("streamed reply kept its فصحى after one retry")
    return reply_audit.normalize_punctuation_spacing(reply)


def _stream_pieces(text: str, size: int = 60) -> List[str]:
    """The finished reply cut into the pieces the screen receives."""
    if not text:
        return []
    pieces: List[str] = []
    current = ""
    for word in text.split(" "):
        candidate = word if not current else current + " " + word
        if len(candidate) > size and current:
            pieces.append(current + " ")
            current = word
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces


async def stream_chat_with_coach(
    user_message: str,
    conversation_history: List[Any],
    user: models.User,
    db: Session,
    provider: Optional[BaseLLMProvider] = None
) -> AsyncGenerator[str, None]:
    """
    Streams AI coach response over SSE:
    1. Emits 'targets' event first with verified macros & split.
    2. Streams 'chunk' events with the reply, checked for dialect and punctuation
       spacing first (one retry, like the plain chat).
    3. Evaluates number validator at end and emits 'flag' event (flag only, no rewrite).
    4. Handles client disconnects gracefully.
    """
    if provider is None:
        provider = get_llm_provider()

    # 1. Calculate verified targets deterministically. These must match what the
    # dashboard shows, so the level and the training inputs come along too.
    level = user_level.compute_user_level(user, db)
    macros = nutrition.safe_calculate_macros(
        user.weight_kg, user.age, user.height_cm, user.gender, user.activity_level, user.goal,
        user_id=getattr(user, "id", None),
        level=level["level"],
        days_per_week=user.days_per_week or 0,
        lifestyle_activity=user.lifestyle_activity,
        session_minutes=user.session_minutes,
    )
    rec = workout.get_workout_recommendation(
        user.training_experience_months, 
        user.days_per_week, 
        getattr(user, "gender", "male")
    )

    verified_targets = {
        "protein_g": macros["protein_g"],
        "target_calories": macros["target_calories"],
        "carbs_g": macros["carbs_g"],
        "fat_g": macros["fat_g"],
        "workout_split": rec["split"]
    }

    try:
        # Event 1: Verified Targets FIRST
        targets_payload = json.dumps({"event": "targets", "data": verified_targets}, ensure_ascii=False)
        yield f"data: {targets_payload}\n\n"

        # Construct LLM message array
        messages = build_coach_messages(
            user=user,
            db=db,
            user_message=user_message,
            raw_history=conversation_history
        )

        accumulated_text = ""

        # Collect the reply first: a token that has left cannot be taken back, and
        # a فصحى sentence or a space before a comma should never reach the screen.
        async for chunk in provider.stream_response(messages):
            accumulated_text += chunk

        shown_text = reply_audit.normalize_arabic_letters(
            await keep_the_stream_egyptian(accumulated_text, messages, provider)
        )
        for piece in _stream_pieces(shown_text):
            chunk_payload = json.dumps({"event": "chunk", "content": piece}, ensure_ascii=False)
            yield f"data: {chunk_payload}\n\n"

        # Final Event: Flag mismatches if unit-adjacent numbers differ from verified targets
        mismatch, msg = validate_number_fidelity(shown_text, verified_targets)
        flag_payload = json.dumps({"event": "flag", "mismatch": mismatch, "message": msg}, ensure_ascii=False)
        yield f"data: {flag_payload}\n\n"

    except (asyncio.CancelledError, GeneratorExit):
        logger.info("Client disconnected from SSE chat stream gracefully.")
        return
    except AllProvidersFailedError as e:
        logger.error("Every LLM provider failed during SSE streaming: %s", e)
        message = QUOTA_EXHAUSTED_MESSAGE if failures_are_all_quota(e) else "الخدمة مشغولة دلوقتي، جرّب تاني بعد شوية."
        busy_payload = json.dumps({"event": "error", "message": message}, ensure_ascii=False)
        yield f"data: {busy_payload}\n\n"
    except Exception as e:
        logger.error("Error during SSE chat streaming: %s", e)
        err_payload = json.dumps({"event": "error", "message": "تعذر الوصول إلى المدرب الذكي الآن. جرّب مرة أخرى بعد لحظات."}, ensure_ascii=False)
        yield f"data: {err_payload}\n\n"
