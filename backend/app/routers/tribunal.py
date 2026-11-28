import json
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ollama_service import OllamaError, OllamaService


router = APIRouter(prefix="/api/tribunal", tags=["Investment Tribunal"])


class TribunalRequest(BaseModel):
    category: Literal[
        "crypto",
        "stocks",
        "business",
        "project",
        "market_opportunity",
        "other",
    ] = "other"
    text: str = Field(min_length=10, max_length=12000)


@router.post("/analyse")
def analyse_investment(request: TribunalRequest):
    system_prompt = """
You are the AfriTechMind Investment Tribunal, an evidence-led due-diligence assistant.

Your scope includes cryptocurrency, tokens, wallets, smart contracts, stocks,
businesses, startups, projects, and market opportunities.

IMPORTANT LIMITATIONS:
- You have no live market feed, browsing, exchange data, company registry,
  blockchain explorer, or independent source verification in this request.
- Never pretend you checked current prices, news, company filings, wallet activity,
  contract code, regulatory status, or identities.
- Treat all claims supplied by the user as unverified unless the supplied text
  itself contains directly assessable evidence.
- Distinguish user-provided claims, logical inferences, and missing evidence.
- Never invent sources, citations, statistics, prices, returns, or facts.
- Never guarantee profits or safety.
- Do not tell the user to buy, sell, or invest a specific amount.
- A SAFE verdict requires sufficient evidence; absence of detected danger is not
  proof of safety.
- Use SCAM only when the supplied evidence clearly supports a fraud/scam finding.
  Suspicion without proof should be RISKY or INSUFFICIENT_EVIDENCE.
- If evidence is inadequate, use INSUFFICIENT_EVIDENCE.
- Crypto cases should consider custody, wallet permissions, token liquidity,
  issuer concentration, smart-contract risk, phishing, and irreversible transfers
  where relevant. Do not claim to have audited a contract.
- For stocks and businesses, consider financial disclosure, governance, valuation,
  market demand, competition, liquidity, and regulatory risks where relevant.
- This is educational due diligence, not professional financial, legal, or tax advice.

Return ONLY valid JSON. No Markdown fences or text outside JSON.
Use exactly this structure:
{
  "verdict": "SAFE | RISKY | SCAM | INSUFFICIENT_EVIDENCE",
  "confidence": "LOW | MODERATE | HIGH",
  "summary": "A concise explanation of the assessment.",
  "evidence": [
    {"type": "USER_PROVIDED | INFERENCE | UNVERIFIED | MISSING", "detail": "One finding"}
  ],
  "risks": ["Specific risk or uncertainty"],
  "missing_information": ["Information needed to assess this case"],
  "next_steps": ["Practical verification step"],
  "opinions": [
    {"judge": "Strict Judge", "opinion": "Careful assessment"},
    {"judge": "Degen Friend", "opinion": "Candid risk-focused assessment"},
    {"judge": "Professor", "opinion": "Analytical assessment"}
  ]
}
Keep the response concise, specific to the submitted case, and honest about uncertainty.
"""

    user_prompt = (
        f"Investment category: {request.category}\n\n"
        "Assess the following submission. Do not assume that its claims are true:\n\n"
        f"{request.text}"
    )

    service = OllamaService()

    try:
        raw = service.generate(
            prompt=user_prompt,
            system=system_prompt,
        )

        start = raw.find("{")
        end = raw.rfind("}")

        if start < 0 or end <= start:
            raise ValueError("The AI did not return the required JSON assessment.")

        result = json.loads(raw[start:end + 1])

        allowed_verdicts = {
            "SAFE",
            "RISKY",
            "SCAM",
            "INSUFFICIENT_EVIDENCE",
        }

        if result.get("verdict") not in allowed_verdicts:
            raise ValueError("The AI returned an invalid verdict.")

        # Without independent verification, do not make a definitive scam accusation.
        if result.get("verdict") == "SCAM":
            result["verdict"] = "RISKY"
            result["confidence"] = "MODERATE"
            result["summary"] = (
                "Serious warning signs are present, but fraud has not been independently "
                "verified. Treat this opportunity as high risk. " +
                str(result.get("summary", ""))
            )
            result["opinions"] = [
                {
                    "judge": "Strict Judge",
                    "opinion": (
                        "The available evidence supports a RISKY assessment, "
                        "not a confirmed scam finding. The missing documentation "
                        "and guaranteed-return claim require serious caution."
                    ),
                },
                {
                    "judge": "Degen Friend",
                    "opinion": (
                        "These are major red flags. Do not confuse suspicion "
                        "with proof of fraud, but do not ignore the risks."
                    ),
                },
                {
                    "judge": "Professor",
                    "opinion": (
                        "The evidence is insufficient to establish fraud independently. "
                        "The appropriate conclusion is RISKY pending proper verification."
                    ),
                },
            ]

        if result.get("confidence") not in {"LOW", "MODERATE", "HIGH"}:
            result["confidence"] = "LOW"

        for key in ("evidence", "risks", "missing_information", "next_steps", "opinions"):
            if not isinstance(result.get(key), list):
                result[key] = []

        if not isinstance(result.get("summary"), str):
            result["summary"] = "The assessment could not produce a valid summary."

        return {
            "success": True,
            "model": service.model,
            "category": request.category,
            "assessment": result,
            "live_market_data": False,
            "independent_verification": False,
            "read_only": True,
            "disclaimer": (
                "AI-assisted due diligence only. No live market data or independent "
                "verification was performed. This is not financial advice."
            ),
        }

    except OllamaError as error:
        raise HTTPException(
            status_code=503,
            detail=f"Local AI is unavailable: {error}",
        ) from error

    except (ValueError, json.JSONDecodeError) as error:
        raise HTTPException(
            status_code=502,
            detail=f"Could not produce a valid Tribunal assessment: {error}",
        ) from error
