"""
Intent recognition and NLP processing for the chatbot.
Uses keyword matching and pattern recognition.
"""

import re
from enum import Enum


class Intent(Enum):
    GREET = "greet"
    GOODBYE = "goodbye"
    HELP = "help"

    # Room intents
    CHECK_AVAILABILITY = "check_availability"
    ROOM_INFO = "room_info"
    ROOM_TYPES = "room_types"
    ROOM_RATES = "room_rates"

    # Reservation intents
    MAKE_RESERVATION = "make_reservation"
    VIEW_RESERVATION = "view_reservation"
    CANCEL_RESERVATION = "cancel_reservation"
    MODIFY_RESERVATION = "modify_reservation"
    SEARCH_RESERVATION = "search_reservation"
    LIST_RESERVATIONS = "list_reservations"

    # Check-in / Check-out intents
    CHECK_IN = "check_in"
    CHECK_OUT = "check_out"
    CHECK_IN_INFO = "check_in_info"
    CHECK_OUT_INFO = "check_out_info"

    # Payment intents
    PAYMENT_METHODS = "payment_methods"
    MAKE_PAYMENT = "make_payment"
    PAYMENT_STATUS = "payment_status"
    VIEW_PAYMENTS = "view_payments"

    # Registration card intents
    VIEW_REG_CARD = "view_reg_card"
    CREATE_REG_CARD = "create_reg_card"

    # Invoice intents
    VIEW_INVOICE = "view_invoice"
    GENERATE_BILL = "generate_bill"
    LIST_INVOICES = "list_invoices"

    # Guest intents
    REGISTER_GUEST = "register_guest"
    FIND_GUEST = "find_guest"

    # Service intents
    ADD_SERVICE = "add_service"

    # General
    HOTEL_INFO = "hotel_info"
    UNKNOWN = "unknown"


# ── Keyword patterns mapped to intents ───────────────────────────────

