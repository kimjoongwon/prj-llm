"""
GitHub Automation Tool

LangChain Tool로 구현된 GitHub Branch 생성 자동화
"""

from langchain.tools import BaseTool
from github import Github, GithubException
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class GitHubBranchInput(BaseModel):
    """GitHub Branch 생성 입력 스키마"""
    repository: str = Field(description="GitHub repository (예: username/repo-name)")
    branch_name: str = Field(description="생성할 branch 이름")
    from_branch: str = Field(default="main", description="Base branch (기본값: main)")


class GitHubBranchTool(BaseTool):
    """
    GitHub Branch 생성 도구

    Access token을 사용하여 repository에 새 branch를 생성
    """

    name: str = "github_create_branch"
    description: str = (
        "GitHub repository에 새로운 branch를 생성합니다. "
        "repository, branch_name, from_branch(선택) 파라미터가 필요합니다."
    )
    args_schema: type[BaseModel] = GitHubBranchInput

    access_token: str = Field(default="", description="GitHub access token")

    def __init__(self, access_token: str):
        super().__init__(access_token=access_token)

    def _run(
        self,
        repository: str,
        branch_name: str,
        from_branch: str = "main"
    ) -> Dict[str, Any]:
        """
        Branch 생성 실행

        Args:
            repository: GitHub repository (예: username/repo-name)
            branch_name: 생성할 branch 이름
            from_branch: Base branch (기본값: main)

        Returns:
            {
                'success': bool,
                'message': str,
                'branch_url': str (성공시),
                'error': str (실패시)
            }
        """
        try:
            # GitHub 클라이언트 초기화
            g = Github(self.access_token)

            # Repository 가져오기
            repo = g.get_repo(repository)

            # Base branch의 SHA 가져오기
            base_branch = repo.get_branch(from_branch)
            base_sha = base_branch.commit.sha

            # 새 branch 생성
            ref = repo.create_git_ref(
                ref=f"refs/heads/{branch_name}",
                sha=base_sha
            )

            return {
                "success": True,
                "message": f"Branch '{branch_name}' 생성 완료",
                "branch_url": f"https://github.com/{repository}/tree/{branch_name}",
                "ref": ref.ref,
            }

        except GithubException as e:
            if e.status == 422:
                # Branch가 이미 존재
                return {
                    "success": False,
                    "message": f"Branch '{branch_name}'가 이미 존재합니다",
                    "error": str(e),
                }
            else:
                return {
                    "success": False,
                    "message": f"GitHub API 오류: {e.data.get('message', str(e))}",
                    "error": str(e),
                }

        except Exception as e:
            return {
                "success": False,
                "message": f"Branch 생성 실패: {str(e)}",
                "error": str(e),
            }

    async def _arun(self, *args, **kwargs):
        """비동기 실행 (현재는 동기 버전 사용)"""
        return self._run(*args, **kwargs)


def create_github_tool(access_token: str) -> GitHubBranchTool:
    """
    GitHub Tool 생성 팩토리 함수

    Args:
        access_token: GitHub access token

    Returns:
        GitHubBranchTool 인스턴스
    """
    return GitHubBranchTool(access_token=access_token)
