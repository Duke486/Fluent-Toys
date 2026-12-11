"""Non-blocking OpenAI-compatible AI completion worker."""

from __future__ import annotations

from dataclasses import dataclass

from openai import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, OpenAI
from PySide6.QtCore import QObject, QThread, Signal

from .config import cfg

ChatMessage = dict[str, str]


@dataclass(frozen=True)
class AIConfigSnapshot:
    """Immutable AI connection parameters captured on the main thread."""

    api_key: str
    base_url: str
    model: str
    timeout: float = 30.0

    @classmethod
    def from_config(cls) -> AIConfigSnapshot:
        return cls(
            api_key=cfg.effective_api_key(),
            base_url=cfg.effective_base_url(),
            model=cfg.effective_model(),
        )


def request_chat_completion(
    messages: list[ChatMessage],
    config: AIConfigSnapshot | None = None,
) -> str:
    """Perform a synchronous chat completion call with clear error semantics."""
    snapshot = config or AIConfigSnapshot.from_config()
    if not snapshot.api_key:
        raise ValueError(
            "未配置 API Key。请在左侧「设置」页面填写，"
            "或设置环境变量 DEEPSEEK_API_KEY / OPENAI_API_KEY。"
        )

    client = OpenAI(
        api_key=snapshot.api_key,
        base_url=snapshot.base_url,
        timeout=snapshot.timeout,
    )
    try:
        response = client.chat.completions.create(
            model=snapshot.model,
            messages=messages,  # type: ignore[arg-type]
            stream=False,
        )
    except AuthenticationError as exc:
        raise RuntimeError("API Key 认证失败，请检查密钥是否正确。") from exc
    except APITimeoutError as exc:
        raise RuntimeError("请求超时，请检查网络连接或 API 地址。") from exc
    except APIConnectionError as exc:
        raise RuntimeError("无法连接到 AI 服务，请检查网络或代理设置。") from exc
    except APIStatusError as exc:
        raise RuntimeError(f"AI 服务返回错误（HTTP {exc.status_code}）：{exc.message}") from exc

    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise RuntimeError("AI 未返回有效内容。")
    return content.strip()


class AIChatWorker(QThread):
    """Background worker thread that invokes chat completions without freezing the UI."""

    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        messages: list[ChatMessage],
        config: AIConfigSnapshot | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._messages = [dict(m) for m in messages]
        self._config = config or AIConfigSnapshot.from_config()

    def run(self) -> None:
        if self.isInterruptionRequested():
            return
        try:
            reply = request_chat_completion(self._messages, self._config)
        except Exception as exc:
            if not self.isInterruptionRequested():
                self.failed.emit(str(exc))
            return

        if not self.isInterruptionRequested():
            self.succeeded.emit(reply)
