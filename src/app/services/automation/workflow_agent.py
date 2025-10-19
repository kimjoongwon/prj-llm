"""
Workflow Agent

LangGraph 기반 Notion → GitHub → Slack 자동화 워크플로우
"""

from typing import TypedDict, List, Optional, Dict, Any
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from .github_tool import create_github_tool
from .notion_tool import create_notion_tool
from .slack_tool import create_slack_tools


class WorkflowState(TypedDict):
    """워크플로우 상태"""
    task_name: str
    repository: str
    assignee: str
    branch_name: Optional[str]
    notion_task: Optional[Dict[str, Any]]
    github_result: Optional[Dict[str, Any]]
    slack_result: Optional[Dict[str, Any]]
    messages: List[str]
    errors: List[str]


class WorkflowAgent:
    """
    자동화 워크플로우 에이전트

    Notion Task → GitHub Branch → Slack 알림 자동화
    """

    def __init__(
        self,
        github_token: str,
        notion_token: str,
        slack_bot_token: str,
        openai_api_key: str
    ):
        """
        워크플로우 에이전트 초기화

        Args:
            github_token: GitHub access token
            notion_token: Notion access token
            slack_bot_token: Slack bot token
            openai_api_key: OpenAI API key
        """
        # LLM 초기화
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.0,
            api_key=openai_api_key
        )

        # Tools 생성
        github_tool = create_github_tool(github_token)
        notion_tool = create_notion_tool(notion_token)
        slack_tools = create_slack_tools(slack_bot_token)

        self.tools = [github_tool, notion_tool] + slack_tools

        # Agent 프롬프트
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """당신은 Notion → GitHub → Slack 워크플로우 자동화 에이전트입니다.

주어진 Task에 대해 다음 작업을 순차적으로 수행하세요:

1. GitHub에서 Task 이름 기반 branch 생성
2. Slack으로 담당자에게 알림 전송

각 단계의 결과를 명확히 보고하고, 오류 발생시 상세한 에러 메시지를 제공하세요.
"""),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("user", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

        # Agent 생성
        self.agent = create_openai_functions_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=self.prompt
        )

        self.agent_executor = AgentExecutor(
            agent=self.agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=5,
        )

    def execute_workflow(
        self,
        task_name: str,
        repository: str,
        assignee: str,
        from_branch: str = "main"
    ) -> Dict[str, Any]:
        """
        워크플로우 실행

        Args:
            task_name: Task 이름
            repository: GitHub repository (예: username/repo-name)
            assignee: Slack 담당자 ID 또는 이름
            from_branch: Base branch (기본값: main)

        Returns:
            {
                'success': bool,
                'message': str,
                'steps': List[Dict],
                'branch_url': str (성공시),
                'error': str (실패시)
            }
        """
        # Branch 이름 생성 (Task 이름에서 특수문자 제거)
        branch_name = self._generate_branch_name(task_name)

        # Agent 입력 구성
        agent_input = f"""
다음 Task에 대한 워크플로우를 실행하세요:

**Task 정보:**
- Task 이름: {task_name}
- Repository: {repository}
- Branch 이름: {branch_name}
- Base Branch: {from_branch}
- 담당자: {assignee}

**실행 단계:**
1. GitHub에서 '{repository}' repository에 '{branch_name}' branch 생성 (base: {from_branch})
2. Slack으로 '{assignee}'에게 다음 메시지 전송:
   "🚀 새로운 Task가 할당되었습니다!

   📋 Task: {task_name}
   🌿 Branch: {branch_name}
   🔗 Repository: {repository}

   시작해주세요!"

각 단계의 성공/실패 여부를 명확히 보고하세요.
"""

        try:
            # Agent 실행
            result = self.agent_executor.invoke({
                "input": agent_input,
                "chat_history": []
            })

            # 성공 여부 판단 (agent output 분석)
            output = result.get("output", "")
            success = "성공" in output or "완료" in output

            return {
                "success": success,
                "message": "워크플로우 실행 완료",
                "output": output,
                "branch_name": branch_name,
                "branch_url": f"https://github.com/{repository}/tree/{branch_name}",
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"워크플로우 실행 실패: {str(e)}",
                "error": str(e),
            }

    def _generate_branch_name(self, task_name: str) -> str:
        """
        Task 이름으로 branch 이름 생성

        Args:
            task_name: Task 이름

        Returns:
            branch 이름 (feature/task-name 형식)
        """
        # 특수문자 제거 및 소문자 변환
        clean_name = "".join(
            c if c.isalnum() or c in [' ', '-'] else ''
            for c in task_name
        )

        # 공백을 하이픈으로 변환
        branch_suffix = clean_name.strip().replace(' ', '-').lower()

        # 길이 제한 (최대 50자)
        if len(branch_suffix) > 50:
            branch_suffix = branch_suffix[:50]

        return f"feature/{branch_suffix}"


def create_workflow_agent(
    github_token: str,
    notion_token: str,
    slack_bot_token: str,
    openai_api_key: str
) -> WorkflowAgent:
    """
    Workflow Agent 생성 팩토리 함수

    Args:
        github_token: GitHub access token
        notion_token: Notion access token
        slack_bot_token: Slack bot token
        openai_api_key: OpenAI API key

    Returns:
        WorkflowAgent 인스턴스
    """
    return WorkflowAgent(
        github_token=github_token,
        notion_token=notion_token,
        slack_bot_token=slack_bot_token,
        openai_api_key=openai_api_key
    )
