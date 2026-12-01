from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database.db import get_db
from database.models import CompanyReport
from ingestion.pdf_parser import extract_text_from_pdf, chunk_text
from llm.kpi_extractor import extract_financial_kpis
from vectorstore.faiss_store import vector_store
from rag.qa_chain import answer_investor_query

router = APIRouter(prefix="/api")

class ChatRequest(BaseModel):
    question: str

def _index_in_background(full_text: str, filename: str):
    chunks = chunk_text(full_text)
    vector_store.add_chunks(chunks, source=filename)

@router.post("/upload")
async def upload_report(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    try:
        content = await file.read()
        full_text = extract_text_from_pdf(content)
        if not full_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

        kpis = extract_financial_kpis(full_text)

        report = CompanyReport(
            filename=file.filename,
            company_name=kpis.get("company_name", "Unknown"),
            fiscal_period=kpis.get("fiscal_period", "N/A"),
            revenue=kpis.get("revenue", "N/A"),
            net_income=kpis.get("net_income", "N/A"),
            ebitda=kpis.get("ebitda", "N/A"),
            eps=kpis.get("eps", "N/A"),
            key_risks=kpis.get("key_risks", ""),
            executive_summary=kpis.get("executive_summary", ""),
        )
        db.add(report)
        db.commit()
        db.refresh(report)

        background_tasks.add_task(_index_in_background, full_text, file.filename)

        return {"message": "Report processed successfully", "report": report}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports")
def list_reports(db: Session = Depends(get_db)):
    return db.query(CompanyReport).order_by(CompanyReport.uploaded_at.desc()).all()

@router.delete("/reports/deduplicate")
def deduplicate_reports(db: Session = Depends(get_db)):
    reports = db.query(CompanyReport).order_by(CompanyReport.uploaded_at.desc()).all()
    seen = set()
    deleted = 0
    for r in reports:
        key = (r.company_name.strip().lower(), r.filename.strip().lower())
        if key in seen:
            db.delete(r)
            deleted += 1
        else:
            seen.add(key)
    db.commit()
    return {"deleted": deleted}

@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(CompanyReport).filter(CompanyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete(report)
    db.commit()
    return {"message": "Deleted"}

@router.post("/chat")
def chat_with_reports(req: ChatRequest):
    try:
        return answer_investor_query(req.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))