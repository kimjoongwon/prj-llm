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

    def execute_workflow_steps(
        self,
        task_name: str,
        repository: str,
        assignee: str,
        from_branch: str = "main"
    ) -> Dict[str, Any]:
        """
        워크플로우 단계별 실행 (각 단계 결과 수집)

        Args:
            task_name: Task 이름
            repository: GitHub repository
            assignee: Slack 담당자
            from_branch: Base branch

        Returns:
            {
                'success': bool,
                'message': str,
                'steps': [
                    {'step': 'github', 'status': 'success/error', 'message': str, 'detail': str},
                    {'step': 'slack', 'status': 'success/error', 'message': str, 'detail': str}
                ],
                'branch_name': str,
                'branch_url': str
            }
        """
        # Branch 이름 생성
        branch_name = self._generate_branch_name(task_name)
        
        steps = []
        overall_success = True
        github_success = False
        slack_success = False
        branch_url = f"https://github.com/{repository}/tree/{branch_name}"

        # Step 1: GitHub Branch 생성
        github_step = {
            'step': 'github',
            'name': 'GitHub Branch 생성',
            'status': 'running',
            'message': '',
            'detail': ''
        }
        
        try:
            from .github_tool import GitHubBranchTool
            github_tool = GitHubBranchTool(access_token=self.tools[0].access_token)
            github_result = github_tool._run(
                repository=repository,
                branch_name=branch_name,
                from_branch=from_branch
            )
            
            if github_result.get('success'):
                github_step['status'] = 'success'
                github_step['message'] = f"Branch '{branch_name}' 생성 완료"
                github_step['detail'] = github_result.get('branch_url', '')
                github_success = True
            else:
                github_step['status'] = 'error'
                github_step['message'] = github_result.get('message', 'Branch 생성 실패')
                github_step['detail'] = github_result.get('error', '')
                overall_success = False
                
        except Exception as e:
            github_step['status'] = 'error'
            github_step['message'] = f"GitHub 오류: {str(e)}"
            github_step['detail'] = str(e)
            overall_success = False
            
        steps.append(github_step)

        # Step 2: Slack 알림 전송
        slack_step = {
            'step': 'slack',
            'name': 'Slack 알림 전송',
            'status': 'running',
            'message': '',
            'detail': ''
        }
        
        try:
            from .slack_tool import SlackMessageTool
            # tools[2]는 SlackMessageTool
            slack_tool = None
            for tool in self.tools:
                if hasattr(tool, 'bot_token'):
                    slack_tool = tool
                    break
            
            if slack_tool:
                slack_message = f"""🚀 새로운 Task가 할당되었습니다!

📋 Task: {task_name}
🌿 Branch: {branch_name}
🔗 Repository: {repository}
🔗 URL: {branch_url}

시작해주세요!"""
                
                slack_result = slack_tool._run(
                    channel=assignee,
                    message=slack_message
                )
                
                if slack_result.get('success'):
                    slack_step['status'] = 'success'
                    slack_step['message'] = f"{assignee}에게 알림 전송 완료"
                    slack_step['detail'] = f"Channel: {slack_result.get('channel', '')}"
                    slack_success = True
                else:
                    slack_step['status'] = 'error'
                    slack_step['message'] = slack_result.get('message', '메시지 전송 실패')
                    # 상세 에러 정보 우선 사용
                    slack_step['detail'] = slack_result.get('error_detail', slack_result.get('error', ''))
                    overall_success = False
            else:
                slack_step['status'] = 'error'
                slack_step['message'] = 'Slack Tool을 찾을 수 없습니다'
                slack_step['detail'] = 'Tool initialization failed'
                overall_success = False
                
        except Exception as e:
            slack_step['status'] = 'error'
            slack_step['message'] = f"Slack 오류: {str(e)}"
            slack_step['detail'] = str(e)
            overall_success = False
            
        steps.append(slack_step)

        # 전체 결과 요약
        if overall_success:
            message = "모든 단계가 성공적으로 완료되었습니다."
        elif github_success and not slack_success:
            message = "GitHub Branch는 생성되었지만 Slack 알림에 실패했습니다."
        elif not github_success:
            message = "GitHub Branch 생성에 실패했습니다."
        else:
            message = "일부 단계에서 오류가 발생했습니다."

        return {
            'success': overall_success,
            'message': message,
            'steps': steps,
            'branch_name': branch_name,
            'branch_url': branch_url,
            'github_success': github_success,
            'slack_success': slack_success
        }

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
        import re
        import hashlib
        from datetime import datetime
        
        # 특수문자 제거 및 소문자 변환 (영숫자, 한글, 공백, 하이픈 허용)
        clean_name = "".join(
            c if c.isalnum() or c in [' ', '-'] else ''
            for c in task_name
        )

        # 공백을 하이픈으로 변환
        branch_suffix = clean_name.strip().replace(' ', '-').lower()
        
        # 연속 하이픈 제거
        branch_suffix = re.sub(r'-+', '-', branch_suffix)
        
        # 앞뒤 하이픈 제거
        branch_suffix = branch_suffix.strip('-')

        # 빈 문자열이면 타임스탬프 기반 이름 생성
        if not branch_suffix:
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            short_hash = hashlib.md5(task_name.encode()).hexdigest()[:6]
            branch_suffix = f"task-{timestamp}-{short_hash}"

        # 길이 제한 (최대 50자)
        if len(branch_suffix) > 50:
            branch_suffix = branch_suffix[:50].rstrip('-')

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
