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
            # 담당자가 없는 경우 조기 반환
            if not channel or channel.strip() == "" or channel == "@":
                return {
                    "success": False,
                    "message": "담당자가 지정되지 않았습니다",
                    "error": "no_assignee",
                    "error_detail": "Notion Task에 '담당자' 또는 'Slack' 필드를 추가하고 값을 입력하세요."
                }
            
            # Slack 클라이언트 초기화
            client = WebClient(token=self.bot_token)
            
            target_channel = channel
            is_user_lookup = False

            # 사용자 ID 변환 (형식에 따라 처리)
            if channel.startswith('@'):
                # @username 형식
                target_channel = self._get_user_id(client, channel[1:])
                is_user_lookup = True
            elif '@' in channel and '.' in channel:
                # 이메일 형식 (user@example.com)
                target_channel = self._get_user_id_by_email(client, channel)
                is_user_lookup = True
            elif not channel.startswith('U') and not channel.startswith('C') and not channel.startswith('D'):
                # Slack ID 형식이 아닌 경우 이름으로 간주
                target_channel = self._get_user_id(client, channel)
                is_user_lookup = True
            
            # 사용자 ID인 경우 (U로 시작하거나 사용자 검색을 한 경우) DM 채널 열기
            if target_channel.startswith('U') or is_user_lookup:
                # DM 채널 열기 (필수!)
                try:
                    dm_response = client.conversations_open(users=[target_channel])
                    target_channel = dm_response["channel"]["id"]
                except SlackApiError as e:
                    return {
                        "success": False,
                        "message": f"DM 채널 열기 실패: {e.response.get('error', str(e))}",
                        "error": e.response.get('error', str(e)),
                        "error_detail": f"사용자 ID: {target_channel}. Bot이 해당 사용자와 DM을 열 수 있는 권한이 있는지 확인하세요."
                    }

            # 메시지 전송
            response = client.chat_postMessage(
                channel=target_channel,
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
            error_detail = self._get_error_detail(error_msg)
            return {
                "success": False,
                "message": f"Slack API 오류: {error_msg}",
                "error": error_msg,
                "error_detail": error_detail
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"메시지 전송 실패: {str(e)}",
                "error": str(e),
            }
    
    def _get_error_detail(self, error_code: str) -> str:
        """
        Slack 에러 코드에 대한 상세 설명 반환
        """
        error_details = {
            "channel_not_found": "채널을 찾을 수 없습니다. 채널 ID 또는 사용자 ID가 올바른지 확인하세요.",
            "not_in_channel": "Bot이 해당 채널에 초대되지 않았습니다. Bot을 채널에 초대하세요.",
            "is_archived": "해당 채널이 아카이브되었습니다.",
            "msg_too_long": "메시지가 너무 깁니다.",
            "no_text": "메시지 내용이 없습니다.",
            "rate_limited": "API 호출 횟수 제한에 걸렸습니다. 잠시 후 다시 시도하세요.",
            "invalid_auth": "Slack 토큰이 유효하지 않습니다. 설정에서 Slack을 다시 연결하세요.",
            "token_revoked": "Slack 토큰이 취소되었습니다. 설정에서 Slack을 다시 연결하세요.",
            "missing_scope": "Bot에 필요한 권한이 없습니다. Slack App 설정에서 chat:write 권한을 추가하세요.",
            "user_not_found": "사용자를 찾을 수 없습니다. Slack 사용자 ID 또는 @username을 확인하세요.",
            "cannot_dm_bot": "Bot에게는 DM을 보낼 수 없습니다.",
        }
        return error_details.get(error_code, f"알 수 없는 오류입니다. 오류 코드: {error_code}")

    def _get_user_id(self, client: WebClient, username: str) -> str:
        """
        사용자 이름으로 사용자 ID 조회

        Args:
            client: Slack WebClient
            username: 사용자 이름 (이름 또는 실제 이름)

        Returns:
            사용자 ID

        Raises:
            Exception: 사용자를 찾지 못한 경우
        """
        if not username:
            raise Exception("사용자 이름이 비어있습니다")
            
        try:
            # 사용자 목록 조회
            response = client.users_list()

            username_lower = username.lower()
            
            for user in response["members"]:
                # 삭제되거나 bot인 사용자 제외
                if user.get("deleted") or user.get("is_bot"):
                    continue
                    
                # 이름, 실제 이름, 표시 이름으로 검색 (대소문자 무시)
                name = user.get("name", "").lower()
                real_name = user.get("real_name", "").lower()
                display_name = user.get("profile", {}).get("display_name", "").lower()
                
                if username_lower in [name, real_name, display_name]:
                    return user["id"]
                
                # 부분 일치도 허용 (실제 이름에 포함되어 있는 경우)
                if username_lower and (username_lower in real_name or username_lower in display_name):
                    return user["id"]

            raise Exception(f"사용자 '{username}'를 찾을 수 없습니다. Slack 사용자 이름, 표시 이름, 또는 User ID를 확인하세요.")

        except SlackApiError as e:
            raise Exception(f"사용자 조회 실패: {e.response['error']}")
    
    def _get_user_id_by_email(self, client: WebClient, email: str) -> str:
        """
        이메일로 사용자 ID 조회

        Args:
            client: Slack WebClient
            email: 사용자 이메일

        Returns:
            사용자 ID

        Raises:
            Exception: 사용자를 찾지 못한 경우
        """
        try:
            # 이메일로 사용자 조회 (users.lookupByEmail API)
            response = client.users_lookupByEmail(email=email)
            return response["user"]["id"]
            
        except SlackApiError as e:
            error_code = e.response.get('error', '')
            if error_code == 'users_not_found':
                raise Exception(f"이메일 '{email}'로 등록된 Slack 사용자를 찾을 수 없습니다.")
            raise Exception(f"이메일로 사용자 조회 실패: {error_code}")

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
