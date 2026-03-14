"""
Data models and enumerations for the Hospitality System.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime


class RoomStatus(Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    MAINTENANCE = "maintenance"
    RESERVED = "reserved"
    CLEANING = "cleaning"


class RoomType(Enum):
    STANDARD = "Standard"
    DELUXE = "Deluxe"
    SUITE = "Suite"
    PRESIDENTIAL = "Presidential"
    PENTHOUSE = "Penthouse"


class ReservationStatus(Enum):
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class PaymentMethod(Enum):
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    UPI = "upi"
    DIGITAL_WALLET = "digital_wallet"
    CHEQUE = "cheque"


class PaymentStatus(Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class InvoiceStatus(Enum):
    UNPAID = "unpaid"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


PAYMENT_METHOD_INFO = {
    "credit_card": {
        "name": "Credit Card",
        "description": "Visa, MasterCard, American Express accepted",
        "processing_fee": "2.5%",
        "accepted": True
    },
    "debit_card": {
        "name": "Debit Card",
        "description": "All major bank debit cards accepted",
        "processing_fee": "1.5%",
        "accepted": True
    },
    "cash": {
        "name": "Cash",
        "description": "USD, EUR, GBP accepted at front desk",
        "processing_fee": "None",
        "accepted": True
    },
    "bank_transfer": {
        "name": "Bank Transfer / Wire",
        "description": "Direct bank transfer to hotel account",
        "processing_fee": "Varies by bank",
        "accepted": True
    },
    "upi": {
        "name": "UPI / Mobile Payment",
        "description": "Google Pay, PhonePe, PayTM supported",
        "processing_fee": "None",
        "accepted": True
    },
    "digital_wallet": {
        "name": "Digital Wallet",
        "description": "Apple Pay, Samsung Pay, PayPal accepted",
        "processing_fee": "2.0%",
        "accepted": True
    },
    "cheque": {
        "name": "Cheque",
        "description": "Company cheques accepted (3-day clearance)",
        "processing_fee": "None",
        "accepted": True
    }
}