from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime, timezone
from database.db import Base

class CompanyReport(Base):
    __tablename__ = "company_reports"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, index=True)
    company_name = Column(String, index=True)
    fiscal_period = Column(String)
    revenue = Column(String)
    net_income = Column(String)
    ebitda = Column(String)
    eps = Column(String)
    key_risks = Column(Text)
    executive_summary = Column(Text)
    uploaded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))