INTENT_PATTERNS = {
    Intent.GREET: [
        r'\b(hi|hello|hey|good\s*(morning|afternoon|evening)|greetings|howdy|welcome)\b'
    ],
    Intent.GOODBYE: [
        r'\b(bye|goodbye|see\s*you|farewell|exit|quit|end|thank\s*you|thanks)\b'
    ],
    Intent.HELP: [
        r'\b(help|assist|support|what\s*can\s*you\s*do|commands|menu|options|guide)\b'
    ],

    # ── Rooms ────────────────────────────────────────────────
    Intent.CHECK_AVAILABILITY: [
        r'\b(available|availability|vacant|free)\b.*\b(room|suite|penthouse)?\b',
        r'\b(room|suite)\b.*\b(available|availability|free|vacant)\b',
        r'\bcheck\s*(room)?\s*availability\b',
        r'\bany\s*rooms?\b',
    ],
    Intent.ROOM_INFO: [
        r'\b(room)\b.*\b(info|detail|about|describe|description)\b',
        r'\b(info|detail|about)\b.*\b(room)\b',
        r'\broom\s*\d{3}\b',
        r'\btell\b.*\babout\b.*\broom\b',
    ],
    Intent.ROOM_TYPES: [
        r'\b(room\s*type|types?\s*of\s*room|categories|room\s*categories)\b',
        r'\bwhat\s*(kind|type)s?\b.*\brooms?\b',
    ],
    Intent.ROOM_RATES: [
        r'\b(rate|price|cost|tariff|pricing|charge)\b.*\b(room|suite|stay|night)?\b',
        r'\b(room|suite|stay|night)\b.*\b(rate|price|cost|tariff)\b',
        r'\bhow\s*much\b.*\b(room|night|stay)\b',
    ],

    # ── Reservations ─────────────────────────────────────────
    Intent.MAKE_RESERVATION: [
        r'\b(make|create|new|book|place)\b.*\b(reservation|booking|book)\b',
        r'\b(reserv|book)\b.*\b(room|suite)\b',
        r'\bi\s*(want|need|would\s*like)\s*to\s*(book|reserve)\b',
        r'\bbook\s*a\s*room\b',
    ],
    Intent.VIEW_RESERVATION: [
        r'\b(view|show|see|get|check|look\s*up|find|fetch|display|pull\s*up)\b.*\b(reservation|booking)\b',
        r'\b(reservation|booking)\b.*\b(detail|info|status)\b',
        r'\bres[-\s]?\d+\b',
    ],
    Intent.CANCEL_RESERVATION: [
        r'\b(cancel|delete|remove)\b.*\b(reservation|booking)\b',
    ],
    Intent.MODIFY_RESERVATION: [
        r'\b(modify|change|update|edit|alter|amend)\b.*\b(reservation|booking)\b',
    ],
    Intent.SEARCH_RESERVATION: [
        r'\b(search|find|lookup|look\s*up)\b.*\b(reservation|booking|guest)\b',
    ],
    Intent.LIST_RESERVATIONS: [
        r'\b(list|all|show\s*all|display\s*all)\b.*\b(reservation|booking)s?\b',
    ],

    # ── Check-in / Check-out ─────────────────────────────────
    Intent.CHECK_IN: [
        r'\b(process|do|perform|start)\b.*\bcheck[\s-]?in\b',
        r'\bcheck[\s-]?in\b.*\b(guest|room|now|process)\b',
        r'\bcheckin\b',
        r'\bi\s*want\s*to\s*check[\s-]?in\b',
    ],
    Intent.CHECK_OUT: [
        r'\b(process|do|perform|start)\b.*\bcheck[\s-]?out\b',
        r'\bcheck[\s-]?out\b.*\b(guest|room|now|process)\b',
        r'\bcheckout\b',
        r'\bi\s*want\s*to\s*check[\s-]?out\b',
    ],
    Intent.CHECK_IN_INFO: [
        r'\b(check[\s-]?in)\b.*\b(time|procedure|process|policy|info|how)\b',
        r'\b(how|what|when)\b.*\b(check[\s-]?in)\b',
        r'\bcheck[\s-]?in\s*(time|hour|policy|procedure)\b',
    ],
    Intent.CHECK_OUT_INFO: [
        r'\b(check[\s-]?out)\b.*\b(time|procedure|process|policy|info|how)\b',
        r'\b(how|what|when)\b.*\b(check[\s-]?out)\b',
        r'\bcheck[\s-]?out\s*(time|hour|policy|procedure)\b',
    ],

    # ── Payments ─────────────────────────────────────────────
    Intent.PAYMENT_METHODS: [
        r'\b(payment|pay)\b.*\b(method|option|way|mode|type|accept)\b',
        r'\b(accept|take)\b.*\b(payment|card|credit|debit|cash|upi)\b',
        r'\bhow\s*(can|do)\s*i\s*pay\b',
        r'\bpayment\s*options?\b',
    ],
    Intent.MAKE_PAYMENT: [
        r'\b(make|process|submit|do)\b.*\b(payment|pay)\b',
        r'\b(pay|settle)\b.*\b(bill|invoice|balance|amount)\b',
        r'\bi\s*want\s*to\s*pay\b',
    ],
    Intent.PAYMENT_STATUS: [
        r'\b(payment)\b.*\b(status|history|record|track)\b',
    ],
    Intent.VIEW_PAYMENTS: [
        r'\b(view|show|see|list)\b.*\b(payment|transaction)s?\b',
    ],

    # ── Registration Card ────────────────────────────────────
    Intent.VIEW_REG_CARD: [
        r'\b(view|show|see|get|display|print)\b.*\b(registration|reg)\s*card\b',
        r'\b(registration|reg)\s*card\b.*\b(view|show|see|get|display|print)\b',
        r'\bregistration\s*card\b',
        r'\breg\s*card\b',
    ],
    Intent.CREATE_REG_CARD: [
        r'\b(create|generate|make|new)\b.*\b(registration|reg)\s*card\b',
    ],

    # ── Invoices ─────────────────────────────────────────────
    Intent.VIEW_INVOICE: [
        r'\b(view|show|see|get|display|print|download)\b.*\b(invoice|bill|receipt|folio)\b',
        r'\b(invoice|bill|receipt|folio)\b.*\b(view|show|see|get|display|print|detail)\b',
        r'\binv[-\s]?\w+\b',
    ],
    Intent.GENERATE_BILL: [
        r'\b(generate|create|prepare|calculate)\b.*\b(bill|invoice|folio|statement)\b',
        r'\b(bill|invoice)\b.*\b(summary|breakdown|total)\b',
        r'\btotal\s*(bill|charges|amount)\b',
    ],
    Intent.LIST_INVOICES: [
        r'\b(list|all|show\s*all)\b.*\b(invoice|bill)s?\b',
    ],

    # ── Guest ────────────────────────────────────────────────
    Intent.REGISTER_GUEST: [
        r'\b(register|add|new)\b.*\b(guest|customer|visitor|patron)\b',
    ],
    Intent.FIND_GUEST: [
        r'\b(find|search|lookup|look\s*up)\b.*\b(guest|customer)\b',
        r'\bguest\b.*\b(info|detail|profile)\b',
    ],

    # ── Services ─────────────────────────────────────────────
    Intent.ADD_SERVICE: [
        r'\b(add|charge|post)\b.*\b(service|room\s*service|minibar|laundry|spa|extra)\b',
        r'\b(service|room\s*service|minibar|laundry|spa)\b.*\b(charge|add)\b',
    ],

    # ── Hotel Info ───────────────────────────────────────────
    Intent.HOTEL_INFO: [
        r'\b(hotel|property)\b.*\b(info|detail|about|address|contact|phone|email)\b',
        r'\babout\s*(the\s*)?(hotel|property)\b',
        r'\bcontact\s*(info|detail|us)\b',
    ],
}


