"""Thin wrapper around the Anthropic SDK with parallel call support."""
import asyncio
import random
from dataclasses import dataclass
from typing import Optional

from anthropic import AsyncAnthropic

from .config import DRAFT_MODEL, REVIEW_MODEL, SYNTHESIS_MODEL

# Transient errors that justify a retry. Anything else fails fast.
_RETRY_KEYWORDS = (
    "rate_limit",
    "rate limit",
    "overloaded",
    "timeout",
    "timed out",
    "503",
    "502",
    "504",
    "temporarily",
    "connection",
)


def _is_retryable(err: Exception) -> bool:
    msg = str(err).lower()
    return any(k in msg for k in _RETRY_KEYWORDS)


@dataclass
class CallResult:
    """A single completion result tagged with its persona key."""

    persona_key: str
    text: str
    stop_reason: Optional[str] = None
    error: Optional[str] = None
    attempts: int = 1


class CouncilClient:
    """Async Anthropic client for fan-out parallel calls."""

    def __init__(self, api_key: Optional[str] = None, max_retries: int = 3):
        self.client = AsyncAnthropic(api_key=api_key) if api_key else AsyncAnthropic()
        self.max_retries = max_retries

    async def _call(
        self,
        persona_key: str,
        system: str,
        user: str,
        model: str,
        max_tokens: int = 4000,
    ) -> CallResult:
        last_err: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = await self.client.messages.create(
                    model=model,
                    max_tokens=max_tokens,
                    system=system,
                    messages=[{"role": "user", "content": user}],
                )
                text = "".join(
                    block.text for block in resp.content if hasattr(block, "text")
                )
                return CallResult(
                    persona_key=persona_key,
                    text=text,
                    stop_reason=resp.stop_reason,
                    attempts=attempt,
                )
            except Exception as e:
                last_err = e
                if attempt >= self.max_retries or not _is_retryable(e):
                    break
                # Exponential backoff with jitter: 1s, 2s, 4s base + up to 1s jitter.
                backoff = (2 ** (attempt - 1)) + random.uniform(0, 1)
                print(
                    f"[council] retry {attempt}/{self.max_retries - 1} for "
                    f"{persona_key} after {backoff:.1f}s: {e}"
                )
                await asyncio.sleep(backoff)
        return CallResult(
            persona_key=persona_key,
            text="",
            error=str(last_err) if last_err else "unknown error",
            attempts=attempt,
        )

    async def fan_out_drafts(
        self, jobs: list[tuple[str, str, str]], max_tokens: int = 4000
    ) -> list[CallResult]:
        """Run draft-stage calls in parallel.

        jobs: list of (persona_key, system_prompt, user_prompt)
        """
        tasks = [
            self._call(key, system, user, DRAFT_MODEL, max_tokens)
            for (key, system, user) in jobs
        ]
        return await asyncio.gather(*tasks)

    async def fan_out_reviews(
        self, jobs: list[tuple[str, str, str]], max_tokens: int = 3000
    ) -> list[CallResult]:
        """Run review-stage calls in parallel."""
        tasks = [
            self._call(key, system, user, REVIEW_MODEL, max_tokens)
            for (key, system, user) in jobs
        ]
        return await asyncio.gather(*tasks)

    async def synthesize(
        self, system: str, user: str, max_tokens: int = 8000
    ) -> CallResult:
        """Single synthesis call from the Showrunner."""
        return await self._call(
            persona_key="showrunner",
            system=system,
            user=user,
            model=SYNTHESIS_MODEL,
            max_tokens=max_tokens,
        )
