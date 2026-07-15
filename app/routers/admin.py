import os
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import COOKIE_NAME, create_access_token, get_current_admin, verify_password
from app.config import get_settings
from app.database import get_db
from app.models import AdminUser, DemandOrder, OrderStatus, Quote, StatusLog
from app.templating import render

router = APIRouter(prefix="/admin", tags=["admin"])
templates: Jinja2Templates  # set from main


@router.get("/login")
async def login_page(request: Request, db: Session = Depends(get_db)):
    if get_current_admin(request, db):
        return RedirectResponse(url="/admin", status_code=303)
    return render(request, "admin/login.html", {"error": None})


@router.post("/login")
async def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    t = request.state.t
    user = db.query(AdminUser).filter(AdminUser.username == username.strip()).first()
    if not user or not verify_password(password, user.password_hash):
        return render(
            request,
            "admin/login.html",
            {"error": t("admin.login_err")},
            status_code=401,
        )
    token = create_access_token(user.username)
    response = RedirectResponse(url="/admin", status_code=303)
    settings = get_settings()
    secure = bool(os.getenv("RAILWAY_ENVIRONMENT"))
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        max_age=settings.session_max_age,
        samesite="lax",
        secure=secure,
    )
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/admin/login", status_code=303)
    response.delete_cookie(COOKIE_NAME)
    return response


@router.get("")
@router.get("/")
async def dashboard(
    request: Request,
    status: str | None = Query(None),
    q: str | None = Query(None),
    db: Session = Depends(get_db),
):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    query = db.query(DemandOrder)
    if status:
        try:
            st = OrderStatus(status)
            query = query.filter(DemandOrder.status == st)
        except ValueError:
            pass
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                DemandOrder.order_no.ilike(like),
                DemandOrder.customer_name.ilike(like),
                DemandOrder.customer_phone.ilike(like),
                DemandOrder.product_name.ilike(like),
                DemandOrder.company_name.ilike(like),
            )
        )
    orders = query.order_by(DemandOrder.created_at.desc()).limit(200).all()

    total = db.query(DemandOrder).count()
    pending = db.query(DemandOrder).filter(DemandOrder.status == OrderStatus.pending).count()
    sourcing = db.query(DemandOrder).filter(DemandOrder.status == OrderStatus.sourcing).count()
    quoted = db.query(DemandOrder).filter(DemandOrder.status == OrderStatus.quoted).count()

    return render(
        request,
        "admin/dashboard.html",
        {
            "admin": admin,
            "orders": orders,
            "filter_status": status or "",
            "filter_q": q or "",
            "stats": {
                "total": total,
                "pending": pending,
                "sourcing": sourcing,
                "quoted": quoted,
            },
        },
    )


@router.get("/orders/{order_id}")
async def order_detail(request: Request, order_id: int, db: Session = Depends(get_db)):
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    order = db.query(DemandOrder).filter(DemandOrder.id == order_id).first()
    if not order:
        return render(request, "404.html", status_code=404)

    return render(
        request,
        "admin/order_detail.html",
        {
            "admin": admin,
            "order": order,
            "message": request.query_params.get("msg"),
        },
    )


@router.post("/orders/{order_id}/status")
async def update_status(
    request: Request,
    order_id: int,
    status: str = Form(...),
    note: str = Form(""),
    admin_notes: str = Form(""),
    deliverable_links: str = Form(""),
    db: Session = Depends(get_db),
):
    t = request.state.t
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    order = db.query(DemandOrder).filter(DemandOrder.id == order_id).first()
    if not order:
        return render(request, "404.html", status_code=404)

    try:
        new_status = OrderStatus(status)
    except ValueError:
        msg = quote(t("admin.msg_bad_status"))
        return RedirectResponse(url=f"/admin/orders/{order_id}?msg={msg}", status_code=303)

    old = order.status
    if old != new_status:
        db.add(
            StatusLog(
                order_id=order.id,
                from_status=old.value if old else None,
                to_status=new_status.value,
                note=note.strip() or None,
            )
        )
        order.status = new_status

    if admin_notes is not None:
        order.admin_notes = admin_notes.strip() or None
    order.deliverable_links = deliverable_links.strip() or None

    db.commit()
    msg = quote(t("admin.msg_saved"))
    return RedirectResponse(url=f"/admin/orders/{order_id}?msg={msg}", status_code=303)


@router.post("/orders/{order_id}/quote")
async def add_quote(
    request: Request,
    order_id: int,
    product_price: float = Form(...),
    shipping_fee: float = Form(0),
    service_fee: float = Form(0),
    other_fee: float = Form(0),
    currency: str = Form("USD"),
    estimated_days: str = Form(""),
    supplier_info: str = Form(""),
    details: str = Form(""),
    set_status_quoted: str = Form("1"),
    db: Session = Depends(get_db),
):
    t = request.state.t
    admin = get_current_admin(request, db)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=303)

    order = db.query(DemandOrder).filter(DemandOrder.id == order_id).first()
    if not order:
        return render(request, "404.html", status_code=404)

    for q in order.quotes:
        q.is_active = 0

    quote_row = Quote(
        order_id=order.id,
        product_price=product_price,
        shipping_fee=shipping_fee or 0,
        service_fee=service_fee or 0,
        other_fee=other_fee or 0,
        currency=currency or "USD",
        estimated_days=estimated_days.strip() or None,
        supplier_info=supplier_info.strip() or None,
        details=details.strip() or None,
        is_active=1,
    )
    db.add(quote_row)

    if set_status_quoted == "1" and order.status not in (
        OrderStatus.confirmed,
        OrderStatus.purchasing,
        OrderStatus.shipped,
        OrderStatus.completed,
        OrderStatus.cancelled,
    ):
        old = order.status
        order.status = OrderStatus.quoted
        db.add(
            StatusLog(
                order_id=order.id,
                from_status=old.value,
                to_status=OrderStatus.quoted.value,
                note="quote submitted",
            )
        )

    db.commit()
    msg = quote(t("admin.msg_quote"))
    return RedirectResponse(url=f"/admin/orders/{order_id}?msg={msg}", status_code=303)
