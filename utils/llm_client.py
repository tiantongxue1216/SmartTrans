"""LLM 客户端模块 - 封装 DeepSeek API 调用（OpenAI 兼容接口）"""

import time
from openai import OpenAI
from utils.config import config


class LLMClient:
    """DeepSeek API 封装客户端"""

    def __init__(self):
        self._client = None
        self.model = config.DEEPSEEK_MODEL
        self.max_retries = 3

    def _ensure_client(self):
        """延迟初始化 OpenAI 客户端"""
        if self._client is None:
            config.validate()
            self._client = OpenAI(
                api_key=config.DEEPSEEK_API_KEY,
                base_url=config.DEEPSEEK_BASE_URL,
            )
        return self._client

    def chat(
        self,
        messages: list[dict],
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """发送聊天请求，带自动重试机制

        Args:
            messages: 消息列表 [{"role": "system/user/assistant", "content": "..."}]
            temperature: 温度参数，翻译任务建议 0.1-0.3
            max_tokens: 最大输出 token 数

        Returns:
            LLM 响应文本
        """
        last_error = None
        for attempt in range(self.max_retries):
            try:
                client = self._ensure_client()
                response = client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return response.choices[0].message.content
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # 指数退避
                    print(f"  [API] 调用失败，{wait_time}秒后重试 ({attempt + 1}/{self.max_retries}): {e}")
                    time.sleep(wait_time)
                else:
                    print(f"  [API] 调用失败，已重试 {self.max_retries} 次: {e}")

        raise RuntimeError(f"DeepSeek API 调用失败: {last_error}")


# 全局 LLM 客户端实例
llm_client = LLMClient()
