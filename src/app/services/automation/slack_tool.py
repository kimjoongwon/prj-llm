"""
Slack Automation Tool

LangChain Tool로 구현된 Slack 메시지 전송 자동화
"""

from langchain.tools import BaseTool
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class SlackMessageInput(BaseModel):
    """Slack 메시지 전송 입력 스키마"""
    channel: str = Field(description="채널 ID 또는 사용자 ID (@로 시작)")
    message: str = Field(description="전송할 메시지")
    thread_ts: Optional[str] = Field(default=None, description="Thread timestamp (답글용)")


class SlackMessageTool(BaseTool):
    """
    Slack 메시지 전송 도구

    Bot token을 사용하여 채널 또는 DM으로 메시지 전송
    """

    name: str = "slack_send_message"
    description: str = (
        "Slack 채널 또는 사용자에게 메시지를 전송합니다. "
        "channel, message, thread_ts(선택) 파라미터가 필요합니다."
    )
    args_schema: type[BaseModel] = SlackMessageInput

    bot_token: str = Field(default="", description="Slack bot access token")
    user_token: Optional[str] = Field(default=None, description="Slack user access token")

    def __init__(self, bot_token: str, user_token: Optional[str] = None):
        super().__init__(bot_token=bot_token, user_token=user_token)

    def _run(
        self,
        channel: str,
        message: str,
        thread_ts: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        메시지 전송 실행

        Args:
            channel: 채널 ID 또는 사용자 ID (@username 또는 user_id)
            message: 전송할 메시지
            thread_ts: Thread timestamp (답글용)

        Returns:
            {
                'success': bool,
                'message': str,
                'ts': str (성공시),
                'channel': str (성공시),
                'error': str (실패시)
            }
        """
        try:
            # Slack 클라이언트 초기화
            client = WebClient(token=self.bot_token)

            # 사용자 ID 변환 (@username → user_id)
            if channel.startswith('@'):
                channel = self._get_user_id(client, channel[1:])

            # 메시지 전송
            response = client.chat_postMessage(
                channel=channel,
                text=message,
                thread_ts=thread_ts
            )

            return {
                "success": True,
                "message": "메시지 전송 완료",
                "ts": response["ts"],
                "channel": response["channel"],
            }

        except SlackApiError as e:
            error_msg = e.response.get("error", str(e))
            return {
                "success": False,
                "message": f"Slack API 오류: {error_msg}",
                "error": error_msg,
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"메시지 전송 실패: {str(e)}",
                "error": str(e),
            }

    def _get_user_id(self, client: WebClient, username: str) -> str:
        """
        사용자 이름으로 사용자 ID 조회

        Args:
            client: Slack WebClient
            username: 사용자 이름

        Returns:
            사용자 ID

        Raises:
            Exception: 사용자를 찾지 못한 경우
        """
        try:
            # 사용자 목록 조회
            response = client.users_list()

            for user in response["members"]:
                if user.get("name") == username or user.get("real_name") == username:
                    return user["id"]

            raise Exception(f"사용자 '{username}'를 찾을 수 없습니다")

        except SlackApiError as e:
            raise Exception(f"사용자 조회 실패: {e.response['error']}")

    async def _arun(self, *args, **kwargs):
        """비동기 실행 (현재는 동기 버전 사용)"""
        return self._run(*args, **kwargs)


class SlackUserLookupInput(BaseModel):
    """Slack 사용자 조회 입력 스키마"""
    query: str = Field(description="검색할 사용자 이름 또는 이메일")


class SlackUserLookupTool(BaseTool):
    """
    Slack 사용자 조회 도구

    사용자 이름 또는 이메일로 사용자 정보 조회
    """

    name: str = "slack_find_user"
    description: str = (
        "Slack 사용자를 이름 또는 이메일로 조회합니다. "
        "query 파라미터가 필요합니다."
    )
    args_schema: type[BaseModel] = SlackUserLookupInput

    bot_token: str = Field(default="", description="Slack bot access token")

    def __init__(self, bot_token: str):
        super().__init__(bot_token=bot_token)

    def _run(self, query: str) -> Dict[str, Any]:
        """
        사용자 조회 실행

        Args:
            query: 검색할 사용자 이름 또는 이메일

        Returns:
            {
                'success': bool,
                'message': str,
                'user': Dict (성공시),
                'error': str (실패시)
            }
        """
        try:
            client = WebClient(token=self.bot_token)
            response = client.users_list()

            for user in response["members"]:
                if (user.get("name") == query or
                    user.get("real_name") == query or
                    user.get("profile", {}).get("email") == query):

                    return {
                        "success": True,
                        "message": f"사용자 '{query}' 찾음",
                        "user": {
                            "id": user["id"],
                            "name": user.get("name"),
                            "real_name": user.get("real_name"),
                            "email": user.get("profile", {}).get("email"),
                        }
                    }

            return {
                "success": False,
                "message": f"사용자 '{query}'를 찾을 수 없습니다",
                "error": "User not found",
            }

        except SlackApiError as e:
            return {
                "success": False,
                "message": f"Slack API 오류: {e.response['error']}",
                "error": e.response["error"],
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"사용자 조회 실패: {str(e)}",
                "error": str(e),
            }

    async def _arun(self, *args, **kwargs):
        """비동기 실행 (현재는 동기 버전 사용)"""
        return self._run(*args, **kwargs)


def create_slack_tools(bot_token: str, user_token: Optional[str] = None) -> List[BaseTool]:
    """
    Slack Tools 생성 팩토리 함수

    Args:
        bot_token: Slack bot access token
        user_token: Slack user access token (선택)

    Returns:
        Slack Tool 리스트
    """
    return [
        SlackMessageTool(bot_token=bot_token, user_token=user_token),
        SlackUserLookupTool(bot_token=bot_token),
    ]
