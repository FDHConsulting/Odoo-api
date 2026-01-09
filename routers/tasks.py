"""
Tasks Router - Project Tasks management
Requires: project Odoo module
"""
import logging
import xmlrpc.client
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Header, Query

from core import verify_api_key, get_odoo_connection, fetch_user_details, ODOO_DB
from models.tasks import TaskCreate, TaskUpdate, TaskResponse

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# TASKS ENDPOINTS
# ============================================================================

@router.get("/todos/", response_model=List[TaskResponse], tags=["Tasks"])
async def list_todos(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    authorization: str = Header(None)
):
    """📋 List all To-Do tasks"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        task_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'search', [[]],
            {'limit': limit, 'offset': offset}
        )
        
        if not task_ids:
            return []
        
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [task_ids],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        # Fetch user details
        all_user_ids = set()
        for t in tasks:
            all_user_ids.update(t.get('user_ids', []))
        user_map = fetch_user_details(models, uid, password, list(all_user_ids))
        
        return [
            TaskResponse(
                id=t['id'],
                name=t.get('name', ''),
                description=str(t.get('description', '') or ''),
                priority=t.get('priority', '0'),
                state=t.get('state', ''),
                assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
                assigned_users=[user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
                created_date=t.get('create_date', ''),
                project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
                is_closed=t.get('is_closed'),
                is_todo=t.get('project_id') is False,
            )
            for t in tasks
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@router.get("/todos/search", tags=["Tasks"])
async def search_todos(
    name: Optional[str] = Query(None, description="Search by name (LIKE)"),
    user_login: Optional[str] = Query(None, description="Filter by user login"),
    user_name: Optional[str] = Query(None, description="Filter by user name"),
    state: Optional[str] = Query(None, description="Filter by state"),
    limit: int = Query(50, ge=1, le=1000),
    authorization: str = Header(None)
):
    """🔍 Search tasks with filters"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        # Build domain
        domain = []
        
        if name:
            domain.append(('name', 'ilike', name))
        if state:
            domain.append(('state', '=', state))
        
        # User filter (requires sub-query)
        if user_login or user_name:
            user_domain = []
            if user_login:
                user_domain.append(('login', 'ilike', user_login))
            if user_name:
                user_domain.append(('name', 'ilike', user_name))
            
            user_ids = models.execute_kw(
                ODOO_DB, uid, password,
                'res.users', 'search', [user_domain]
            )
            if user_ids:
                domain.append(('user_ids', 'in', user_ids))
            else:
                return []  # No matching users
        
        task_ids = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'search', [domain],
            {'limit': limit, 'order': 'create_date desc'}
        )
        
        if not task_ids:
            return []
        
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [task_ids],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        # Fetch user details
        all_user_ids = set()
        for t in tasks:
            all_user_ids.update(t.get('user_ids', []))
        user_map = fetch_user_details(models, uid, password, list(all_user_ids))
        
        return [
            {
                "id": t['id'],
                "name": t.get('name', ''),
                "description": str(t.get('description', '') or ''),
                "priority": t.get('priority', '0'),
                "state": t.get('state', ''),
                "assigned_to": t.get('user_ids', [None])[0] if t.get('user_ids') else None,
                "assigned_users": [user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
                "created_date": t.get('create_date', ''),
                "project_id": t.get('project_id'),
                "is_closed": t.get('is_closed'),
                "is_todo": t.get('project_id') is False,
            }
            for t in tasks
        ]
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@router.get("/todos/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def get_todo(task_id: int, authorization: str = Header(None)):
    """📄 Get a specific task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        if not tasks:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        t = tasks[0]
        user_map = fetch_user_details(models, uid, password, t.get('user_ids', []))
        
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            assigned_users=[user_map.get(uid) for uid in t.get('user_ids', []) if uid in user_map],
            created_date=t.get('create_date', ''),
            project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
            is_closed=t.get('is_closed'),
            is_todo=t.get('project_id') is False,
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=500, detail=f"Odoo error: {e.faultString}")


@router.post("/todos/", response_model=TaskResponse, tags=["Tasks"])
async def create_todo(task: TaskCreate, authorization: str = Header(None)):
    """✅ Create a new task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        vals = {
            'name': task.name,
            'description': task.description or "",
            'priority': task.priority or "0",
        }
        
        if task.assigned_to:
            vals['user_ids'] = [(6, 0, [task.assigned_to])]
        
        task_id = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'create', [vals]
        )
        
        logger.info(f"✅ Task created: ID {task_id}")
        
        # Read back
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids']}
        )
        
        t = tasks[0]
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            created_date=t.get('create_date', ''),
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@router.put("/todos/{task_id}", response_model=TaskResponse, tags=["Tasks"])
async def update_todo(task_id: int, task: TaskUpdate, authorization: str = Header(None)):
    """✏️ Update a task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        vals = {}
        if task.name is not None:
            vals['name'] = task.name
        if task.description is not None:
            vals['description'] = task.description
        if task.priority is not None:
            vals['priority'] = task.priority
        if task.state is not None:
            vals['state'] = task.state
        if task.assigned_to is not None:
            vals['user_ids'] = [(6, 0, [task.assigned_to])]
        
        if not vals:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        result = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'write', [[task_id], vals]
        )
        
        if not result:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        logger.info(f"✅ Task {task_id} updated")
        
        # Read back
        tasks = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'read', [[task_id]],
            {'fields': ['name', 'description', 'priority', 'create_date', 'state', 'user_ids', 'project_id', 'is_closed']}
        )
        
        t = tasks[0]
        return TaskResponse(
            id=t['id'],
            name=t.get('name', ''),
            description=str(t.get('description', '') or ''),
            priority=t.get('priority', '0'),
            state=t.get('state', ''),
            assigned_to=t.get('user_ids', [None])[0] if t.get('user_ids') else None,
            created_date=t.get('create_date', ''),
            project_id=t.get('project_id') if isinstance(t.get('project_id'), list) else None,
            is_closed=t.get('is_closed'),
            is_todo=t.get('project_id') is False,
        )
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")


@router.delete("/todos/{task_id}", tags=["Tasks"])
async def delete_todo(task_id: int, authorization: str = Header(None)):
    """🗑️ Delete a task"""
    creds = verify_api_key(authorization)
    models, uid, password = get_odoo_connection(creds)
    
    try:
        result = models.execute_kw(
            ODOO_DB, uid, password,
            'project.task', 'unlink', [[task_id]]
        )
        
        if not result:
            raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
        
        logger.info(f"✅ Task {task_id} deleted")
        return {"success": True, "message": f"Task {task_id} deleted"}
    except xmlrpc.client.Fault as e:
        raise HTTPException(status_code=400, detail=f"Odoo error: {e.faultString}")
