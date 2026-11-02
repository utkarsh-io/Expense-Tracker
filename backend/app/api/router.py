from fastapi import APIRouter

from app.api.routes.activity import router as activity_router
from app.api.routes.attachments import router as attachments_router
from app.api.routes.auth import router as auth_router
from app.api.routes.balances import router as balances_router
from app.api.routes.expenses import catalog_router as expense_categories_router
from app.api.routes.expenses import router as expenses_router
from app.api.routes.groups import router as groups_router
from app.api.routes.health import router as health_router
from app.api.routes.invites import router as invites_router
from app.api.routes.memberships import router as memberships_router
from app.api.routes.recurring import router as recurring_router
from app.api.routes.settlements import router as settlements_router
from app.api.routes.summaries import router as summaries_router
from app.api.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(attachments_router)
api_router.include_router(activity_router)
api_router.include_router(groups_router)
api_router.include_router(invites_router)
api_router.include_router(expense_categories_router)
api_router.include_router(expenses_router)
api_router.include_router(recurring_router)
api_router.include_router(balances_router)
api_router.include_router(settlements_router)
api_router.include_router(summaries_router)
api_router.include_router(memberships_router)
