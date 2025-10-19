"""
Notion Automation Tool

LangChain Tool로 구현된 Notion Database 조회 자동화
"""

from langchain.tools import BaseTool
from notion_client import Client as NotionClient
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class NotionQueryInput(BaseModel):
    """Notion Database 조회 입력 스키마"""
    database_id: str = Field(description="Notion database ID")
    filter_property: Optional[str] = Field(default=None, description="필터링할 속성 이름")
    filter_value: Optional[str] = Field(default=None, description="필터링할 값")


class NotionQueryTool(BaseTool):
    """
    Notion Database 조회 도구

    Access token을 사용하여 database에서 task를 조회하고 담당자 정보를 가져옴
    """

    name: str = "notion_query_tasks"
    description: str = (
        "Notion database에서 task를 조회합니다. "
        "database_id, filter_property(선택), filter_value(선택) 파라미터가 필요합니다."
    )
    args_schema: type[BaseModel] = NotionQueryInput

    access_token: str = Field(default="", description="Notion access token")

    def __init__(self, access_token: str):
        super().__init__(access_token=access_token)

    def _run(
        self,
        database_id: str,
        filter_property: Optional[str] = None,
        filter_value: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Database 조회 실행

        Args:
            database_id: Notion database ID
            filter_property: 필터링할 속성 이름
            filter_value: 필터링할 값

        Returns:
            {
                'success': bool,
                'message': str,
                'tasks': List[Dict] (성공시),
                'error': str (실패시)
            }
        """
        try:
            # Notion 클라이언트 초기화
            notion = NotionClient(auth=self.access_token)

            # 필터 구성
            query_filter = None
            if filter_property and filter_value:
                query_filter = {
                    "property": filter_property,
                    "rich_text": {
                        "contains": filter_value
                    }
                }

            # Database 조회
            response = notion.databases.query(
                database_id=database_id,
                filter=query_filter
            )

            # Task 정보 추출
            tasks = []
            for page in response.get("results", []):
                task = self._extract_task_info(page)
                tasks.append(task)

            return {
                "success": True,
                "message": f"{len(tasks)}개의 task를 찾았습니다",
                "tasks": tasks,
                "count": len(tasks),
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"Notion 조회 실패: {str(e)}",
                "error": str(e),
            }

    def _extract_task_info(self, page: Dict) -> Dict[str, Any]:
        """
        Page에서 Task 정보 추출

        Args:
            page: Notion page 객체

        Returns:
            {
                'id': str,
                'title': str,
                'assignee': str,
                'status': str,
                'url': str
            }
        """
        properties = page.get("properties", {})

        # Title 추출
        title_prop = properties.get("Name", properties.get("Title", {}))
        title = ""
        if title_prop.get("title"):
            title = title_prop["title"][0]["plain_text"]

        # Assignee 추출
        assignee_prop = properties.get("Assignee", properties.get("담당자", {}))
        assignee = ""
        if assignee_prop.get("people"):
            assignee = assignee_prop["people"][0].get("name", "")

        # Status 추출
        status_prop = properties.get("Status", properties.get("상태", {}))
        status = ""
        if status_prop.get("status"):
            status = status_prop["status"].get("name", "")
        elif status_prop.get("select"):
            status = status_prop["select"].get("name", "")

        return {
            "id": page["id"],
            "title": title,
            "assignee": assignee,
            "status": status,
            "url": page["url"],
        }

    async def _arun(self, *args, **kwargs):
        """비동기 실행 (현재는 동기 버전 사용)"""
        return self._run(*args, **kwargs)


def create_notion_tool(access_token: str) -> NotionQueryTool:
    """
    Notion Tool 생성 팩토리 함수

    Args:
        access_token: Notion access token

    Returns:
        NotionQueryTool 인스턴스
    """
    return NotionQueryTool(access_token=access_token)
