"""Shared singletons for API routers."""

from fastapi import HTTPException

from ..schemas import Project, TaskState
from ..services import pipeline
from ..services.project_store import ProjectStore
from ..services.task_manager import TaskManager

store = ProjectStore()
tasks = TaskManager(store)


def get_project_or_404(project_id: str) -> Project:
    project = store.get(project_id)
    if project is None:
        raise HTTPException(status_code=404, detail=f"Project not found: {project_id}")
    # The record can outlive the template (an older layout, a cleared tmp/):
    # report it as not prepared, so the UI offers prepare again.
    if project.tasks["prepare"].status == "done" and not pipeline.template_is_prepared(
        project
    ):
        project.tasks["prepare"] = TaskState()
    return project
