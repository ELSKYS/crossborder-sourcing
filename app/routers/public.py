from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DemandOrder, OrderStatus, StatusLog, generate_order_no

router = APIRouter(tags=["public"])
templates: Jinja2Templates  # set from main


@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/submit", response_class=HTMLResponse)
async def submit_form(request: Request):
    return templates.TemplateResponse(
        "submit.html",
        {"request": request, "error": None, "form": {}},
    )


@router.post("/submit", response_class=HTMLResponse)
async def submit_demand(
    request: Request,
    customer_name: str = Form(...),
    customer_phone: str = Form(...),
    customer_email: str = Form(""),
    customer_wechat: str = Form(""),
    customer_whatsapp: str = Form(""),
    product_name: str = Form(...),
    product_link: str = Form(""),
    product_brand: str = Form(""),
    product_specs: str = Form(""),
    quantity: int = Form(1),
    budget: str = Form(""),
    currency: str = Form("CNY"),
    destination_country: str = Form("中国"),
    destination_city: str = Form(""),
    shipping_address: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    form = {
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "customer_email": customer_email,
        "customer_wechat": customer_wechat,
        "customer_whatsapp": customer_whatsapp,
        "product_name": product_name,
        "product_link": product_link,
        "product_brand": product_brand,
        "product_specs": product_specs,
        "quantity": quantity,
        "budget": budget,
        "currency": currency,
        "destination_country": destination_country,
        "destination_city": destination_city,
        "shipping_address": shipping_address,
        "notes": notes,
    }

    if not customer_name.strip() or not customer_phone.strip() or not product_name.strip():
        return templates.TemplateResponse(
            "submit.html",
            {"request": request, "error": "请填写姓名、联系电话和商品名称。", "form": form},
            status_code=400,
        )

    if quantity < 1:
        quantity = 1

    order_no = generate_order_no()
    # rare collision retry
    for _ in range(5):
        if not db.query(DemandOrder).filter(DemandOrder.order_no == order_no).first():
            break
        order_no = generate_order_no()

    order = DemandOrder(
        order_no=order_no,
        customer_name=customer_name.strip(),
        customer_phone=customer_phone.strip(),
        customer_email=customer_email.strip() or None,
        customer_wechat=customer_wechat.strip() or None,
        customer_whatsapp=customer_whatsapp.strip() or None,
        product_name=product_name.strip(),
        product_link=product_link.strip() or None,
        product_brand=product_brand.strip() or None,
        product_specs=product_specs.strip() or None,
        quantity=quantity,
        budget=budget.strip() or None,
        currency=currency.strip() or "CNY",
        destination_country=destination_country.strip() or "中国",
        destination_city=destination_city.strip() or None,
        shipping_address=shipping_address.strip() or None,
        notes=notes.strip() or None,
        status=OrderStatus.pending,
    )
    db.add(order)
    db.flush()
    db.add(
        StatusLog(
            order_id=order.id,
            from_status=None,
            to_status=OrderStatus.pending.value,
            note="客户提交需求",
        )
    )
    db.commit()
    db.refresh(order)

    return RedirectResponse(url=f"/success/{order.order_no}", status_code=303)


@router.get("/success/{order_no}", response_class=HTMLResponse)
async def submit_success(request: Request, order_no: str, db: Session = Depends(get_db)):
    order = db.query(DemandOrder).filter(DemandOrder.order_no == order_no).first()
    if not order:
        return templates.TemplateResponse("404.html", {"request": request}, status_code=404)
    return templates.TemplateResponse(
        "success.html",
        {"request": request, "order": order},
    )


@router.get("/track", response_class=HTMLResponse)
async def track_form(request: Request):
    return templates.TemplateResponse(
        "track.html",
        {"request": request, "error": None, "order": None, "query": {}},
    )


@router.post("/track", response_class=HTMLResponse)
async def track_order(
    request: Request,
    order_no: str = Form(...),
    customer_phone: str = Form(...),
    db: Session = Depends(get_db),
):
    order_no = order_no.strip().upper()
    phone = customer_phone.strip()
    order = (
        db.query(DemandOrder)
        .filter(DemandOrder.order_no == order_no, DemandOrder.customer_phone == phone)
        .first()
    )
    if not order:
        return templates.TemplateResponse(
            "track.html",
            {
                "request": request,
                "error": "未找到订单，请核对订单号与手机号是否正确。",
                "order": None,
                "query": {"order_no": order_no, "customer_phone": phone},
            },
            status_code=404,
        )
    active_quote = next((q for q in order.quotes if q.is_active), None)
    return templates.TemplateResponse(
        "track.html",
        {
            "request": request,
            "error": None,
            "order": order,
            "active_quote": active_quote,
            "query": {"order_no": order_no, "customer_phone": phone},
        },
    )


@router.get("/how-it-works", response_class=HTMLResponse)
async def how_it_works(request: Request):
    return templates.TemplateResponse("how.html", {"request": request})
