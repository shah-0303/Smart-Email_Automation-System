import re
from typing import Tuple, List
from app.models import PriorityLevel, EmailCategory
from app.schemas import EmailAnalysisResult

class EmailClassifierEngine:
    """
    Modular Rule & Heuristic-based NLP Engine for intent detection,
    urgency estimation, entity extraction, and draft response generation.
    """
    
    INTENT_KEYWORDS = {
        EmailCategory.BILLING: [
            "invoice", "payment", "charge", "refund", "receipt", 
            "subscription", "pricing", "billed", "bank", "card", "billing"
        ],
        EmailCategory.SUPPORT: [
            "bug", "crash", "failure", "broken", "trouble", 
            "login problem", "failed", "glitch", "outage", "error"
        ],
        EmailCategory.SALES: [
            "quote", "demo", "enterprise", "purchase", "pricing plan", 
            "discount", "licensing", "sales inquiry"
        ],
        EmailCategory.FEEDBACK: [
            "review", "feedback", "feature request", "suggestion", 
            "improvement"
        ],
        EmailCategory.SPAM: [
            "lottery", "crypto profit", "viagra", "claim reward", 
            "wire transfer", "prince", "urgent funds"
        ]
    }

    URGENCY_KEYWORDS = [
        "immediately", "urgent", "asap", "emergency", "production down",
        "critical", "escalate", "blocking", "outage", "deadline"
    ]

    @classmethod
    def extract_entities(cls, text: str) -> List[str]:
        entities = []
        # Matches formats like INV-2026-09, ORDER-7788, TICKET-992, REF-102, #12345
        ticket_matches = re.findall(
            r"\b(?:TICKET|INV|REF|ORDER)(?:-[0-9A-Za-z]+)+\b|#[0-9]{4,8}\b",
            text,
            re.IGNORECASE
        )
        entities.extend(ticket_matches)
        
        # Extract currency mentions ($120.00, €50, etc.)
        currency_matches = re.findall(r"[\$\€\£]\d+(?:\.\d{2})?", text)
        entities.extend(currency_matches)
        
        # Extract phone numbers
        phone_matches = re.findall(r"\b(?:\+?\d{1,3}[- ]?)?\(?\d{3}\)?[- ]?\d{3}[- ]?\d{4}\b", text)
        entities.extend(phone_matches)
        
        return list(set(entities))

    @classmethod
    def classify_category(cls, text: str) -> EmailCategory:
        text_lower = text.lower()
        scores = {cat: 0 for cat in EmailCategory}

        for cat, keywords in cls.INTENT_KEYWORDS.items():
            for kw in keywords:
                matches = len(re.findall(rf"\b{re.escape(kw)}\b", text_lower))
                scores[cat] += matches

        max_score = max(scores.values())
        if max_score == 0:
            return EmailCategory.INQUIRY

        return max(scores, key=scores.get)

    @classmethod
    def calculate_urgency(cls, text: str, category: EmailCategory) -> Tuple[float, PriorityLevel]:
        text_lower = text.lower()
        score = 0.2

        for kw in cls.URGENCY_KEYWORDS:
            if re.search(rf"\b{re.escape(kw)}\b", text_lower):
                score += 0.25

        exclamations = text.count("!")
        if exclamations >= 2:
            score += 0.15

        if category in [EmailCategory.SUPPORT, EmailCategory.BILLING]:
            score += 0.2
        elif category == EmailCategory.SPAM:
            score = 0.0

        score = min(1.0, round(score, 2))

        if score >= 0.8:
            priority = PriorityLevel.CRITICAL
        elif score >= 0.55:
            priority = PriorityLevel.HIGH
        elif score >= 0.3:
            priority = PriorityLevel.MEDIUM
        else:
            priority = PriorityLevel.LOW

        return score, priority

    @classmethod
    def generate_draft(cls, sender: str, category: EmailCategory, priority: PriorityLevel, entities: List[str]) -> str:
        name_candidate = sender.split("@")[0].replace(".", " ").title()
        ref_context = f" referencing tracking data ({', '.join(entities)})" if entities else ""

        templates = {
            EmailCategory.SUPPORT: (
                f"Hello {name_candidate},\n\n"
                f"Thank you for contacting technical support. We have received your report{ref_context} "
                f"and assigned it priority level {priority.value}.\n\n"
                f"Our engineering team is actively investigating the issue. You can track this thread for further status updates.\n\n"
                f"Best regards,\nSupport Operations Team"
            ),
            EmailCategory.BILLING: (
                f"Hello {name_candidate},\n\n"
                f"Thank you for reaching out to accounts and billing{ref_context}.\n\n"
                f"Your inquiry has been routed to our finance desk. We will review the transaction and get back to you with updated records within 24 hours.\n\n"
                f"Sincerely,\nBilling Department"
            ),
            EmailCategory.SALES: (
                f"Hello {name_candidate},\n\n"
                f"Thanks for your interest in our solutions!\n\n"
                f"Our sales representatives are reviewing your requirements and will reach out shortly to schedule a tailored walkthrough.\n\n"
                f"Warm regards,\nGrowth & Sales Team"
            ),
            EmailCategory.FEEDBACK: (
                f"Hello {name_candidate},\n\n"
                f"Thank you for taking the time to share your feedback. Insights like yours directly guide our product roadmap.\n\n"
                f"Best,\nProduct Management"
            ),
            EmailCategory.SPAM: (
                f"[SYSTEM NOTICE: Auto-reply suppressed for detected spam payload.]"
            ),
            EmailCategory.INQUIRY: (
                f"Hello {name_candidate},\n\n"
                f"Thank you for reaching out to us. We have received your inquiry and a team representative will follow up with complete details shortly.\n\n"
                f"Best regards,\nCustomer Relations Team"
            )
        }

        return templates.get(category, templates[EmailCategory.INQUIRY])

    @classmethod
    def process_email(cls, sender: str, subject: str, body: str) -> EmailAnalysisResult:
        combined_text = f"{subject}\n{body}"
        entities = cls.extract_entities(combined_text)
        category = cls.classify_category(combined_text)
        urgency_score, priority = cls.calculate_urgency(combined_text, category)
        draft = cls.generate_draft(sender, category, priority, entities)

        action_map = {
            EmailCategory.SUPPORT: "Assign to Tier-1/Tier-2 Support Desk",
            EmailCategory.BILLING: "Forward to Finance and Accounts Queue",
            EmailCategory.SALES: "Route to SDR / Account Executive",
            EmailCategory.FEEDBACK: "Log into Product Backlog",
            EmailCategory.SPAM: "Quarantine and Mark for Deletion",
            EmailCategory.INQUIRY: "Route to General Support Desk"
        }

        return EmailAnalysisResult(
            category=category,
            priority=priority,
            urgency_score=urgency_score,
            key_entities=entities,
            suggested_action=action_map.get(category, "Review Manually"),
            draft_response=draft
        )