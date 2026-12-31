from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Employee, Issue
from app.schemas.issue import (
    CommentCreate,
    IssueCreate,
    IssueDetail,
    IssueRead,
    IssueUpdate,
    MemberRead,
)
from app.security import get_current_user
from app.services import ConflictError, InvalidDataError, NotFoundError
from app.services.issue_service import (
    add_comment,
    can_open_issue,
    create_issue,
    get_issue,
    list_issues,
    reopen_issue,
    update_issue,
)
from app.services.project_service import get_project, get_project_members, is_project_member


router = APIRouter(tags=["issues"])


def check_member(db: Session, project_id: int, user: Employee) -> None:
    """The project routes below call this first. Routes for one issue use load_issue."""
    try:
        get_project(db, project_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    if not is_project_member(db, project_id, user):
        raise HTTPException(status_code=403, detail="You are not a member of this project")


def load_issue(db: Session, issue_id: int, user: Employee) -> Issue:
    try:
        issue = get_issue(db, issue_id)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    if not can_open_issue(db, issue, user):
        raise HTTPException(status_code=403, detail="You do not have access to this issue")
    return issue


def issue_detail(db: Session, issue: Issue, user: Employee) -> IssueDetail:
    detail = IssueDetail.model_validate(issue)
    detail.is_project_member = is_project_member(db, issue.project_id, user)
    # Employees may only see their own tasks, so hide the title of other tasks.
    if user.role != "admin" and issue.task and issue.task.assignee_id != user.id:
        detail.task_title = None
    return detail


@router.get("/projects/{project_id}/members", response_model=list[MemberRead])
def get_members(project_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    check_member(db, project_id, user)
    return get_project_members(db, project_id)


@router.get("/projects/{project_id}/issues", response_model=list[IssueRead])
def get_project_issues(
    project_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)
):
    check_member(db, project_id, user)
    return list_issues(db, project_id)


@router.post(
    "/projects/{project_id}/issues",
    response_model=IssueDetail,
    status_code=status.HTTP_201_CREATED,
)
def raise_issue(
    project_id: int,
    data: IssueCreate,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    check_member(db, project_id, user)
    if data.assignee_id is not None and user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admins can assign issues")
    try:
        return issue_detail(db, create_issue(db, project_id, data, user), user)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except InvalidDataError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.get("/issues/{issue_id}", response_model=IssueDetail)
def get_one_issue(issue_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    return issue_detail(db, load_issue(db, issue_id, user), user)


@router.patch("/issues/{issue_id}", response_model=IssueDetail)
def edit_issue(
    issue_id: int,
    data: IssueUpdate,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    issue = load_issue(db, issue_id, user)
    if user.role != "admin":
        if "assignee_id" in data.model_fields_set:
            raise HTTPException(status_code=403, detail="Only admins can assign issues")
        if issue.assignee_id != user.id:
            raise HTTPException(status_code=403, detail="Only the assignee or an admin can change the status")
    try:
        return issue_detail(db, update_issue(db, issue, data, user), user)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except InvalidDataError as error:
        raise HTTPException(status_code=422, detail=str(error))


@router.post("/issues/{issue_id}/reopen", response_model=IssueDetail)
def reopen(issue_id: int, db: Session = Depends(get_db), user: Employee = Depends(get_current_user)):
    issue = load_issue(db, issue_id, user)
    if user.role != "admin" and user.id not in (issue.reporter_id, issue.assignee_id):
        raise HTTPException(status_code=403, detail="Only the reporter, the assignee or an admin can reopen this")
    try:
        return issue_detail(db, reopen_issue(db, issue, user), user)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post(
    "/issues/{issue_id}/comments",
    response_model=IssueDetail,
    status_code=status.HTTP_201_CREATED,
)
def comment(
    issue_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    issue = load_issue(db, issue_id, user)
    try:
        return issue_detail(db, add_comment(db, issue, data.body, user), user)
    except ConflictError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
