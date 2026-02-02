from typing import Optional
from fastapi import APIRouter, Request, Depends
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session, select, func
from datetime import datetime, timedelta, time

from app.core.database import get_db
from app.core.security import get_current_user_optional
from app.models.company import Company
from app.models.logs import TokenUsageLog
from app.models.document import SourceDocument
from app.models.user import User

router = APIRouter(tags=["Dashboard"])
templates = Jinja2Templates(directory="app/templates")

@router.get("/dashboard")
def dashboard_view(
    request: Request, 
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    company_filter: Optional[str] = None,
    model_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)

    companies = db.exec(select(Company.id, Company.name).order_by(Company.name)).all()
    
    clean_company_id = None
    if company_filter and company_filter.strip():
        try:
            clean_company_id = int(company_filter)
        except ValueError:
            clean_company_id = None

    if not clean_company_id and companies:
        clean_company_id = companies[0].id

    today = datetime.utcnow().date()
    
    if start_date:
        start_val = datetime.strptime(start_date, "%Y-%m-%d").date()
    else:
        start_val = today - timedelta(days=30)

    if end_date:
        end_val = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        end_val = today

    query_start = datetime.combine(start_val, time.min)
    query_end = datetime.combine(end_val, time.max)

    clean_model_id = None
    if model_filter and model_filter.strip():
        clean_model_id = model_filter

    log_filters = [
        TokenUsageLog.timestamp >= query_start,
        TokenUsageLog.timestamp <= query_end
    ]
    if clean_company_id:
        log_filters.append(TokenUsageLog.company_id == clean_company_id)
    if clean_model_id:
        log_filters.append(TokenUsageLog.model_id == clean_model_id)

    doc_filters = [
        SourceDocument.created_at >= query_start,
        SourceDocument.created_at <= query_end
    ]
    if clean_company_id:
        doc_filters.append(SourceDocument.company_id == clean_company_id)

    total_docs = db.exec(
        select(func.count(SourceDocument.id))
        .where(*doc_filters)
    ).one()
    
    token_stats = db.exec(
        select(
            func.sum(TokenUsageLog.input_tokens),
            func.sum(TokenUsageLog.output_tokens),
            func.count(TokenUsageLog.id)
        ).where(*log_filters)
    ).first()
    
    total_input = token_stats[0] or 0
    total_output = token_stats[1] or 0
    total_questions = token_stats[2] or 0

    model_data = db.exec(
        select(
            TokenUsageLog.model_id, 
            func.sum(TokenUsageLog.input_tokens), 
            func.sum(TokenUsageLog.output_tokens)
        )
        .where(*log_filters)
        .group_by(TokenUsageLog.model_id)
    ).all()
    
    graph_labels = []
    input_values = []
    output_values = []
    total_values = []

    for row in model_data:
        graph_labels.append(row[0])
        inp = row[1] or 0
        out = row[2] or 0
        input_values.append(inp)
        output_values.append(out)
        total_values.append(inp + out)

    all_models = db.exec(select(TokenUsageLog.model_id).distinct()).all()

    return templates.TemplateResponse(
        "dashboard.html", 
        {
            "request": request,
            "stats": {
                "docs": total_docs,
                "input_tokens": total_input,
                "output_tokens": total_output,
                "total_questions": total_questions
            },
            "filters": {
                "start_date": start_val.strftime("%Y-%m-%d"),
                "end_date": end_val.strftime("%Y-%m-%d"),
                "company_id": clean_company_id,
                "model_id": clean_model_id
            },
            "dropdowns": {
                "companies": companies,
                "models": all_models
            },
            "chart_data": {
                "labels": graph_labels,
                "input": input_values,
                "output": output_values,
                "total": total_values
            },
            "user": current_user 
        }
    )


@router.get("/companies")
def companies_view(
    request: Request, 
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)

    companies = db.exec(select(Company).order_by(Company.created_at.desc())).all()
    companies_data = [c.model_dump(mode='json') for c in companies]

    return templates.TemplateResponse(
        "company_list.html",
        {
            "request": request,
            "companies_list": companies_data,
            "user": current_user
        }
    )

@router.get("/documents")
def documents_view(
    request: Request, 
    company_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    if not current_user:
        return RedirectResponse(url="/login", status_code=302)

    query = (
        select(SourceDocument, Company)
        .join(Company, SourceDocument.company_id == Company.id)
        .order_by(SourceDocument.created_at.desc())
    )

    clean_company_id = None
    if company_filter and company_filter.strip():
        try:
            clean_company_id = int(company_filter)
            query = query.where(SourceDocument.company_id == clean_company_id)
        except ValueError:
            pass

    results = db.exec(query).all()
    
    documents_list = []
    for doc, company in results:
        documents_list.append({
            "id": doc.id,
            "display_name": doc.display_name,
            "status": doc.status,
            "error_message": doc.error_message,
            "company_name": company.name,
            "company_id": company.id,
            "created_at": doc.created_at.isoformat() 
        })

    all_companies = db.exec(select(Company).order_by(Company.name)).all()

    return templates.TemplateResponse(
        "document_list.html",
        {
            "request": request, 
            "documents_list": documents_list,
            "companies_list": all_companies,
            "user": current_user,
            "current_filter": clean_company_id
        }
    )

@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})