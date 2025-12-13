"""
Notion Task 자동 감시 서비스

Notion Database를 주기적으로 polling하여 새로운 Task를 감지하고
자동으로 워크플로우를 실행
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Set
from notion_client import Client as NotionClient

from ..oauth.notion import notion_oauth
from .workflow_agent import create_workflow_agent

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NotionTaskWatcher:
    """
    Notion Task 감시 서비스
    
    새로운 Task를 감지하여 자동으로 워크플로우 실행
    """
    
    def __init__(
        self,
        notion_token: str,
        github_token: str,
        slack_bot_token: str,
        openai_api_key: str,
        database_id: str,
        default_repository: str = "",
        default_assignee: str = "",
        status_field: str = "Status",
        new_status_value: str = "신규",
        in_progress_status_value: str = "진행중",
        detect_mode: str = "new_row"  # "new_row" 또는 "status_filter"
    ):
        """
        Notion Task Watcher 초기화
        
        Args:
            notion_token: Notion API 토큰
            github_token: GitHub access token
            slack_bot_token: Slack bot token
            openai_api_key: OpenAI API key
            database_id: 감시할 Notion Database ID
            default_repository: 기본 GitHub repository
            default_assignee: 기본 Slack 담당자 (User ID, 이메일, 또는 @username)
            status_field: 상태 필드 이름
            new_status_value: "신규" 상태 값
            in_progress_status_value: "진행중" 상태 값
            detect_mode: 감지 모드 ("new_row": 새 row 감지, "status_filter": 상태값 필터링)
        """
        self.notion_token = notion_token
        self.github_token = github_token
        self.slack_bot_token = slack_bot_token
        self.openai_api_key = openai_api_key
        self.database_id = database_id
        self.default_repository = default_repository
        self.default_assignee = default_assignee
        self.status_field = status_field
        self.new_status_value = new_status_value
        self.in_progress_status_value = in_progress_status_value
        self.detect_mode = detect_mode
        
        # Notion 클라이언트
        self.notion = NotionClient(auth=notion_token)
        
        # 처리된 Task ID 캐시 (중복 실행 방지)
        self.processed_tasks: Set[str] = set()
        
        # 최초 실행 시 기존 row 모두 기록 (최초 실행 시 모든 row 처리 방지)
        self.initial_load_done = False
        
        # 감시 상태
        self.is_running = False
        self.last_check_time: Optional[datetime] = None
        self.check_count = 0
        self.tasks_processed = 0
        self.poll_interval = 60  # 기본값
        self.execution_log: List[Dict[str, Any]] = []  # 실행 로그
        
        logger.info(f"NotionTaskWatcher 초기화 완료 - Database: {database_id}, 감지모드: {detect_mode}")
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Database 메타정보 조회
        
        Returns:
            Database 이름, 필드 목록 등
        """
        try:
            db = self.notion.databases.retrieve(database_id=self.database_id)
            
            # 제목 추출
            title = ""
            if db.get("title") and len(db["title"]) > 0:
                title = db["title"][0].get("plain_text", "")
            
            # 필드 목록 추출
            properties = db.get("properties", {})
            fields = []
            status_field_type = None
            for name, prop in properties.items():
                field_type = prop.get("type", "unknown")
                fields.append({
                    "name": name,
                    "type": field_type
                })
                # 상태 필드 타입 확인
                if name == self.status_field:
                    status_field_type = field_type
                    self.status_field_type = field_type  # 필드 타입 저장
            
            return {
                "success": True,
                "id": self.database_id,
                "title": title,
                "fields": fields,
                "field_count": len(fields),
                "url": db.get("url", ""),
                "status_field_type": status_field_type
            }
            
        except Exception as e:
            logger.error(f"Database 정보 조회 실패: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_new_tasks(self) -> List[Dict[str, Any]]:
        """
        새로운 Task 목록 조회
        
        Returns:
            새로운 Task 목록
        """
        try:
            logger.info(f"[get_new_tasks] 시작 - 감지모드: {self.detect_mode}")
            
            if self.detect_mode == "new_row":
                # === 새 row 감지 모드 ===
                logger.info(f"[get_new_tasks] Notion API 호출 중...")
                
                # 생성 시간 기준 내림차순으로 조회
                response = self.notion.databases.query(
                    database_id=self.database_id,
                    sorts=[{
                        "timestamp": "created_time",
                        "direction": "descending"
                    }]
                )
                
                all_pages = response.get("results", [])
                logger.info(f"[get_new_tasks] Notion에서 반환된 row 수: {len(all_pages)}")
                
                # 각 row ID 출력 (디버깅용)
                for i, page in enumerate(all_pages[:3]):  # 최신 3개만
                    props = page.get("properties", {})
                    title_prop = props.get("Name", props.get("Title", props.get("이름", {})))
                    row_title = ""
                    if title_prop.get("title") and len(title_prop["title"]) > 0:
                        row_title = title_prop["title"][0]["plain_text"]
                    logger.info(f"  [{i+1}] ID: {page['id'][:12]}... | 제목: {row_title}")
                
                logger.info(f"[get_new_tasks] initial_load_done: {self.initial_load_done}")
                logger.info(f"[get_new_tasks] processed_tasks 수: {len(self.processed_tasks)}")
                
                # 최초 실행 시: 기존 row들을 processed로 등록 (처리하지 않음)
                if not self.initial_load_done:
                    for page in all_pages:
                        self.processed_tasks.add(page["id"])
                    self.initial_load_done = True
                    logger.info(f"[get_new_tasks] ✅ 최초 로드 완료: {len(all_pages)}개 row를 기존 데이터로 등록")
                    logger.info(f"[get_new_tasks] 이제부터 새 row를 감지합니다!")
                    return []  # 최초에는 빈 배열 반환
                
                # 새로운 row 찾기
                tasks = []
                for page in all_pages:
                    if page["id"] not in self.processed_tasks:
                        task = self._extract_task_info(page)
                        tasks.append(task)
                        # ⭐ 발견 즉시 processed_tasks에 추가 (중복 감지 방지)
                        self.processed_tasks.add(page["id"])
                        logger.info(f"[get_new_tasks] 🆕 새 row 발견: {task['title']} (ID: {page['id'][:8]}...)")
                
                if len(tasks) == 0:
                    logger.info(f"[get_new_tasks] 새로운 row 없음")
                else:
                    logger.info(f"[get_new_tasks] ✅ {len(tasks)}개의 새 row 발견!")
                    
                return tasks
                
            else:
                # === 상태값 필터링 모드 ===
                field_type = getattr(self, 'status_field_type', 'status')
                
                if field_type == 'select':
                    filter_obj = {
                        "property": self.status_field,
                        "select": {"equals": self.new_status_value}
                    }
                elif field_type == 'status':
                    filter_obj = {
                        "property": self.status_field,
                        "status": {"equals": self.new_status_value}
                    }
                else:
                    filter_obj = {
                        "property": self.status_field,
                        "rich_text": {"equals": self.new_status_value}
                    }
                
                logger.info(f"필터 조건: {filter_obj}")
                
                response = self.notion.databases.query(
                    database_id=self.database_id,
                    filter=filter_obj
                )
                
                tasks = []
                for page in response.get("results", []):
                    task = self._extract_task_info(page)
                    if task["id"] not in self.processed_tasks:
                        tasks.append(task)
                
                logger.info(f"조회된 Task 수: {len(response.get('results', []))}, 신규: {len(tasks)}")
                return tasks
            
        except Exception as e:
            logger.error(f"Notion 조회 실패: {str(e)}")
            return []
    
    def _extract_task_info(self, page: Dict) -> Dict[str, Any]:
        """
        Page에서 Task 정보 추출
        """
        properties = page.get("properties", {})
        
        # Title 추출
        title_prop = properties.get("Name", properties.get("Title", properties.get("이름", {})))
        title = ""
        if title_prop.get("title") and len(title_prop["title"]) > 0:
            title = title_prop["title"][0]["plain_text"]
        
        # Assignee 추출
        assignee_prop = properties.get("Assignee", properties.get("담당자", {}))
        assignee = ""
        assignee_email = ""
        if assignee_prop.get("people") and len(assignee_prop["people"]) > 0:
            person = assignee_prop["people"][0]
            assignee = person.get("name", "")
            assignee_email = person.get("person", {}).get("email", "")
        
        # Repository 추출 (있으면) - 유효성 검증 추가
        repo_prop = properties.get("Repository", properties.get("레포지토리", {}))
        repository = None  # 기본값은 None으로 설정
        
        # rich_text 필드에서 추출
        if repo_prop.get("rich_text") and len(repo_prop["rich_text"]) > 0:
            repo_value = repo_prop["rich_text"][0]["plain_text"].strip()
            # owner/repo 형식 검증 (예: "wallykim/my-project")
            if repo_value and "/" in repo_value and not repo_value.startswith("http"):
                repository = repo_value
        # url 필드에서 추출 (github.com URL에서 owner/repo 추출)
        elif repo_prop.get("url"):
            url = repo_prop["url"]
            # https://github.com/owner/repo 형식에서 추출
            if "github.com/" in url:
                parts = url.split("github.com/")[-1].split("/")
                if len(parts) >= 2:
                    repository = f"{parts[0]}/{parts[1].split('?')[0].split('#')[0]}"
        
        # Slack ID 추출 (있으면)
        slack_prop = properties.get("Slack", properties.get("슬랙", {}))
        slack_id = ""
        if slack_prop.get("rich_text") and len(slack_prop["rich_text"]) > 0:
            slack_id = slack_prop["rich_text"][0]["plain_text"]
        
        return {
            "id": page["id"],
            "title": title,
            "assignee": assignee,
            "assignee_email": assignee_email,
            "slack_id": slack_id or f"@{assignee}" if assignee else "",
            "repository": repository,  # None이면 execute_workflow_for_task에서 default_repository 사용
            "url": page["url"],
            "created_time": page.get("created_time"),
        }
    
    def update_task_status(self, page_id: str, new_status: str) -> bool:
        """
        Task 상태 업데이트
        
        Args:
            page_id: Notion page ID
            new_status: 새로운 상태 값
            
        Returns:
            성공 여부
        """
        try:
            self.notion.pages.update(
                page_id=page_id,
                properties={
                    self.status_field: {
                        "status": {
                            "name": new_status
                        }
                    }
                }
            )
            logger.info(f"Task 상태 업데이트 완료: {page_id} → {new_status}")
            return True
            
        except Exception as e:
            logger.error(f"Task 상태 업데이트 실패: {str(e)}")
            return False
    
    def execute_workflow_for_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Task에 대해 워크플로우 실행
        
        Args:
            task: Task 정보
            
        Returns:
            실행 결과
        """
        logger.info(f"워크플로우 실행 시작: {task['title']}")
        
        # Repository 값 결정 (Task에 없으면 기본값 사용)
        repository = task.get("repository") or self.default_repository
        
        # Repository 값 검증
        if not repository or repository.strip() == "":
            error_msg = "Repository가 설정되지 않았습니다. 워크플로우 설정에서 '기본 Repository'를 입력하거나, Notion Task에 'Repository' 필드를 추가하세요."
            logger.error(f"[워크플로우 오류] {error_msg}")
            return {
                "success": False,
                "message": "GitHub Branch 생성에 실패했습니다.",
                "error": error_msg,
                "steps": [{
                    "step": "github",
                    "name": "GitHub Branch 생성",
                    "status": "error",
                    "message": error_msg,
                    "detail": "Repository 미설정"
                }]
            }
        
        logger.info(f"  - Task: {task['title']}")
        logger.info(f"  - Repository: {repository}")
        logger.info(f"  - Assignee: {task.get('assignee', 'N/A')}")
        
        try:
            # 워크플로우 Agent 생성
            agent = create_workflow_agent(
                github_token=self.github_token,
                notion_token=self.notion_token,
                slack_bot_token=self.slack_bot_token,
                openai_api_key=self.openai_api_key
            )
            
            # 담당자 Slack ID 결정 (우선순위: slack_id > 이메일 > @이름 > 기본 담당자)
            slack_id = task.get("slack_id", "").strip()
            assignee_name = task.get("assignee", "").strip()
            assignee_email = task.get("assignee_email", "").strip()
            
            # Slack ID 결정 로직
            if slack_id:
                # 명시적 Slack ID가 있으면 사용
                assignee = slack_id
            elif assignee_email:
                # 이메일이 있으면 이메일로 검색 (이메일 형식 그대로 전달)
                assignee = assignee_email
            elif assignee_name:
                # 이름만 있으면 @이름 형식
                assignee = f"@{assignee_name}"
            elif self.default_assignee:
                # 기본 담당자가 설정되어 있으면 사용
                assignee = self.default_assignee
                logger.info(f"  - 기본 담당자 사용: {assignee}")
            else:
                # 담당자 정보 없음
                assignee = ""
            
            logger.info(f"  - Slack 담당자: {assignee}")
            
            # 워크플로우 실행
            result = agent.execute_workflow_steps(
                task_name=task["title"],
                repository=repository,
                assignee=assignee,
                from_branch="main"
            )
            
            if result.get("success"):
                # 성공 시 상태를 "진행중"으로 변경
                self.update_task_status(task["id"], self.in_progress_status_value)
                self.processed_tasks.add(task["id"])
                self.tasks_processed += 1
                logger.info(f"워크플로우 완료: {task['title']}")
            else:
                logger.warning(f"워크플로우 부분 실패: {task['title']} - {result.get('message')}")
            
            return result
            
        except Exception as e:
            logger.error(f"워크플로우 실행 오류: {str(e)}")
            return {
                "success": False,
                "message": f"워크플로우 실행 실패: {str(e)}",
                "error": str(e)
            }
    
    def check_and_process(self) -> Dict[str, Any]:
        """
        새로운 Task 확인 및 처리 (스케줄러에서 호출)
        
        Returns:
            처리 결과 요약
        """
        self.check_count += 1
        self.last_check_time = datetime.now()
        
        logger.info(f"")
        logger.info(f"{'='*50}")
        logger.info(f"[{self.check_count}] Notion Task 확인 중... ({self.last_check_time.strftime('%H:%M:%S')})")
        logger.info(f"감지 모드: {self.detect_mode}")
        logger.info(f"처리된 Task ID 수: {len(self.processed_tasks)}")
        logger.info(f"initial_load_done: {self.initial_load_done}")
        
        # 새 Task 조회
        new_tasks = self.get_new_tasks()
        
        if not new_tasks:
            logger.info(f"[{self.check_count}] 새로운 Task 없음")
            return {
                "checked_at": self.last_check_time.isoformat(),
                "new_tasks_count": 0,
                "processed": []
            }
        
        logger.info(f"[{self.check_count}] {len(new_tasks)}개의 새로운 Task 발견!")
        
        # 각 Task에 대해 워크플로우 실행
        results = []
        for task in new_tasks:
            result = self.execute_workflow_for_task(task)
            task_result = {
                "task_id": task["id"],
                "task_title": task["title"],
                "assignee": task.get("assignee", ""),
                "repository": task.get("repository", self.default_repository),
                "success": result.get("success", False),
                "message": result.get("message", ""),
                "branch_name": result.get("branch_name", ""),
                "steps": result.get("steps", []),
                "executed_at": datetime.now().isoformat()
            }
            results.append(task_result)
            
            # 실행 로그에 추가
            self.execution_log.append(task_result)
        
        return {
            "checked_at": self.last_check_time.isoformat(),
            "new_tasks_count": len(new_tasks),
            "processed": results
        }
    
    def get_status(self) -> Dict[str, Any]:
        """
        Watcher 상태 조회
        """
        return {
            "is_running": self.is_running,
            "database_id": self.database_id,
            "default_repository": self.default_repository,
            "poll_interval": self.poll_interval if hasattr(self, 'poll_interval') else 60,
            "check_count": self.check_count,
            "tasks_processed": self.tasks_processed,
            "last_check_time": self.last_check_time.isoformat() if self.last_check_time else None,
            "processed_task_ids": list(self.processed_tasks)[:10],
            "execution_log": list(self.execution_log)[-5:] if hasattr(self, 'execution_log') else []
        }


# 글로벌 Watcher 인스턴스 (싱글톤)
_watcher_instance: Optional[NotionTaskWatcher] = None


def get_notion_watcher() -> Optional[NotionTaskWatcher]:
    """현재 Watcher 인스턴스 반환"""
    return _watcher_instance


def create_notion_watcher(
    notion_token: str,
    github_token: str,
    slack_bot_token: str,
    openai_api_key: str,
    database_id: str,
    default_repository: str = "",
    default_assignee: str = "",
    poll_interval: int = 60,
    status_field: str = "Status",
    new_status_value: str = "시작 전",
    detect_mode: str = "new_row"
) -> NotionTaskWatcher:
    """
    Notion Watcher 생성 및 반환
    """
    global _watcher_instance
    
    _watcher_instance = NotionTaskWatcher(
        notion_token=notion_token,
        github_token=github_token,
        slack_bot_token=slack_bot_token,
        openai_api_key=openai_api_key,
        database_id=database_id,
        default_repository=default_repository,
        default_assignee=default_assignee,
        status_field=status_field,
        new_status_value=new_status_value,
        detect_mode=detect_mode
    )
    _watcher_instance.poll_interval = poll_interval
    
    return _watcher_instance


def stop_notion_watcher():
    """
    Notion Watcher 중지
    """
    global _watcher_instance
    
    if _watcher_instance:
        _watcher_instance.is_running = False
        _watcher_instance = None
        logger.info("NotionTaskWatcher 중지됨")
        return True
    return False
