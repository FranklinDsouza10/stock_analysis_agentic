import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agents.data_provider import StockDataProvider
from agents.fundamental_analysis import FundamentalAnalysisAgent
from agents.recent_developments import RecentDevelopmentsAgent
from agents.sector_outlook import SectorOutlookAgent
from agents.competitor_benchmarking import CompetitorBenchmarkingAgent
from agents.future_outlook import FutureOutlookAgent
from agents.financial_due_diligence import FinancialDueDiligenceAgent

app = FastAPI(title="Stock Analysis Agents API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalysisResponse(BaseModel):
    stock_name: str
    results: list[dict]
    errors: list[str] = []


@app.get("/api/analyze", response_model=AnalysisResponse)
async def analyze_stock(stock_name: str = Query(..., description="Stock ticker or company name")):
    provider = StockDataProvider(stock_name.upper().strip())

    # Pre-fetch stock data in a thread (all agents share this one fetch)
    try:
        await asyncio.to_thread(provider.info)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch stock data: {e}")

    agents = [
        FundamentalAnalysisAgent(provider),
        RecentDevelopmentsAgent(provider),
        SectorOutlookAgent(provider),
        CompetitorBenchmarkingAgent(provider),
        FutureOutlookAgent(provider),
        FinancialDueDiligenceAgent(provider),
    ]

    results = []
    errors = []
    for agent in agents:
        try:
            result = await agent.analyze()
            results.append(result)
        except Exception as e:
            errors.append(f"{agent.__class__.__name__}: {e}")
            results.append({
                "agent": agent.__class__.__name__.replace("Agent", "").replace("_", " ").title(),
                "summary": f"Analysis not available for {stock_name}",
                "error": str(e),
            })

    return AnalysisResponse(stock_name=stock_name, results=results, errors=errors)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
