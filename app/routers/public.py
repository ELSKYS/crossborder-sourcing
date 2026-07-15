from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DemandOrder, OrderStatus, StatusLog, generate_order_no
from app.templating import render

router = APIRouter(tags=["public"])
templates: Jinja2Templates  # set from main for compatibility


def _parse_services(raw: list[str] | str | None) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        items = [raw] if raw.strip() else []
    else:
        items = [s.strip() for s in raw if s and str(s).strip()]
    return ",".join(items) if items else None


@router.get("/")
async def home(request: Request):
    return render(request, "index.html")


@router.get("/services")
async def services_page(request: Request):
    return render(request, "services.html")


@router.get("/about")
async def about_page(request: Request):
    return render(request, "about.html")


@router.get("/submit")
async def submit_form(request: Request):
    return render(request, "submit.html", {"error": None, "form": {}, "selected_services": []})


@router.post("/submit")
async def submit_demand(
    request: Request,
    customer_name: str = Form(...),
    customer_phone: str = Form(...),
    company_name: str = Form(""),
    company_country: str = Form(""),
    company_city: str = Form(""),
    job_title: str = Form(""),
    customer_email: str = Form(""),
    customer_wechat: str = Form(""),
    customer_whatsapp: str = Form(""),
    product_name: str = Form(...),
    product_category: str = Form(""),
    product_link: str = Form(""),
    product_brand: str = Form(""),
    product_specs: str = Form(""),
    target_market: str = Form(""),
    quantity: int = Form(1),
    moq_note: str = Form(""),
    budget: str = Form(""),
    currency: str = Form("USD"),
    target_unit_price: str = Form(""),
    preferred_cities: str = Form(""),
    known_suppliers: str = Form(""),
    visit_requirements: str = Form(""),
    video_requirements: str = Form(""),
    timeline: str = Form(""),
    language: str = Form(""),
    destination_country: str = Form(""),
    destination_city: str = Form(""),
    shipping_address: str = Form(""),
    notes: str = Form(""),
    db: Session = Depends(get_db),
):
    form_data = await request.form()
    selected = form_data.getlist("service_types")
    service_types = _parse_services(list(selected))
    t = request.state.t

    form = {
        "customer_name": customer_name,
        "customer_phone": customer_phone,
        "company_name": company_name,
        "company_country": company_country,
        "company_city": company_city,
        "job_title": job_title,
        "customer_email": customer_email,
        "customer_wechat": customer_wechat,
        "customer_whatsapp": customer_whatsapp,
        "product_name": product_name,
        "product_category": product_category,
        "product_link": product_link,
        "product_brand": product_brand,
        "product_specs": product_specs,
        "target_market": target_market,
        "quantity": quantity,
        "moq_note": moq_note,
        "budget": budget,
        "currency": currency,
        "target_unit_price": target_unit_price,
        "preferred_cities": preferred_cities,
        "known_suppliers": known_suppliers,
        "visit_requirements": visit_requirements,
        "video_requirements": video_requirements,
        "timeline": timeline,
        "language": language,
        "destination_country": destination_country,
        "destination_city": destination_city,
        "shipping_address": shipping_address,
        "notes": notes,
    }

    if not customer_name.strip() or not customer_phone.strip() or not product_name.strip():
        return render(
            request,
            "submit.html",
            {
                "error": t("submit.err_required"),
                "form": form,
                "selected_services": selected,
            },
            status_code=400,
        )

    if quantity < 1:
        quantity = 1

    order_no = generate_order_no()
    for _ in range(5):
        if not db.query(DemandOrder).filter(DemandOrder.order_no == order_no).first():
            break
        order_no = generate_order_no()

    # Prefer UI language if form language empty
    lang_pref = language.strip() or getattr(request.state, "lang", "zh")

    order = DemandOrder(
        order_no=order_no,
        company_name=company_name.strip() or None,
        company_country=company_country.strip() or None,
        company_city=company_city.strip() or None,
        customer_name=customer_name.strip(),
        job_title=job_title.strip() or None,
        customer_phone=customer_phone.strip(),
        customer_email=customer_email.strip() or None,
        customer_wechat=customer_wechat.strip() or None,
        customer_whatsapp=customer_whatsapp.strip() or None,
        product_name=product_name.strip(),
        product_category=product_category.strip() or None,
        product_link=product_link.strip() or None,
        product_brand=product_brand.strip() or None,
        product_specs=product_specs.strip() or None,
        target_market=target_market.strip() or None,
        quantity=quantity,
        moq_note=moq_note.strip() or None,
        budget=budget.strip() or None,
        currency=currency.strip() or "USD",
        target_unit_price=target_unit_price.strip() or None,
        service_types=service_types,
        preferred_cities=preferred_cities.strip() or None,
        known_suppliers=known_suppliers.strip() or None,
        visit_requirements=visit_requirements.strip() or None,
        video_requirements=video_requirements.strip() or None,
        timeline=timeline.strip() or None,
        language=lang_pref,
        destination_country=destination_country.strip() or "",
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
            note="request submitted",
        )
    )
    db.commit()
    db.refresh(order)
    return RedirectResponse(url=f"/success/{order.order_no}", status_code=303)


@router.get("/success/{order_no}")
async def submit_success(request: Request, order_no: str, db: Session = Depends(get_db)):
    order = db.query(DemandOrder).filter(DemandOrder.order_no == order_no).first()
    if not order:
        return render(request, "404.html", status_code=404)
    return render(request, "success.html", {"order": order})


@router.get("/track")
async def track_form(request: Request):
    return render(request, "track.html", {"error": None, "order": None, "query": {}})


@router.post("/track")
async def track_order(
    request: Request,
    order_no: str = Form(...),
    customer_phone: str = Form(...),
    db: Session = Depends(get_db),
):
    t = request.state.t
    order_no = order_no.strip().upper()
    phone = customer_phone.strip()
    order = (
        db.query(DemandOrder)
        .filter(DemandOrder.order_no == order_no, DemandOrder.customer_phone == phone)
        .first()
    )
    if not order:
        return render(
            request,
            "track.html",
            {
                "error": t("track.err"),
                "order": None,
                "query": {"order_no": order_no, "customer_phone": phone},
            },
            status_code=404,
        )
    active_quote = next((q for q in order.quotes if q.is_active), None)
    return render(
        request,
        "track.html",
        {
            "error": None,
            "order": order,
            "active_quote": active_quote,
            "query": {"order_no": order_no, "customer_phone": phone},
        },
    )


@router.get("/how-it-works")
async def how_it_works(request: Request):
    return render(request, "how.html")
