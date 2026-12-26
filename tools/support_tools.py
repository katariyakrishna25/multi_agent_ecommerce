import json
import uuid
from langchain_core.tools import tool
from backend.mysql_db import get_mysql_cursor

POLICIES = {
    "return": {
        "window_days": 7,
        "conditions": [
            "Item unused, unwashed, with original tags and packaging.",
            "Final-sale or hygiene-restricted items are not eligible unless damaged/defective.",
        ],
    },
    "refund": {
        "method": "Original payment method (or store credit if chosen)",
        "tat_business_days": "5–7 business days after QC pass",
        "cod_note": "UPI/bank transfer details required after pickup verification.",
    },
    "shipping": {
        "dispatch_hours": "24–48 business hours",
        "delivery_eta_days": "3–7 business days (metro faster, remote pin codes may take longer)",
        "tracking_note": "Order status/tracking ke liye order_agent ya order ID use karein.",
    },
    "damaged_or_missing": {
        "action": "Create support escalation with order ID, unboxing photos/video, and issue type.",
        "sla_hours": 24,
    },
}


@tool
def get_support_policy(topic: str = "all") -> str:
    """Return e-commerce return, refund, shipping, or damaged-item policies as JSON."""
    key = (topic or "all").strip().lower()
    if key in POLICIES:
        return json.dumps({key: POLICIES[key]})
    return json.dumps(POLICIES)


@tool
def draft_support_ticket(
    order_id: str,
    issue_type: str,
    summary: str,
) -> str:
    """Persist a customer support escalation draft into MySQL support_tickets."""
    clean_order_id = order_id.strip()
    clean_issue = issue_type.strip().lower()
    clean_summary = summary.strip()
    ticket_code = f"TKT-{uuid.uuid4().hex[:8].upper()}"

    with get_mysql_cursor(dictionary=True) as (cursor, conn):
        cursor.execute(
            """
            INSERT INTO support_tickets (
                ticket_code, order_code, issue_type, summary, status, sla_hours
            )
            VALUES (%s, %s, %s, %s, 'drafted_for_review', 24)
            """,
            (ticket_code, clean_order_id, clean_issue, clean_summary),
        )
        conn.commit()

    return json.dumps(
        {
            "ticket_code": ticket_code,
            "status": "drafted_for_review",
            "order_id": clean_order_id,
            "issue_type": clean_issue,
            "summary": clean_summary,
            "sla_hours": 24,
        }
    )