class IntentRecognizer:
    """Recognizes user intents from natural language input."""

    def __init__(self):
        self.patterns = INTENT_PATTERNS

    def recognize(self, user_input: str) -> tuple:
        """
        Analyze user input and return (Intent, confidence, entities).
        """
        text = user_input.lower().strip()
        entities = self._extract_entities(text)

        best_intent = Intent.UNKNOWN
        best_score = 0

        for intent, patterns in self.patterns.items():
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    score = len(match.group()) / len(text) if text else 0
                    # Bonus for longer matches
                    score = max(score, 0.5)
                    if score > best_score:
                        best_score = score
                        best_intent = intent

        return best_intent, best_score, entities

    def _extract_entities(self, text: str) -> dict:
        """Extract entities like reservation IDs, room numbers, dates, amounts."""
        entities = {}

        # Reservation ID
        res_match = re.search(r'(res[-\s]?\d{4}[-\s]?\w+)', text)
        if res_match:
            raw = res_match.group(1).upper().replace(' ', '-')
            entities['reservation_id'] = raw

        # Invoice ID
        inv_match = re.search(r'(inv[-\s]?\w+)', text)
        if inv_match:
            entities['invoice_id'] = inv_match.group(1).upper().replace(' ', '-')

        # Room number
        room_match = re.search(r'\b(room\s*)?(\d{3})\b', text)
        if room_match:
            entities['room_number'] = room_match.group(2)

        # Dates (YYYY-MM-DD)
        dates = re.findall(r'\b(\d{4}-\d{2}-\d{2})\b', text)
        if len(dates) >= 2:
            entities['check_in_date'] = dates[0]
            entities['check_out_date'] = dates[1]
        elif len(dates) == 1:
            entities['date'] = dates[0]

        # Amount
        amount_match = re.search(r'\$?\s*(\d+\.?\d*)', text)
        if amount_match:
            entities['amount'] = float(amount_match.group(1))

        # Guest name (after keywords)
        name_match = re.search(
            r'(?:for|guest|name|named)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)',
            text)
        if name_match:
            entities['guest_name'] = name_match.group(1).title()

        # Room type
        for rtype in ['standard', 'deluxe', 'suite', 'presidential', 'penthouse']:
            if rtype in text:
                entities['room_type'] = rtype.capitalize()
                break

        # Payment method
        payment_keywords = {
            'credit card': 'credit_card', 'credit': 'credit_card',
            'debit card': 'debit_card', 'debit': 'debit_card',
            'cash': 'cash', 'bank transfer': 'bank_transfer',
            'wire': 'bank_transfer', 'upi': 'upi',
            'digital wallet': 'digital_wallet', 'apple pay': 'digital_wallet',
            'google pay': 'upi', 'paypal': 'digital_wallet',
            'cheque': 'cheque', 'check': 'cheque',
        }
        for keyword, method in payment_keywords.items():
            if keyword in text:
                entities['payment_method'] = method
                break

        # Number of guests
        guest_num_match = re.search(r'(\d+)\s*guest', text)
        if guest_num_match:
            entities['num_guests'] = int(guest_num_match.group(1))

        return entities