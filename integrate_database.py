#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════════╗
║  HOSPITALITY CHATBOT — DATABASE INTEGRATION SCRIPT            ║
║                                                               ║
║  Rewrites database.py, hotel_manager.py, chatbot_engine.py,  ║
║  intent_handler.py, utils.py, app.py and templates so the    ║
║  whole project uses the 17-table schema from setup_database.  ║
║                                                               ║
║  Usage:                                                       ║
║    cd hospitality_chatbot                                     ║
║    python integrate_database.py                               ║
║    python setup_database.py --reset   # build the database   ║
║    python app.py                      # launch the web UI    ║
╚═══════════════════════════════════════════════════════════════╝
"""

import os, sys, textwrap

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ───────────────────────────────────────────────────────────────
# Helper
# ───────────────────────────────────────────────────────────────
def write_file(rel_path: str, content: str):
    full = os.path.join(PROJECT_DIR, rel_path)
    os.makedirs(os.path.dirname(full) or ".", exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content).lstrip("\n"))
    print(f"  ✅  {rel_path}")


# ═══════════════════════════════════════════════════════════════
# 1. database.py  –  full adapter for the 17-table schema
# ═══════════════════════════════════════════════════════════════
write_file("database.py", r'''
"""
database.py – Data-access layer for the 17-table hotel schema
created by setup_database.py.
"""

import sqlite3
from datetime import datetime

DB_FILE = "hotel_management.db"


class HotelDatabase:
    """Low-level CRUD helpers.  Every public method returns plain
    dicts (or lists of dicts) so the rest of the app never
    touches sqlite3.Row objects."""

    def __init__(self, db_name: str = DB_FILE):
        self.db_name = db_name
        self.conn = sqlite3.connect(self.db_name,
                                    check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.cur = self.conn.cursor()

    # ── helpers ──────────────────────────────────────────────
    def _dict(self, row):
        return dict(row) if row else None

    def _dicts(self, rows):
        return [dict(r) for r in rows]

    def close(self):
        if self.conn:
            self.conn.close()

    # ════════════════════════════════════════════════════════
    # ROOMS
    # ════════════════════════════════════════════════════════
    def get_all_rooms(self):
        self.cur.execute("SELECT * FROM rooms ORDER BY room_number")
        return self._dicts(self.cur.fetchall())

    def get_available_rooms(self, room_type=None):
        if room_type:
            self.cur.execute(
                "SELECT * FROM rooms WHERE status='available' "
                "AND room_type=? ORDER BY room_number", (room_type,))
        else:
            self.cur.execute(
                "SELECT * FROM rooms WHERE status='available' "
                "ORDER BY room_number")
        return self._dicts(self.cur.fetchall())

    def get_room_by_number(self, room_number):
        self.cur.execute(
            "SELECT * FROM rooms WHERE room_number=?", (room_number,))
        return self._dict(self.cur.fetchone())

    def get_room_by_id(self, room_id):
        self.cur.execute(
            "SELECT * FROM rooms WHERE room_id=?", (room_id,))
        return self._dict(self.cur.fetchone())

    def update_room_status(self, room_id, status):
        self.cur.execute(
            "UPDATE rooms SET status=?, updated_at=? WHERE room_id=?",
            (status, datetime.now().isoformat(), room_id))
        self.conn.commit()

    # ════════════════════════════════════════════════════════
    # GUESTS
    # ════════════════════════════════════════════════════════
    def get_guest_by_id(self, guest_id):
        self.cur.execute("SELECT * FROM guests WHERE guest_id=?",
                         (guest_id,))
        return self._dict(self.cur.fetchone())

    def get_guest_by_name(self, name):
        like = f"%{name}%"
        self.cur.execute(
            "SELECT * FROM guests WHERE first_name LIKE ? "
            "OR last_name LIKE ?", (like, like))
        return self._dicts(self.cur.fetchall())

    def add_guest(self, d):
        self.cur.execute('''
            INSERT INTO guests
            (first_name,last_name,email,phone,mobile,
             address,city,state,zip_code,country,
             id_type,id_number,date_of_birth,gender,
             nationality,language,vip_status,company)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['first_name'], d['last_name'],
            d.get('email',''), d.get('phone',''),
            d.get('mobile',''),
            d.get('address',''), d.get('city',''),
            d.get('state',''), d.get('zip_code',''),
            d.get('country','USA'),
            d.get('id_type'), d.get('id_number',''),
            d.get('date_of_birth',''), d.get('gender'),
            d.get('nationality',''), d.get('language','English'),
            d.get('vip_status','regular'), d.get('company','')
        ))
        self.conn.commit()
        return self.cur.lastrowid

    def update_guest_stats(self, guest_id, amount):
        self.cur.execute('''
            UPDATE guests
            SET total_stays = total_stays + 1,
                total_spent = total_spent + ?,
                last_visit  = ?,
                loyalty_points = loyalty_points + CAST(? * 10 AS INTEGER)
            WHERE guest_id = ?
        ''', (amount, datetime.now().strftime('%Y-%m-%d'),
              amount, guest_id))
        self.conn.commit()

    # ════════════════════════════════════════════════════════
    # RESERVATIONS
    # ════════════════════════════════════════════════════════
    def get_reservation(self, reservation_id):
        self.cur.execute('''
            SELECT r.*, g.first_name, g.last_name, g.email, g.phone,
                   g.vip_status, g.loyalty_points, g.company,
                   rm.room_number, rm.room_type, rm.rate_per_night,
                   rm.bed_type, rm.view_type, rm.amenities, rm.floor
            FROM reservations r
            JOIN guests g  ON r.guest_id = g.guest_id
            JOIN rooms  rm ON r.room_id  = rm.room_id
            WHERE r.reservation_id = ?
        ''', (reservation_id,))
        return self._dict(self.cur.fetchone())

    def get_reservations_by_guest(self, guest_id):
        self.cur.execute('''
            SELECT r.*, rm.room_number, rm.room_type
            FROM reservations r
            JOIN rooms rm ON r.room_id = rm.room_id
            WHERE r.guest_id = ?
            ORDER BY r.check_in_date DESC
        ''', (guest_id,))
        return self._dicts(self.cur.fetchall())

    def get_all_reservations(self, status=None):
        if status:
            self.cur.execute('''
                SELECT r.*, g.first_name, g.last_name,
                       g.vip_status,
                       rm.room_number, rm.room_type
                FROM reservations r
                JOIN guests g  ON r.guest_id = g.guest_id
                JOIN rooms  rm ON r.room_id  = rm.room_id
                WHERE r.status = ?
                ORDER BY r.check_in_date
            ''', (status,))
        else:
            self.cur.execute('''
                SELECT r.*, g.first_name, g.last_name,
                       g.vip_status,
                       rm.room_number, rm.room_type
                FROM reservations r
                JOIN guests g  ON r.guest_id = g.guest_id
                JOIN rooms  rm ON r.room_id  = rm.room_id
                ORDER BY r.check_in_date
            ''')
        return self._dicts(self.cur.fetchall())

    def create_reservation(self, d):
        self.cur.execute('''
            INSERT INTO reservations
            (reservation_id, guest_id, room_id,
             check_in_date, check_out_date,
             num_adults, num_children, num_guests,
             status, rate_per_night, deposit_amount,
             special_requests, booking_source,
             booking_reference, meal_plan,
             arrival_time, transportation, notes, created_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['reservation_id'], d['guest_id'], d['room_id'],
            d['check_in_date'], d['check_out_date'],
            d.get('num_adults',1), d.get('num_children',0),
            d.get('num_guests',1),
            d.get('status','confirmed'),
            d.get('rate_per_night',0), d.get('deposit_amount',0),
            d.get('special_requests',''),
            d.get('booking_source','direct'),
            d.get('booking_reference',''),
            d.get('meal_plan','none'),
            d.get('arrival_time',''), d.get('transportation',''),
            d.get('notes',''), d.get('created_by','system')
        ))
        self.conn.commit()

    def update_reservation_status(self, reservation_id, status):
        self.cur.execute(
            "UPDATE reservations SET status=?, updated_at=? "
            "WHERE reservation_id=?",
            (status, datetime.now().isoformat(), reservation_id))
        self.conn.commit()

    def cancel_reservation(self, reservation_id, reason=''):
        self.cur.execute('''
            UPDATE reservations
            SET status='cancelled',
                cancellation_reason=?,
                cancelled_at=?,
                updated_at=?
            WHERE reservation_id=?
        ''', (reason, datetime.now().isoformat(),
              datetime.now().isoformat(), reservation_id))
        self.conn.commit()

    # ════════════════════════════════════════════════════════
    # CHECK-IN / CHECK-OUT
    # ════════════════════════════════════════════════════════
    def create_checkin_record(self, d):
        self.cur.execute('''
            INSERT INTO checkin_checkout
            (reservation_id, guest_id, room_id,
             check_in_time, checked_in_by,
             key_card_number, key_cards_issued,
             id_verified, deposit_collected,
             early_checkin, status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['reservation_id'], d['guest_id'], d['room_id'],
            d['check_in_time'],
            d.get('checked_in_by','Front Desk'),
            d.get('key_card_number',''),
            d.get('key_cards_issued',1),
            d.get('id_verified',1),
            d.get('deposit_collected',0),
            d.get('early_checkin',0),
            'checked_in'
        ))
        self.conn.commit()
        return self.cur.lastrowid

    def process_checkout(self, reservation_id):
        now = datetime.now().isoformat()
        self.cur.execute('''
            UPDATE checkin_checkout
            SET check_out_time=?, status='checked_out',
                checked_out_by='Front Desk', minibar_checked=1
            WHERE reservation_id=? AND status='checked_in'
        ''', (now, reservation_id))
        self.cur.execute('''
            UPDATE reservations
            SET actual_check_out=?, status='checked_out', updated_at=?
            WHERE reservation_id=?
        ''', (now, now, reservation_id))
        self.conn.commit()

    def get_checkin_record(self, reservation_id):
        self.cur.execute(
            "SELECT * FROM checkin_checkout WHERE reservation_id=?",
            (reservation_id,))
        return self._dict(self.cur.fetchone())

    # ════════════════════════════════════════════════════════
    # REGISTRATION CARDS
    # ════════════════════════════════════════════════════════
    def create_registration_card(self, d):
        self.cur.execute('''
            INSERT INTO registration_cards
            (reservation_id, guest_id, room_number,
             arrival_date, departure_date,
             purpose_of_visit, coming_from, going_to,
             vehicle_number, vehicle_type,
             signature_status, id_proof_type, id_proof_number,
             id_proof_collected, terms_accepted,
             privacy_consent, dietary_requirements)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['reservation_id'], d['guest_id'],
            d.get('room_number',''), d.get('arrival_date',''),
            d.get('departure_date',''),
            d.get('purpose_of_visit','leisure'),
            d.get('coming_from',''), d.get('going_to',''),
            d.get('vehicle_number',''), d.get('vehicle_type',''),
            d.get('signature_status','pending'),
            d.get('id_proof_type',''), d.get('id_proof_number',''),
            d.get('id_proof_collected',0),
            d.get('terms_accepted',0),
            d.get('privacy_consent',0),
            d.get('dietary_requirements','')
        ))
        self.conn.commit()
        return self.cur.lastrowid

    def get_registration_card(self, reservation_id):
        self.cur.execute('''
            SELECT rc.*, g.first_name, g.last_name, g.email,
                   g.phone, g.address, g.city, g.state,
                   g.zip_code, g.country, g.id_type, g.id_number,
                   g.nationality, g.date_of_birth, g.gender,
                   g.vip_status, g.company, g.allergies
            FROM registration_cards rc
            JOIN guests g ON rc.guest_id = g.guest_id
            WHERE rc.reservation_id = ?
        ''', (reservation_id,))
        return self._dict(self.cur.fetchone())

    # ════════════════════════════════════════════════════════
    # PAYMENTS
    # ════════════════════════════════════════════════════════
    def add_payment(self, d):
        self.cur.execute('''
            INSERT INTO payments
            (reservation_id, guest_id, amount, currency,
             payment_method, payment_type, payment_status,
             transaction_id, card_type, card_last_four,
             card_holder_name, description, processed_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['reservation_id'], d['guest_id'],
            d['amount'], d.get('currency','USD'),
            d['payment_method'],
            d.get('payment_type','payment'),
            d.get('payment_status','completed'),
            d.get('transaction_id',''),
            d.get('card_type',''), d.get('card_last_four',''),
            d.get('card_holder_name',''),
            d.get('description',''),
            d.get('processed_by','system')
        ))
        self.conn.commit()
        return self.cur.lastrowid

    def get_payments_by_reservation(self, reservation_id):
        self.cur.execute('''
            SELECT * FROM payments
            WHERE reservation_id=?
            ORDER BY payment_date DESC
        ''', (reservation_id,))
        return self._dicts(self.cur.fetchall())

    def get_payment_summary(self, reservation_id):
        self.cur.execute('''
            SELECT COALESCE(SUM(amount),0) AS total_paid,
                   COUNT(*) AS num_payments
            FROM payments
            WHERE reservation_id=? AND payment_status='completed'
        ''', (reservation_id,))
        return self._dict(self.cur.fetchone())

    # ════════════════════════════════════════════════════════
    # INVOICES
    # ════════════════════════════════════════════════════════
    def create_invoice(self, d):
        self.cur.execute('''
            INSERT INTO invoices
            (invoice_id, reservation_id, guest_id,
             invoice_number, subtotal, tax_rate,
             tax_amount, service_charge,
             discount_amount, total_amount,
             amount_paid, balance_due, status,
             due_date, notes, generated_by)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['invoice_id'], d['reservation_id'], d['guest_id'],
            d.get('invoice_number',''),
            d['subtotal'], d.get('tax_rate',18.0),
            d.get('tax_amount',0), d.get('service_charge',0),
            d.get('discount_amount',0), d['total_amount'],
            d.get('amount_paid',0), d.get('balance_due',0),
            d.get('status','issued'),
            d.get('due_date',''), d.get('notes',''),
            d.get('generated_by','system')
        ))
        self.conn.commit()

    def add_invoice_item(self, d):
        self.cur.execute('''
            INSERT INTO invoice_items
            (invoice_id, item_date, category, description,
             quantity, unit_price, tax_rate, tax_amount,
             total_price, department)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['invoice_id'], d.get('item_date',''),
            d.get('category','room'), d['description'],
            d.get('quantity',1), d['unit_price'],
            d.get('tax_rate',0), d.get('tax_amount',0),
            d['total_price'], d.get('department','')
        ))
        self.conn.commit()

    def get_invoice(self, invoice_id):
        self.cur.execute('''
            SELECT i.*, g.first_name, g.last_name,
                   g.email, g.phone, g.address, g.city,
                   g.country, g.company
            FROM invoices i
            JOIN guests g ON i.guest_id = g.guest_id
            WHERE i.invoice_id = ?
        ''', (invoice_id,))
        return self._dict(self.cur.fetchone())

    def get_invoice_items(self, invoice_id):
        self.cur.execute(
            "SELECT * FROM invoice_items WHERE invoice_id=?",
            (invoice_id,))
        return self._dicts(self.cur.fetchall())

    def get_invoices_by_reservation(self, reservation_id):
        self.cur.execute(
            "SELECT * FROM invoices WHERE reservation_id=? "
            "ORDER BY invoice_date DESC", (reservation_id,))
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # SERVICES
    # ════════════════════════════════════════════════════════
    def add_service_charge(self, d):
        total = d['amount'] * d.get('quantity',1)
        self.cur.execute('''
            INSERT INTO services
            (reservation_id, guest_id, service_name,
             description, category, amount, quantity,
             total, department, room_number, status)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        ''', (
            d['reservation_id'], d.get('guest_id'),
            d['service_name'], d.get('description',''),
            d.get('category','general'),
            d['amount'], d.get('quantity',1), total,
            d.get('department',''), d.get('room_number',''),
            'active'
        ))
        self.conn.commit()

    def get_services_by_reservation(self, reservation_id):
        self.cur.execute(
            "SELECT * FROM services WHERE reservation_id=? "
            "AND status='active'", (reservation_id,))
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # HOTEL CONFIG
    # ════════════════════════════════════════════════════════
    def get_config(self, key, default=None):
        self.cur.execute(
            "SELECT config_value FROM hotel_config WHERE config_key=?",
            (key,))
        row = self.cur.fetchone()
        return row['config_value'] if row else default

    def get_all_config(self, category=None):
        if category:
            self.cur.execute(
                "SELECT * FROM hotel_config WHERE category=?",
                (category,))
        else:
            self.cur.execute("SELECT * FROM hotel_config")
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # STAFF
    # ════════════════════════════════════════════════════════
    def get_all_staff(self, department=None):
        if department:
            self.cur.execute(
                "SELECT * FROM staff WHERE department=? AND is_active=1",
                (department,))
        else:
            self.cur.execute(
                "SELECT * FROM staff WHERE is_active=1")
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # HOUSEKEEPING
    # ════════════════════════════════════════════════════════
    def get_housekeeping_tasks(self, status=None):
        if status:
            self.cur.execute(
                "SELECT * FROM housekeeping WHERE status=? "
                "ORDER BY scheduled_date", (status,))
        else:
            self.cur.execute(
                "SELECT * FROM housekeeping ORDER BY scheduled_date")
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # MAINTENANCE
    # ════════════════════════════════════════════════════════
    def get_maintenance_requests(self, status=None):
        if status:
            self.cur.execute(
                "SELECT * FROM maintenance_requests WHERE status=?",
                (status,))
        else:
            self.cur.execute("SELECT * FROM maintenance_requests")
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # PROMOTIONS
    # ════════════════════════════════════════════════════════
    def get_active_promotions(self):
        self.cur.execute('''
            SELECT * FROM promotions
            WHERE is_active=1
              AND valid_from <= date('now','localtime')
              AND valid_to   >= date('now','localtime')
        ''')
        return self._dicts(self.cur.fetchall())

    def get_promotion_by_code(self, code):
        self.cur.execute(
            "SELECT * FROM promotions WHERE promo_code=? AND is_active=1",
            (code.upper(),))
        return self._dict(self.cur.fetchone())

    # ════════════════════════════════════════════════════════
    # FEEDBACK
    # ════════════════════════════════════════════════════════
    def get_feedback_by_reservation(self, reservation_id):
        self.cur.execute(
            "SELECT * FROM guest_feedback WHERE reservation_id=?",
            (reservation_id,))
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # ACTIVITY LOG
    # ════════════════════════════════════════════════════════
    def add_log(self, action, entity_type, entity_id, desc,
                old=None, new=None, by='system'):
        self.cur.execute('''
            INSERT INTO activity_log
            (action_type, entity_type, entity_id,
             description, old_value, new_value, performed_by)
            VALUES (?,?,?,?,?,?,?)
        ''', (action, entity_type, entity_id, desc, old, new, by))
        self.conn.commit()

    def get_recent_logs(self, limit=50):
        self.cur.execute(
            "SELECT * FROM activity_log ORDER BY created_at DESC LIMIT ?",
            (limit,))
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # ROOM RATES
    # ════════════════════════════════════════════════════════
    def get_room_rates(self, room_type=None):
        if room_type:
            self.cur.execute(
                "SELECT * FROM room_rates WHERE room_type=? AND is_active=1",
                (room_type,))
        else:
            self.cur.execute(
                "SELECT * FROM room_rates WHERE is_active=1")
        return self._dicts(self.cur.fetchall())

    # ════════════════════════════════════════════════════════
    # VIEWS  (read-only helpers)
    # ════════════════════════════════════════════════════════
    def view_current_occupancy(self):
        self.cur.execute("SELECT * FROM v_current_occupancy")
        return self._dicts(self.cur.fetchall())

    def view_upcoming_arrivals(self):
        self.cur.execute("SELECT * FROM v_upcoming_arrivals")
        return self._dicts(self.cur.fetchall())

    def view_revenue_summary(self):
        self.cur.execute("SELECT * FROM v_revenue_summary")
        return self._dicts(self.cur.fetchall())

    def view_guest_history(self):
        self.cur.execute("SELECT * FROM v_guest_history")
        return self._dicts(self.cur.fetchall())

    def view_room_utilization(self):
        self.cur.execute("SELECT * FROM v_room_utilization")
        return self._dicts(self.cur.fetchall())
''')


# ═══════════════════════════════════════════════════════════════
# 2. models.py  –  kept mostly the same, tiny additions
# ═══════════════════════════════════════════════════════════════
write_file("models.py", r'''
"""Data models and enumerations."""
from enum import Enum

class RoomStatus(Enum):
    AVAILABLE = "available"
    OCCUPIED  = "occupied"
    MAINTENANCE = "maintenance"
    RESERVED  = "reserved"
    CLEANING  = "cleaning"
    OUT_OF_ORDER = "out_of_order"

class RoomType(Enum):
    STANDARD     = "Standard"
    DELUXE       = "Deluxe"
    SUITE        = "Suite"
    PRESIDENTIAL = "Presidential"
    PENTHOUSE    = "Penthouse"
    FAMILY       = "Family"
    ACCESSIBLE   = "Accessible"

class ReservationStatus(Enum):
    PENDING     = "pending"
    CONFIRMED   = "confirmed"
    CHECKED_IN  = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED   = "cancelled"
    NO_SHOW     = "no_show"
    WAITLISTED  = "waitlisted"

class PaymentMethod(Enum):
    CREDIT_CARD    = "credit_card"
    DEBIT_CARD     = "debit_card"
    CASH           = "cash"
    BANK_TRANSFER  = "bank_transfer"
    UPI            = "upi"
    DIGITAL_WALLET = "digital_wallet"
    CHEQUE         = "cheque"
    COMPANY_ACCOUNT= "company_account"
    CRYPTO         = "crypto"
    GIFT_CARD      = "gift_card"
    LOYALTY_POINTS = "loyalty_points"

PAYMENT_METHOD_INFO = {
    "credit_card":     {"name":"Credit Card",       "description":"Visa, MC, Amex accepted",        "processing_fee":"2.5%"},
    "debit_card":      {"name":"Debit Card",        "description":"All major bank debit cards",      "processing_fee":"1.5%"},
    "cash":            {"name":"Cash",              "description":"USD, EUR, GBP at front desk",     "processing_fee":"None"},
    "bank_transfer":   {"name":"Bank Transfer",     "description":"Wire transfer to hotel account",  "processing_fee":"Varies"},
    "upi":             {"name":"UPI / Mobile Pay",  "description":"Google Pay, PhonePe, PayTM",      "processing_fee":"None"},
    "digital_wallet":  {"name":"Digital Wallet",    "description":"Apple Pay, Samsung Pay, PayPal",  "processing_fee":"2.0%"},
    "cheque":          {"name":"Cheque",            "description":"Company cheques (3-day clear)",   "processing_fee":"None"},
    "company_account": {"name":"Company Account",   "description":"Corporate billing account",       "processing_fee":"None"},
}
''')


# ═══════════════════════════════════════════════════════════════
# 3. hotel_manager.py  –  business logic, uses new DB fields
# ═══════════════════════════════════════════════════════════════
write_file("hotel_manager.py", r'''
"""Business-logic layer – talks to database.py only."""
import uuid
from datetime import datetime, timedelta
from database import HotelDatabase
from models import PAYMENT_METHOD_INFO


class HotelManager:
    def __init__(self):
        self.db = HotelDatabase()
        self.HOTEL_NAME    = self.db.get_config("hotel_name",
                                "Grand Royal Hotel & Resorts")
        self.HOTEL_ADDRESS = self.db.get_config("hotel_address",
                                "123 Luxury Ave, NY 10001")
        self.HOTEL_PHONE   = self.db.get_config("hotel_phone",
                                "+1-800-555-HOTEL")
        self.HOTEL_EMAIL   = self.db.get_config("hotel_email",
                                "info@grandroyalhotel.com")
        self.TAX_RATE      = float(self.db.get_config("tax_rate","18")) / 100

    # ── rooms ────────────────────────────────────────────
    def check_room_availability(self, room_type=None):
        return self.db.get_available_rooms(room_type)

    def get_room_info(self, room_number):
        return self.db.get_room_by_number(room_number)

    def get_all_rooms_status(self):
        return self.db.get_all_rooms()

    def get_room_types_and_rates(self):
        rooms = self.db.get_all_rooms()
        types = {}
        for r in rooms:
            rt = r["room_type"]
            if rt not in types:
                types[rt] = dict(type=rt, rate=r["rate_per_night"],
                    amenities=r["amenities"], capacity=r["capacity"],
                    bed_type=r.get("bed_type",""), view_type=r.get("view_type",""),
                    available_count=0)
            if r["status"] == "available":
                types[rt]["available_count"] += 1
        return list(types.values())

    # ── reservations ─────────────────────────────────────
    def create_reservation(self, guest_id, room_number, check_in,
                           check_out, num_guests=1,
                           special_requests="", booking_source="direct"):
        room = self.db.get_room_by_number(room_number)
        if not room:
            return None, "Room not found."
        if room["status"] != "available":
            return None, f"Room {room_number} is {room['status']}."
        guest = self.db.get_guest_by_id(guest_id)
        if not guest:
            return None, "Guest not found."
        rid = f"RES-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"
        self.db.create_reservation(dict(
            reservation_id=rid, guest_id=guest_id,
            room_id=room["room_id"],
            check_in_date=check_in, check_out_date=check_out,
            num_guests=num_guests, rate_per_night=room["rate_per_night"],
            special_requests=special_requests,
            booking_source=booking_source))
        self.db.update_room_status(room["room_id"], "reserved")
        self.db.add_log("reservation_created","reservation",rid,
                        f"Booked room {room_number} for guest {guest_id}")
        return rid, "Reservation created successfully!"

    def get_reservation_details(self, rid):
        return self.db.get_reservation(rid)

    def search_reservations(self, guest_name=None, status=None):
        if guest_name:
            guests = self.db.get_guest_by_name(guest_name)
            out = []
            for g in guests:
                out.extend(self.db.get_reservations_by_guest(g["guest_id"]))
            return out
        return self.db.get_all_reservations(status)

    def cancel_reservation(self, rid):
        r = self.db.get_reservation(rid)
        if not r: return False, "Reservation not found."
        if r["status"] in ("checked_in","checked_out"):
            return False, "Cannot cancel – guest already checked in."
        self.db.cancel_reservation(rid, "Cancelled by user")
        self.db.update_room_status(r["room_id"], "available")
        self.db.add_log("reservation_cancelled","reservation",rid,
                        "Cancelled")
        return True, "Reservation cancelled."

    # ── check-in ─────────────────────────────────────────
    def process_checkin(self, rid):
        r = self.db.get_reservation(rid)
        if not r: return None, "Reservation not found."
        if r["status"] == "checked_in":
            return None, "Already checked in."
        if r["status"] == "cancelled":
            return None, "Reservation was cancelled."
        kc = f"KC-{uuid.uuid4().hex[:8].upper()}"
        now = datetime.now().isoformat()
        self.db.create_checkin_record(dict(
            reservation_id=rid, guest_id=r["guest_id"],
            room_id=r["room_id"], check_in_time=now,
            key_card_number=kc))
        self.db.update_reservation_status(rid, "checked_in")
        self.db.update_room_status(r["room_id"], "occupied")
        guest = self.db.get_guest_by_id(r["guest_id"])
        self.db.create_registration_card(dict(
            reservation_id=rid, guest_id=r["guest_id"],
            room_number=r["room_number"],
            arrival_date=r["check_in_date"],
            departure_date=r["check_out_date"],
            purpose_of_visit="leisure",
            id_proof_type=guest.get("id_type",""),
            id_proof_number=guest.get("id_number",""),
            id_proof_collected=1, terms_accepted=1,
            privacy_consent=1, signature_status="signed"))
        self.db.add_log("check_in","reservation",rid,
                        f"Checked in room {r['room_number']}")
        return dict(reservation_id=rid,
            guest_name=f"{r['first_name']} {r['last_name']}",
            vip_status=r.get("vip_status","regular"),
            room_number=r["room_number"],
            room_type=r["room_type"],
            key_card=kc, check_in_time=now,
            check_out_date=r["check_out_date"]), "Check-in OK!"

    # ── check-out ────────────────────────────────────────
    def process_checkout(self, rid):
        r = self.db.get_reservation(rid)
        if not r: return None, "Reservation not found."
        if r["status"] != "checked_in":
            return None, "Guest not checked in."
        ci = datetime.strptime(r["check_in_date"],"%Y-%m-%d")
        co = datetime.now()
        nights = max((co - ci).days, 1)
        room_total = nights * r["rate_per_night"]
        svcs = self.db.get_services_by_reservation(rid)
        svc_total = sum((s["amount"]*s["quantity"]) for s in svcs)
        sub = room_total + svc_total
        tax = sub * self.TAX_RATE
        total = sub + tax
        ps = self.db.get_payment_summary(rid)
        paid = ps["total_paid"] or 0
        bal = max(total - paid, 0)
        inv_id = f"INV-{co.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        self.db.create_invoice(dict(
            invoice_id=inv_id, reservation_id=rid,
            guest_id=r["guest_id"], subtotal=sub,
            tax_amount=tax, total_amount=total,
            amount_paid=paid, balance_due=bal,
            status="paid" if bal<=0 else "issued",
            due_date=co.strftime("%Y-%m-%d"),
            notes=f"Checkout – {nights} night(s)"))
        self.db.add_invoice_item(dict(
            invoice_id=inv_id, category="room",
            description=f"Room {r['room_number']} ({r['room_type']}) × {nights}n",
            quantity=nights, unit_price=r["rate_per_night"],
            total_price=room_total))
        for s in svcs:
            self.db.add_invoice_item(dict(
                invoice_id=inv_id, category=s.get("category","service"),
                description=s["service_name"],
                quantity=s["quantity"], unit_price=s["amount"],
                total_price=s["amount"]*s["quantity"]))
        self.db.process_checkout(rid)
        self.db.update_room_status(r["room_id"], "cleaning")
        self.db.update_guest_stats(r["guest_id"], total)
        self.db.add_log("check_out","reservation",rid,
                        f"Checked out – total ${total:.2f}")
        return dict(reservation_id=rid,
            guest_name=f"{r['first_name']} {r['last_name']}",
            room_number=r["room_number"], nights=nights,
            room_charges=room_total, services_charges=svc_total,
            subtotal=sub, tax=tax, total=total,
            total_paid=paid, balance_due=bal,
            invoice_id=inv_id,
            check_out_time=co.isoformat()), "Check-out OK!"

    # ── payments ─────────────────────────────────────────
    def process_payment(self, rid, amount, method, card_last_four=""):
        r = self.db.get_reservation(rid)
        if not r: return None, "Reservation not found."
        txn = f"TXN-{uuid.uuid4().hex[:10].upper()}"
        pid = self.db.add_payment(dict(
            reservation_id=rid, guest_id=r["guest_id"],
            amount=amount, payment_method=method,
            transaction_id=txn,
            card_last_four=card_last_four,
            description=f"Payment for {rid}"))
        self.db.add_log("payment_received","payment",txn,
                        f"${amount:.2f} via {method}")
        return dict(payment_id=pid, transaction_id=txn,
                    amount=amount, method=method,
                    status="completed"), "Payment processed!"

    def get_payment_info(self, rid):
        pays = self.db.get_payments_by_reservation(rid)
        s = self.db.get_payment_summary(rid)
        return dict(payments=pays, total_paid=s["total_paid"],
                    num_payments=s["num_payments"])

    def get_accepted_payment_methods(self):
        return PAYMENT_METHOD_INFO

    # ── registration card ────────────────────────────────
    def get_registration_card(self, rid):
        return self.db.get_registration_card(rid)

    def create_registration_card(self, rid, extra=None):
        r = self.db.get_reservation(rid)
        if not r: return None, "Reservation not found."
        d = dict(reservation_id=rid, guest_id=r["guest_id"],
                 room_number=r["room_number"],
                 arrival_date=r["check_in_date"],
                 departure_date=r["check_out_date"],
                 signature_status="signed",
                 id_proof_collected=1, terms_accepted=1,
                 privacy_consent=1)
        if extra: d.update(extra)
        cid = self.db.create_registration_card(d)
        return cid, "Registration card created."

    # ── invoices ─────────────────────────────────────────
    def get_invoice_details(self, inv_id):
        inv = self.db.get_invoice(inv_id)
        if not inv: return None
        inv["items"] = self.db.get_invoice_items(inv_id)
        return inv

    def get_invoices_for_reservation(self, rid):
        return self.db.get_invoices_by_reservation(rid)

    def generate_bill_summary(self, rid):
        r = self.db.get_reservation(rid)
        if not r: return None
        ci = datetime.strptime(r["check_in_date"],"%Y-%m-%d")
        co = datetime.strptime(r["check_out_date"],"%Y-%m-%d")
        nights = max((co-ci).days, 1)
        rt = r["rate_per_night"]
        room_total = nights * rt
        svcs = self.db.get_services_by_reservation(rid)
        svc_total = sum(s["amount"]*s["quantity"] for s in svcs)
        sub = room_total + svc_total
        tax = sub * self.TAX_RATE
        total = sub + tax
        ps = self.db.get_payment_summary(rid)
        paid = ps["total_paid"] or 0
        return dict(reservation_id=rid,
            guest_name=f"{r['first_name']} {r['last_name']}",
            vip_status=r.get("vip_status","regular"),
            room_number=r["room_number"], room_type=r["room_type"],
            check_in=r["check_in_date"], check_out=r["check_out_date"],
            nights=nights, room_rate=rt, room_total=room_total,
            services=svcs, services_total=svc_total,
            subtotal=sub, tax_rate=self.TAX_RATE*100,
            tax_amount=tax, total=total,
            total_paid=paid, balance_due=max(total-paid,0))

    # ── guest ────────────────────────────────────────────
    def register_guest(self, d):
        return self.db.add_guest(d)
    def find_guest(self, name):
        return self.db.get_guest_by_name(name)
    def get_guest_info(self, gid):
        return self.db.get_guest_by_id(gid)

    # ── services ─────────────────────────────────────────
    def add_service(self, rid, name, amount, qty=1, cat="general"):
        r = self.db.get_reservation(rid)
        gid = r["guest_id"] if r else None
        self.db.add_service_charge(dict(
            reservation_id=rid, guest_id=gid,
            service_name=name, amount=amount,
            quantity=qty, category=cat,
            room_number=r["room_number"] if r else ""))
        self.db.add_log("service_added","service",rid,
                        f"{name} ${amount}")
        return True, f"Service '{name}' added."

    # ── extras from new schema ───────────────────────────
    def get_promotions(self):
        return self.db.get_active_promotions()
    def get_promotion(self, code):
        return self.db.get_promotion_by_code(code)
    def get_hotel_config(self, cat=None):
        return self.db.get_all_config(cat)
    def get_staff(self, dept=None):
        return self.db.get_all_staff(dept)
    def get_housekeeping(self, status=None):
        return self.db.get_housekeeping_tasks(status)
    def get_maintenance(self, status=None):
        return self.db.get_maintenance_requests(status)
    def get_activity_log(self, n=20):
        return self.db.get_recent_logs(n)
    def get_feedback(self, rid):
        return self.db.get_feedback_by_reservation(rid)

    # dashboard helpers
    def get_occupancy_view(self):
        return self.db.view_current_occupancy()
    def get_upcoming_arrivals(self):
        return self.db.view_upcoming_arrivals()
    def get_revenue_view(self):
        return self.db.view_revenue_summary()
''')


# ═══════════════════════════════════════════════════════════════
# 4. intent_handler.py  –  add new intents for new features
# ═══════════════════════════════════════════════════════════════
write_file("intent_handler.py", r'''
"""Intent recognition – keyword / regex based."""
import re
from enum import Enum

class Intent(Enum):
    GREET="greet"; GOODBYE="goodbye"; HELP="help"
    CHECK_AVAILABILITY="check_availability"
    ROOM_INFO="room_info"; ROOM_TYPES="room_types"; ROOM_RATES="room_rates"
    MAKE_RESERVATION="make_reservation"; VIEW_RESERVATION="view_reservation"
    CANCEL_RESERVATION="cancel_reservation"
    MODIFY_RESERVATION="modify_reservation"
    SEARCH_RESERVATION="search_reservation"
    LIST_RESERVATIONS="list_reservations"
    CHECK_IN="check_in"; CHECK_OUT="check_out"
    CHECK_IN_INFO="check_in_info"; CHECK_OUT_INFO="check_out_info"
    PAYMENT_METHODS="payment_methods"; MAKE_PAYMENT="make_payment"
    PAYMENT_STATUS="payment_status"; VIEW_PAYMENTS="view_payments"
    VIEW_REG_CARD="view_reg_card"; CREATE_REG_CARD="create_reg_card"
    VIEW_INVOICE="view_invoice"; GENERATE_BILL="generate_bill"
    LIST_INVOICES="list_invoices"
    REGISTER_GUEST="register_guest"; FIND_GUEST="find_guest"
    ADD_SERVICE="add_service"
    HOTEL_INFO="hotel_info"
    # --- new ---
    VIEW_PROMOTIONS="view_promotions"
    HOUSEKEEPING_STATUS="housekeeping_status"
    MAINTENANCE_STATUS="maintenance_status"
    VIEW_ACTIVITY_LOG="view_activity_log"
    UNKNOWN="unknown"

_P = {
    Intent.GREET:[r'\b(hi|hello|hey|good\s*(morning|afternoon|evening)|greetings)\b'],
    Intent.GOODBYE:[r'\b(bye|goodbye|exit|quit|thank\s*you|thanks)\b'],
    Intent.HELP:[r'\b(help|assist|support|commands|menu|options|guide)\b'],
    Intent.CHECK_AVAILABILITY:[
        r'\b(available|availability|vacant|free)\b.*\b(room)?\b',
        r'\b(room|suite)\b.*\b(available|free)\b',
        r'\bany\s*rooms?\b'],
    Intent.ROOM_INFO:[
        r'\b(room)\b.*\b(info|detail|about)\b',
        r'\broom\s*\d{3}\b'],
    Intent.ROOM_TYPES:[r'\b(room\s*type|types?\s*of\s*room)\b'],
    Intent.ROOM_RATES:[
        r'\b(rate|price|cost|tariff)\b.*\b(room|night)?\b',
        r'\bhow\s*much\b.*\b(room|night|stay)\b'],
    Intent.MAKE_RESERVATION:[
        r'\b(make|create|new|book)\b.*\b(reservation|booking)\b',
        r'\bbook\s*a\s*room\b'],
    Intent.VIEW_RESERVATION:[
        r'\b(view|show|see|get|check|look\s*up)\b.*\b(reservation|booking)\b',
        r'\bres[-\s]?\d+\b'],
    Intent.CANCEL_RESERVATION:[r'\b(cancel|delete)\b.*\b(reservation|booking)\b'],
    Intent.MODIFY_RESERVATION:[r'\b(modify|change|update)\b.*\b(reservation|booking)\b'],
    Intent.SEARCH_RESERVATION:[r'\b(search|find|lookup)\b.*\b(reservation|booking)\b'],
    Intent.LIST_RESERVATIONS:[r'\b(list|all|show\s*all)\b.*\b(reservation|booking)s?\b'],
    Intent.CHECK_IN:[
        r'\b(process|do|perform)\b.*\bcheck[\s-]?in\b',
        r'\bcheck[\s-]?in\b.*\b(guest|room|now)\b',
        r'\bcheckin\b'],
    Intent.CHECK_OUT:[
        r'\b(process|do|perform)\b.*\bcheck[\s-]?out\b',
        r'\bcheck[\s-]?out\b.*\b(guest|room|now)\b',
        r'\bcheckout\b'],
    Intent.CHECK_IN_INFO:[r'\b(check[\s-]?in)\b.*\b(time|policy|info|how)\b'],
    Intent.CHECK_OUT_INFO:[r'\b(check[\s-]?out)\b.*\b(time|policy|info|how)\b'],
    Intent.PAYMENT_METHODS:[
        r'\b(payment|pay)\b.*\b(method|option|way|accept)\b',
        r'\bhow\s*(can|do)\s*i\s*pay\b'],
    Intent.MAKE_PAYMENT:[
        r'\b(make|process)\b.*\b(payment|pay)\b',
        r'\bi\s*want\s*to\s*pay\b'],
    Intent.PAYMENT_STATUS:[r'\b(payment)\b.*\b(status|history)\b'],
    Intent.VIEW_PAYMENTS:[r'\b(view|show|list)\b.*\b(payment|transaction)s?\b'],
    Intent.VIEW_REG_CARD:[r'\b(view|show|see)\b.*\b(registration|reg)\s*card\b',
                          r'\breg\s*card\b',r'\bregistration\s*card\b'],
    Intent.CREATE_REG_CARD:[r'\b(create|generate)\b.*\b(registration|reg)\s*card\b'],
    Intent.VIEW_INVOICE:[
        r'\b(view|show|see)\b.*\b(invoice|bill|receipt)\b',
        r'\binv[-\s]?\w+\b'],
    Intent.GENERATE_BILL:[
        r'\b(generate|create|prepare)\b.*\b(bill|invoice)\b',
        r'\btotal\s*(bill|charges)\b'],
    Intent.LIST_INVOICES:[r'\b(list|all)\b.*\b(invoice|bill)s?\b'],
    Intent.REGISTER_GUEST:[r'\b(register|add|new)\b.*\b(guest|customer)\b'],
    Intent.FIND_GUEST:[r'\b(find|search|lookup)\b.*\b(guest|customer)\b',
                       r'\bguest\b.*\b(info|detail|profile)\b'],
    Intent.ADD_SERVICE:[r'\b(add|charge|post)\b.*\b(service|minibar|laundry|spa)\b'],
    Intent.HOTEL_INFO:[r'\b(hotel|property)\b.*\b(info|about|contact)\b',
                       r'\babout\s*(the\s*)?(hotel)\b'],
    Intent.VIEW_PROMOTIONS:[r'\b(promo|promotion|discount|offer|deal|coupon)\b'],
    Intent.HOUSEKEEPING_STATUS:[r'\b(housekeeping|cleaning|hk)\b.*\b(status|task|schedule)\b'],
    Intent.MAINTENANCE_STATUS:[r'\b(maintenance|repair|fix)\b.*\b(status|request|list)\b'],
    Intent.VIEW_ACTIVITY_LOG:[r'\b(activity|audit)\s*(log|trail|history)\b',
                              r'\brecent\s*activity\b'],
}

class IntentRecognizer:
    def recognize(self, text:str)->tuple:
        t = text.lower().strip()
        ent = self._entities(t)
        best, score = Intent.UNKNOWN, 0
        for intent, pats in _P.items():
            for p in pats:
                m = re.search(p, t)
                if m:
                    s = max(len(m.group())/max(len(t),1), 0.5)
                    if s > score:
                        score, best = s, intent
        return best, score, ent

    def _entities(self, t):
        e = {}
        m = re.search(r'(res[-\s]?\d{4}[-\s]?\w+)', t)
        if m: e['reservation_id'] = m.group(1).upper().replace(' ','-')
        m = re.search(r'(inv[-\s]?\w+)', t)
        if m: e['invoice_id'] = m.group(1).upper().replace(' ','-')
        m = re.search(r'\b(?:room\s*)?(\d{3})\b', t)
        if m: e['room_number'] = m.group(1)
        ds = re.findall(r'\b(\d{4}-\d{2}-\d{2})\b', t)
        if len(ds)>=2: e['check_in_date'],e['check_out_date']=ds[0],ds[1]
        elif ds: e['date']=ds[0]
        m = re.search(r'\$?\s*(\d+\.?\d*)', t)
        if m: e['amount']=float(m.group(1))
        m = re.search(r'(?:for|guest|named?)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)', t)
        if m: e['guest_name']=m.group(1).title()
        for rt in ['standard','deluxe','suite','presidential','penthouse','family','accessible']:
            if rt in t: e['room_type']=rt.capitalize(); break
        pm = {'credit card':'credit_card','debit card':'debit_card',
              'cash':'cash','bank transfer':'bank_transfer','upi':'upi',
              'digital wallet':'digital_wallet','cheque':'cheque',
              'company account':'company_account'}
        for kw,v in pm.items():
            if kw in t: e['payment_method']=v; break
        m = re.search(r'(\d+)\s*guest', t)
        if m: e['num_guests']=int(m.group(1))
        m = re.search(r'(?:code|promo|coupon)\s+(\w+)', t)
        if m: e['promo_code']=m.group(1).upper()
        return e
''')


# ═══════════════════════════════════════════════════════════════
# 5. utils.py  –  formatters (same structure, works with new data)
# ═══════════════════════════════════════════════════════════════
write_file("utils.py", r'''
"""Formatting utilities – plain-text for chat, used by chatbot_engine."""
from datetime import datetime

class Formatter:
    HOTEL = "Grand Royal Hotel & Resorts"

    # ── rooms ────────────────────────────────────────────
    def format_room_list(self, rooms, title="Available Rooms"):
        lines=[f"\n=== {title.upper()} ===\n"]
        for r in rooms:
            lines.append(
                f"  Room {r['room_number']} | {r['room_type']:<14} | "
                f"${r['rate_per_night']:.2f}/night | "
                f"{r.get('bed_type',''):<6} | {r.get('view_type',''):<8} | "
                f"Cap:{r['capacity']}")
        lines.append(f"\n  Total: {len(rooms)} room(s)")
        return "\n".join(lines)

    def format_room_detail(self, r):
        return (
            f"\n=== ROOM {r['room_number']} ===\n"
            f"  Type      : {r['room_type']}\n"
            f"  Floor     : {r['floor']}   Capacity : {r['capacity']}\n"
            f"  Bed       : {r.get('bed_type','N/A')}\n"
            f"  View      : {r.get('view_type','N/A')}\n"
            f"  Rate      : ${r['rate_per_night']:.2f}/night\n"
            f"  Status    : {r['status']}\n"
            f"  Amenities : {r.get('amenities','N/A')}\n"
            f"  {r.get('description','')}\n")

    def format_room_types(self, types):
        lines=["=== ROOM TYPES ===\n"]
        for t in types:
            lines.append(f"  {t['type']:<14} ${t['rate']:.2f}/night  "
                         f"Cap:{t['capacity']}  Avail:{t['available_count']}")
        return "\n".join(lines)

    def format_room_rates(self, types):
        lines=["=== ROOM RATES ===\n",
               f"  {'Type':<14} {'Rate/Night':<12} {'Avail':<6}",
               f"  {'-'*34}"]
        for t in types:
            lines.append(f"  {t['type']:<14} ${t['rate']:<11.2f} {t['available_count']}")
        lines.append("\n  * Excluding 18% tax")
        return "\n".join(lines)

    # ── reservations ─────────────────────────────────────
    def format_reservation_detail(self, r):
        return (
            f"\n=== RESERVATION {r['reservation_id']} ===\n"
            f"  Status     : {r['status'].upper()}\n"
            f"  Guest      : {r['first_name']} {r['last_name']}"
            f"  ({r.get('vip_status','regular')})\n"
            f"  Room       : {r['room_number']} ({r['room_type']})\n"
            f"  Rate       : ${r['rate_per_night']:.2f}/night\n"
            f"  Dates      : {r['check_in_date']} → {r['check_out_date']}\n"
            f"  Guests     : {r['num_guests']}\n"
            f"  Meal Plan  : {r.get('meal_plan','none')}\n"
            f"  Source     : {r.get('booking_source','direct')}\n"
            f"  Requests   : {r.get('special_requests') or 'None'}\n")

    def format_reservation_confirmation(self, rid, d):
        return (
            f"\n=== RESERVATION CONFIRMED ===\n"
            f"  ID        : {rid}\n"
            f"  Guest     : {d.get('guest_name','N/A')}\n"
            f"  Room      : {d['room_number']}\n"
            f"  Check-in  : {d['check_in_date']}\n"
            f"  Check-out : {d['check_out_date']}\n"
            f"  Guests    : {d.get('num_guests',1)}\n"
            f"\n  Arrive after 3 PM. Bring photo ID.\n")

    def format_reservation_list(self, res, name=None):
        t = f"RESERVATIONS FOR {name.upper()}" if name else "ALL RESERVATIONS"
        lines=[f"\n=== {t} ===\n",
            f"  {'ID':<22} {'Guest':<16} {'Room':<5} {'Status':<12} {'Check-in'}",
            f"  {'-'*70}"]
        for r in res:
            n = f"{r.get('first_name','')[:8]} {r.get('last_name','')[:6]}"
            lines.append(f"  {r['reservation_id']:<22} {n:<16} "
                         f"{r['room_number']:<5} {r['status']:<12} "
                         f"{r['check_in_date']}")
        lines.append(f"\n  Total: {len(res)}")
        return "\n".join(lines)

    # ── check-in / check-out ─────────────────────────────
    def format_checkin_confirmation(self, r):
        vip = f" [{r.get('vip_status','').upper()}]" if r.get('vip_status','regular')!='regular' else ''
        return (
            f"\n=== CHECK-IN SUCCESSFUL ===\n"
            f"  Reservation : {r['reservation_id']}\n"
            f"  Guest       : {r['guest_name']}{vip}\n"
            f"  Room        : {r['room_number']} ({r['room_type']})\n"
            f"  Key Card    : {r['key_card']}\n"
            f"  Checked In  : {r['check_in_time'][:19]}\n"
            f"  Check-out   : {r['check_out_date']}\n"
            f"\n  WiFi: GrandRoyal2024 | Dial 0 for reception\n")

    def format_checkout_summary(self, r):
        return (
            f"\n=== CHECK-OUT SUMMARY ===\n"
            f"  Reservation : {r['reservation_id']}\n"
            f"  Guest       : {r['guest_name']}\n"
            f"  Room        : {r['room_number']}\n"
            f"  Nights      : {r['nights']}\n\n"
            f"  Room Charges  : ${r['room_charges']:>10.2f}\n"
            f"  Services      : ${r['services_charges']:>10.2f}\n"
            f"  Subtotal      : ${r['subtotal']:>10.2f}\n"
            f"  Tax (18%)     : ${r['tax']:>10.2f}\n"
            f"  --------------------------\n"
            f"  TOTAL         : ${r['total']:>10.2f}\n"
            f"  Paid          : ${r['total_paid']:>10.2f}\n"
            f"  BALANCE DUE   : ${r['balance_due']:>10.2f}\n\n"
            f"  Invoice: {r['invoice_id']}\n"
            f"  Thank you for staying with us!\n")

    # ── payments ─────────────────────────────────────────
    def format_payment_methods(self, methods):
        lines=["=== ACCEPTED PAYMENT METHODS ===\n"]
        for k,v in methods.items():
            lines.append(f"  • {v['name']}")
            lines.append(f"    {v['description']}  (Fee: {v['processing_fee']})")
        return "\n".join(lines)

    def format_payment_receipt(self, r, d):
        return (
            f"\n=== PAYMENT RECEIPT ===\n"
            f"  TXN ID      : {r['transaction_id']}\n"
            f"  Reservation : {d['reservation_id']}\n"
            f"  Amount      : ${r['amount']:.2f}\n"
            f"  Method      : {r['method']}\n"
            f"  Status      : COMPLETED\n"
            f"  Date        : {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")

    def format_payment_summary(self, info, rid):
        return (f"Payment summary for {rid}\n"
                f"  Paid   : ${info['total_paid']:.2f}\n"
                f"  Count  : {info['num_payments']}")

    def format_payment_history(self, info, rid):
        lines=[f"=== PAYMENTS – {rid} ===\n",
            f"  {'Date':<20} {'Method':<15} {'Amount':>10} {'Status'}",
            f"  {'-'*55}"]
        for p in info['payments']:
            lines.append(f"  {str(p.get('payment_date',''))[:19]:<20} "
                         f"{p['payment_method']:<15} "
                         f"${p['amount']:>9.2f} {p['payment_status']}")
        lines.append(f"\n  Total paid: ${info['total_paid']:.2f}")
        return "\n".join(lines)

    # ── registration card ────────────────────────────────
    def format_registration_card(self, c):
        return (
            f"\n=== REGISTRATION CARD ===\n"
            f"  {self.HOTEL}\n"
            f"  Res ID    : {c['reservation_id']}  Card: {c['card_id']}\n"
            f"  Name      : {c['first_name']} {c['last_name']}\n"
            f"  Email     : {c.get('email','N/A')}\n"
            f"  Phone     : {c.get('phone','N/A')}\n"
            f"  Address   : {c.get('address','')} {c.get('city','')} "
            f"{c.get('country','')}\n"
            f"  Nationality: {c.get('nationality','N/A')}\n"
            f"  ID        : {c.get('id_type','N/A')} {c.get('id_number','')}\n"
            f"  Room      : {c.get('room_number','N/A')}\n"
            f"  Dates     : {c.get('arrival_date','')} → {c.get('departure_date','')}\n"
            f"  Purpose   : {c.get('purpose_of_visit','')}\n"
            f"  Signed    : {'Yes' if c.get('signature_status')=='signed' else 'Pending'}\n"
            f"  Allergies : {c.get('allergies') or 'None'}\n"
            f"  Dietary   : {c.get('dietary_requirements') or 'None'}\n")

    # ── invoices ─────────────────────────────────────────
    def format_invoice(self, inv):
        lines=[f"\n=== INVOICE {inv['invoice_id']} ===",
            f"  {self.HOTEL}",
            f"  Date   : {str(inv.get('invoice_date',''))[:10]}",
            f"  Status : {inv['status'].upper()}",
            f"  Bill to: {inv['first_name']} {inv['last_name']}",
            f"           {inv.get('company') or ''}",
            f"\n  {'Item':<32} {'Qty':>4} {'Price':>9} {'Total':>9}",
            f"  {'-'*58}"]
        for i in inv.get('items',[]):
            lines.append(f"  {i['description'][:32]:<32} {i['quantity']:>4} "
                         f"${i['unit_price']:>8.2f} ${i['total_price']:>8.2f}")
        lines+=[f"  {'-'*58}",
            f"  {'Subtotal':>46}: ${inv['subtotal']:>8.2f}",
            f"  {'Tax':>46}: ${inv.get('tax_amount',0):>8.2f}",
            f"  {'TOTAL':>46}: ${inv['total_amount']:>8.2f}",
            f"  {'Paid':>46}: ${inv.get('amount_paid',0):>8.2f}",
            f"  {'Balance':>46}: ${inv.get('balance_due',0):>8.2f}"]
        return "\n".join(lines)

    def format_bill_summary(self, b):
        lines=[f"\n=== BILL SUMMARY ===",
            f"  {b['reservation_id']} | {b['guest_name']} | "
            f"Room {b['room_number']} ({b['room_type']})",
            f"  {b['check_in']} → {b['check_out']}  ({b['nights']} nights)",
            f"\n  Room: {b['nights']} × ${b['room_rate']:.2f} = ${b['room_total']:.2f}"]
        if b['services']:
            lines.append("  Services:")
            for s in b['services']:
                lines.append(f"    {s['service_name']:<30} ${s['amount']*s['quantity']:.2f}")
        lines+=[f"\n  Subtotal : ${b['subtotal']:.2f}",
            f"  Tax {b['tax_rate']:.0f}%  : ${b['tax_amount']:.2f}",
            f"  TOTAL    : ${b['total']:.2f}",
            f"  Paid     : ${b['total_paid']:.2f}",
            f"  BALANCE  : ${b['balance_due']:.2f}"]
        return "\n".join(lines)

    def format_invoice_list(self, invs, rid):
        lines=[f"=== INVOICES FOR {rid} ===\n"]
        for i in invs:
            lines.append(f"  {i['invoice_id']:<26} ${i['total_amount']:>9.2f} "
                         f"{i['status']:<10} {str(i.get('invoice_date',''))[:10]}")
        return "\n".join(lines)

    # ── guests ───────────────────────────────────────────
    def format_guest_list(self, guests):
        lines=["=== GUEST RESULTS ===\n"]
        for g in guests:
            vip = {'gold':'[GOLD]','platinum':'[PLAT]','diamond':'[DIAM]',
                   'silver':'[SILV]'}.get(g.get('vip_status'),'')
            lines.append(f"  ID:{g['guest_id']} {g['first_name']} "
                         f"{g['last_name']} {vip}")
            lines.append(f"    {g.get('email','N/A')} | {g.get('phone','N/A')} "
                         f"| {g.get('country','N/A')}")
            lines.append(f"    Stays:{g.get('total_stays',0)} "
                         f"Spent:${g.get('total_spent',0):.0f} "
                         f"Points:{g.get('loyalty_points',0)}")
            lines.append("")
        return "\n".join(lines)

    # ── promotions ───────────────────────────────────────
    def format_promotions(self, promos):
        if not promos: return "No active promotions right now."
        lines=["=== CURRENT PROMOTIONS ===\n"]
        for p in promos:
            lines.append(f"  [{p['promo_code']}] {p['promo_name']}")
            lines.append(f"    {p.get('description','')}")
            lines.append(f"    Discount: {p['discount_type']} "
                         f"{'$' if p['discount_type']=='fixed' else ''}"
                         f"{p['discount_value']}"
                         f"{'%' if p['discount_type']=='percentage' else ''}")
            lines.append(f"    Valid: {p['valid_from']} → {p['valid_to']}")
            lines.append("")
        return "\n".join(lines)

    # ── housekeeping ─────────────────────────────────────
    def format_housekeeping(self, tasks):
        if not tasks: return "No housekeeping tasks found."
        lines=["=== HOUSEKEEPING TASKS ===\n"]
        for t in tasks:
            lines.append(f"  Room {t['room_number']} | {t['task_type']:<15} | "
                         f"{t['status']:<12} | {t.get('assigned_to','Unassigned')}")
        return "\n".join(lines)

    # ── maintenance ──────────────────────────────────────
    def format_maintenance(self, reqs):
        if not reqs: return "No maintenance requests found."
        lines=["=== MAINTENANCE REQUESTS ===\n"]
        for r in reqs:
            lines.append(f"  #{r['request_id']} Room {r.get('room_number','N/A')} | "
                         f"{r['request_type']:<12} | {r['priority']:<8} | "
                         f"{r['status']}")
            lines.append(f"    {r['description'][:60]}")
            lines.append("")
        return "\n".join(lines)

    # ── activity log ─────────────────────────────────────
    def format_activity_log(self, logs):
        if not logs: return "No recent activity."
        lines=["=== RECENT ACTIVITY ===\n"]
        for l in logs[:15]:
            lines.append(f"  [{str(l.get('created_at',''))[:16]}] "
                         f"{l['action_type']}: {l['description'][:55]}")
        return "\n".join(lines)
''')


# ═══════════════════════════════════════════════════════════════
# 6. chatbot_engine.py  –  add handlers for new intents
# ═══════════════════════════════════════════════════════════════
write_file("chatbot_engine.py", r'''
"""Chatbot engine – routes intents to handlers."""
from datetime import datetime
from intent_handler import Intent, IntentRecognizer
from hotel_manager import HotelManager
from utils import Formatter

class HospitalityChatbot:
    def __init__(self):
        self.rec = IntentRecognizer()
        self.hotel = HotelManager()
        self.fmt = Formatter()
        self.ctx = {}
        self.awaiting = None

    def process_message(self, msg: str) -> str:
        if self.awaiting:
            return self._await(msg)
        intent, _, ent = self.rec.recognize(msg)
        self.ctx['intent'] = intent
        self.ctx['ent'] = ent
        MAP = {
            Intent.GREET: self._greet,
            Intent.GOODBYE: self._bye,
            Intent.HELP: self._help,
            Intent.CHECK_AVAILABILITY: self._rooms_avail,
            Intent.ROOM_INFO: self._room_info,
            Intent.ROOM_TYPES: self._room_types,
            Intent.ROOM_RATES: self._room_rates,
            Intent.MAKE_RESERVATION: self._make_res,
            Intent.VIEW_RESERVATION: self._view_res,
            Intent.CANCEL_RESERVATION: self._cancel_res,
            Intent.SEARCH_RESERVATION: self._search_res,
            Intent.LIST_RESERVATIONS: self._list_res,
            Intent.CHECK_IN: self._checkin,
            Intent.CHECK_OUT: self._checkout,
            Intent.CHECK_IN_INFO: self._ci_info,
            Intent.CHECK_OUT_INFO: self._co_info,
            Intent.PAYMENT_METHODS: self._pay_methods,
            Intent.MAKE_PAYMENT: self._make_pay,
            Intent.PAYMENT_STATUS: self._pay_status,
            Intent.VIEW_PAYMENTS: self._view_pay,
            Intent.VIEW_REG_CARD: self._view_reg,
            Intent.CREATE_REG_CARD: self._create_reg,
            Intent.VIEW_INVOICE: self._view_inv,
            Intent.GENERATE_BILL: self._gen_bill,
            Intent.LIST_INVOICES: self._list_inv,
            Intent.REGISTER_GUEST: self._reg_guest,
            Intent.FIND_GUEST: self._find_guest,
            Intent.ADD_SERVICE: self._add_svc,
            Intent.HOTEL_INFO: self._hotel_info,
            Intent.VIEW_PROMOTIONS: self._promos,
            Intent.HOUSEKEEPING_STATUS: self._hk,
            Intent.MAINTENANCE_STATUS: self._maint,
            Intent.VIEW_ACTIVITY_LOG: self._alog,
        }
        return MAP.get(intent, self._unknown)(ent)

    # ── multi-step ───────────────────────────────────────
    def _await(self, inp):
        w = self.awaiting; s = w['step']; d = w['data']
        if inp.lower() in ('cancel','abort','stop'):
            self.awaiting = None; return "Cancelled."
        if w['type']=='make_reservation': return self._res_wf(s,inp,d)
        if w['type']=='make_payment':     return self._pay_wf(s,inp,d)
        if w['type']=='register_guest':   return self._guest_wf(s,inp,d)
        if w['type']=='add_service':      return self._svc_wf(s,inp,d)
        self.awaiting=None; return "Error. Try again."

    def _res_wf(self,s,inp,d):
        if s=='guest_id':
            try:
                d['guest_id']=int(inp)
                g=self.hotel.get_guest_info(d['guest_id'])
                if not g: return "Guest not found. Try again:"
                d['guest_name']=f"{g['first_name']} {g['last_name']}"
                self.awaiting={'type':'make_reservation','step':'room_number','data':d}
                return f"Guest: {d['guest_name']}\nRoom number:"
            except: return "Enter numeric Guest ID:"
        if s=='room_number':
            d['room_number']=inp.strip()
            r=self.hotel.get_room_info(d['room_number'])
            if not r: return "Room not found:"
            if r['status']!='available': return f"Room {d['room_number']} is {r['status']}. Try another:"
            self.awaiting={'type':'make_reservation','step':'check_in_date','data':d}
            return f"Room {r['room_number']} ({r['room_type']}) ${r['rate_per_night']}/night\nCheck-in date (YYYY-MM-DD):"
        if s=='check_in_date':
            d['check_in_date']=inp.strip()
            self.awaiting={'type':'make_reservation','step':'check_out_date','data':d}
            return "Check-out date (YYYY-MM-DD):"
        if s=='check_out_date':
            d['check_out_date']=inp.strip()
            self.awaiting={'type':'make_reservation','step':'num_guests','data':d}
            return "Number of guests (Enter for 1):"
        if s=='num_guests':
            d['num_guests']=int(inp) if inp.strip() else 1
            self.awaiting={'type':'make_reservation','step':'special','data':d}
            return "Special requests (Enter to skip):"
        if s=='special':
            d['special_requests']=inp.strip()
            self.awaiting=None
            rid,msg=self.hotel.create_reservation(d['guest_id'],d['room_number'],
                d['check_in_date'],d['check_out_date'],d['num_guests'],d['special_requests'])
            return self.fmt.format_reservation_confirmation(rid,d) if rid else msg

    def _pay_wf(self,s,inp,d):
        if s=='reservation_id':
            d['reservation_id']=inp.strip().upper()
            r=self.hotel.get_reservation_details(d['reservation_id'])
            if not r: return "Not found. Try again:"
            self.awaiting={'type':'make_payment','step':'amount','data':d}
            return f"Found: {r['first_name']} {r['last_name']}\nAmount ($):"
        if s=='amount':
            try:
                d['amount']=float(inp.replace('$',''))
                self.awaiting={'type':'make_payment','step':'method','data':d}
                return "Method:\n1.Credit 2.Debit 3.Cash 4.Transfer 5.UPI 6.Wallet 7.Cheque\nChoice:"
            except: return "Valid amount:"
        if s=='method':
            mm={'1':'credit_card','2':'debit_card','3':'cash','4':'bank_transfer',
                '5':'upi','6':'digital_wallet','7':'cheque'}
            d['payment_method']=mm.get(inp.strip(),'cash')
            self.awaiting=None
            res,msg=self.hotel.process_payment(d['reservation_id'],d['amount'],d['payment_method'])
            return self.fmt.format_payment_receipt(res,d) if res else msg

    def _guest_wf(self,s,inp,d):
        fields=[('first_name','Last name:'),('last_name','Email:'),
                ('email','Phone:'),('phone','Country:'),
                ('country','ID type (Passport/Driver License):'),
                ('id_type','ID number:'),('id_number',None)]
        idx=next((i for i,(f,_) in enumerate(fields) if f==s),-1)
        if idx<0: self.awaiting=None; return "Error."
        d[s]=inp.strip()
        if idx+1<len(fields):
            nf,np=fields[idx+1]
            if np:
                self.awaiting={'type':'register_guest','step':nf,'data':d}
                return np
        self.awaiting=None
        gid=self.hotel.register_guest(d)
        return f"Guest registered! ID: {gid}\n  {d['first_name']} {d['last_name']}"

    def _svc_wf(self,s,inp,d):
        if s=='reservation_id':
            d['reservation_id']=inp.strip().upper()
            r=self.hotel.get_reservation_details(d['reservation_id'])
            if not r: return "Not found:"
            self.awaiting={'type':'add_service','step':'name','data':d}
            return "Service (1.Room Svc 2.Laundry 3.Spa 4.Minibar 5.Transfer 6.Other):"
        if s=='name':
            sm={'1':'Room Service','2':'Laundry','3':'Spa','4':'Mini Bar','5':'Airport Transfer','6':'Other'}
            d['service_name']=sm.get(inp.strip(),inp.strip().title())
            self.awaiting={'type':'add_service','step':'amount','data':d}
            return f"Amount for '{d['service_name']}' ($):"
        if s=='amount':
            try:
                d['amount']=float(inp.replace('$',''))
                self.awaiting=None
                ok,msg=self.hotel.add_service(d['reservation_id'],d['service_name'],d['amount'])
                return f"{msg}\n  ${d['amount']:.2f}"
            except: return "Valid amount:"

    # ── intent handlers ──────────────────────────────────
    def _greet(self,e):
        h=datetime.now().hour
        g="Good morning" if h<12 else ("Good afternoon" if h<17 else "Good evening")
        return (f"{g}! Welcome to {self.hotel.HOTEL_NAME}!\n\n"
                "I can help with rooms, reservations, check-in/out, payments,\n"
                "registration cards, invoices, guest management and more.\n"
                "Type 'help' for commands.")

    def _bye(self,e):
        return "Thank you! We hope you enjoy your stay. Goodbye!"

    def _help(self,e):
        return ("=== HELP ===\n\n"
            "ROOMS: 'check availability' | 'room types' | 'room 301'\n"
            "RESERVATIONS: 'make reservation' | 'view reservation RES-2024-001'\n"
            "  'cancel reservation …' | 'list reservations' | 'search reservation for John'\n"
            "CHECK-IN/OUT: 'check in RES-…' | 'check out RES-…' | 'check-in info'\n"
            "PAYMENTS: 'payment methods' | 'make payment' | 'view payments RES-…'\n"
            "CARDS: 'view registration card RES-…'\n"
            "INVOICES: 'generate bill for RES-…' | 'view invoice INV-…'\n"
            "GUESTS: 'register guest' | 'find guest John'\n"
            "SERVICES: 'add service charge'\n"
            "EXTRAS: 'promotions' | 'housekeeping status' | 'maintenance status'\n"
            "  'activity log' | 'hotel info'\n"
            "Type 'bye' to exit.")

    def _rooms_avail(self,e):
        rms=self.hotel.check_room_availability(e.get('room_type'))
        return self.fmt.format_room_list(rms) if rms else "No rooms available."

    def _room_info(self,e):
        rn=e.get('room_number')
        if not rn: return "Specify room number, e.g. 'room 301'"
        r=self.hotel.get_room_info(rn)
        return self.fmt.format_room_detail(r) if r else f"Room {rn} not found."

    def _room_types(self,e): return self.fmt.format_room_types(self.hotel.get_room_types_and_rates())
    def _room_rates(self,e): return self.fmt.format_room_rates(self.hotel.get_room_types_and_rates())

    def _make_res(self,e):
        self.awaiting={'type':'make_reservation','step':'guest_id','data':{}}
        return "New reservation!\n(Type 'cancel' to abort)\n\nGuest ID:"

    def _view_res(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        r=self.hotel.get_reservation_details(rid)
        return self.fmt.format_reservation_detail(r) if r else "Not found."

    def _cancel_res(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        ok,msg=self.hotel.cancel_reservation(rid); return msg

    def _search_res(self,e):
        n=e.get('guest_name')
        if not n: return "Provide guest name."
        r=self.hotel.search_reservations(guest_name=n)
        return self.fmt.format_reservation_list(r,n) if r else "None found."

    def _list_res(self,e):
        r=self.hotel.search_reservations()
        return self.fmt.format_reservation_list(r) if r else "No reservations."

    def _checkin(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        res,msg=self.hotel.process_checkin(rid)
        return self.fmt.format_checkin_confirmation(res) if res else msg

    def _checkout(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        res,msg=self.hotel.process_checkout(rid)
        return self.fmt.format_checkout_summary(res) if res else msg

    def _ci_info(self,e):
        t=self.hotel.db.get_config('check_in_time','3:00 PM')
        return (f"Check-in: {t} onwards\n"
                "Bring photo ID + reservation confirmation.\n"
                "Process: ID → sign reg card → key card → room")

    def _co_info(self,e):
        t=self.hotel.db.get_config('check_out_time','11:00 AM')
        return (f"Check-out: by {t}\n"
                "Late checkout available (charges apply).\n"
                "Process: review folio → settle balance → return keys")

    def _pay_methods(self,e):
        return self.fmt.format_payment_methods(self.hotel.get_accepted_payment_methods())

    def _make_pay(self,e):
        rid=e.get('reservation_id')
        if rid:
            self.awaiting={'type':'make_payment','step':'amount','data':{'reservation_id':rid}}
            return f"Payment for {rid}\nAmount ($):"
        self.awaiting={'type':'make_payment','step':'reservation_id','data':{}}
        return "Process payment\n(Type 'cancel' to abort)\n\nReservation ID:"

    def _pay_status(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        return self.fmt.format_payment_summary(self.hotel.get_payment_info(rid),rid)

    def _view_pay(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        return self.fmt.format_payment_history(self.hotel.get_payment_info(rid),rid)

    def _view_reg(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        c=self.hotel.get_registration_card(rid)
        return self.fmt.format_registration_card(c) if c else "No card found (created at check-in)."

    def _create_reg(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        cid,msg=self.hotel.create_registration_card(rid)
        return f"{msg} (Card #{cid})" if cid else msg

    def _view_inv(self,e):
        iid=e.get('invoice_id')
        if not iid: return "Provide Invoice ID."
        inv=self.hotel.get_invoice_details(iid)
        return self.fmt.format_invoice(inv) if inv else "Not found."

    def _gen_bill(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        b=self.hotel.generate_bill_summary(rid)
        return self.fmt.format_bill_summary(b) if b else "Not found."

    def _list_inv(self,e):
        rid=e.get('reservation_id')
        if not rid: return "Provide Reservation ID."
        invs=self.hotel.get_invoices_for_reservation(rid)
        return self.fmt.format_invoice_list(invs,rid) if invs else "No invoices."

    def _reg_guest(self,e):
        self.awaiting={'type':'register_guest','step':'first_name','data':{}}
        return "Register guest\n(Type 'cancel' to abort)\n\nFirst name:"

    def _find_guest(self,e):
        n=e.get('guest_name')
        if not n: return "Provide guest name."
        g=self.hotel.find_guest(n)
        return self.fmt.format_guest_list(g) if g else "Not found."

    def _add_svc(self,e):
        rid=e.get('reservation_id')
        if rid:
            self.awaiting={'type':'add_service','step':'name','data':{'reservation_id':rid}}
            return "Service (1.Room Svc 2.Laundry 3.Spa 4.Minibar 5.Transfer 6.Other):"
        self.awaiting={'type':'add_service','step':'reservation_id','data':{}}
        return "Add service\n(Type 'cancel' to abort)\n\nReservation ID:"

    def _hotel_info(self,e):
        return (f"=== {self.hotel.HOTEL_NAME} ===\n"
                f"  {self.hotel.HOTEL_ADDRESS}\n"
                f"  Phone: {self.hotel.HOTEL_PHONE}\n"
                f"  Email: {self.hotel.HOTEL_EMAIL}\n"
                f"  WiFi : {self.hotel.db.get_config('wifi_password','N/A')}\n"
                f"  Pool : {self.hotel.db.get_config('pool_hours','')}\n"
                f"  Gym  : {self.hotel.db.get_config('gym_hours','')}\n"
                f"  Spa  : {self.hotel.db.get_config('spa_hours','')}\n"
                f"  Restaurant: {self.hotel.db.get_config('restaurant_hours','')}")

    def _promos(self,e):
        return self.fmt.format_promotions(self.hotel.get_promotions())

    def _hk(self,e):
        return self.fmt.format_housekeeping(self.hotel.get_housekeeping())

    def _maint(self,e):
        return self.fmt.format_maintenance(self.hotel.get_maintenance())

    def _alog(self,e):
        return self.fmt.format_activity_log(self.hotel.get_activity_log())

    def _unknown(self,e):
        return ("I didn't understand that. Try:\n"
                "  'check availability' | 'make reservation' | 'check in'\n"
                "  'payment methods' | 'hotel info' | 'help'")
''')


# ═══════════════════════════════════════════════════════════════
# 7. app.py  –  Flask web app, new API endpoints
# ═══════════════════════════════════════════════════════════════
write_file("app.py", r'''
"""Flask web app – serves UI and /api/chat endpoint."""
from flask import Flask, render_template, request, jsonify
from chatbot_engine import HospitalityChatbot
from hotel_manager import HotelManager
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)
chatbot = HospitalityChatbot()
hotel   = HotelManager()

@app.context_processor
def _globals():
    return dict(hotel_name=hotel.HOTEL_NAME, now=datetime.now())

# ── pages ────────────────────────────────────────────────
@app.route("/")
def index():              return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    rooms = hotel.get_all_rooms_status()
    res   = hotel.search_reservations()
    stats = dict(
        total_rooms=len(rooms),
        available_rooms=sum(1 for r in rooms if r['status']=='available'),
        occupied_rooms=sum(1 for r in rooms if r['status']=='occupied'),
        maintenance_rooms=sum(1 for r in rooms if r['status']=='maintenance'),
        reserved_rooms=sum(1 for r in rooms if r['status']=='reserved'),
        cleaning_rooms=sum(1 for r in rooms if r['status']=='cleaning'),
        total_reservations=len(res),
        confirmed=sum(1 for r in res if r['status']=='confirmed'),
        checked_in=sum(1 for r in res if r['status']=='checked_in'),
        checked_out=sum(1 for r in res if r['status']=='checked_out'),
        cancelled=sum(1 for r in res if r['status']=='cancelled'),
        occupancy_rate=round(sum(1 for r in rooms if r['status']=='occupied')/max(len(rooms),1)*100))
    return render_template("dashboard.html", stats=stats, rooms=rooms,
                           reservations=res[:10])

@app.route("/reservations")
def reservations_page():
    sf = request.args.get("status")
    return render_template("reservations.html",
        reservations=hotel.search_reservations(status=sf),
        current_filter=sf)

@app.route("/rooms")
def rooms_page():
    return render_template("rooms.html",
        rooms=hotel.get_all_rooms_status(),
        room_types=hotel.get_room_types_and_rates())

@app.route("/guests")
def guests_page():
    s = request.args.get("search","")
    return render_template("guests.html",
        guests=hotel.find_guest(s) if s else [], search=s)

@app.route("/invoices")
def invoices_page():      return render_template("invoices.html")

# ── chat API ─────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    msg = (request.get_json() or {}).get("message","").strip()
    if not msg: return jsonify(response="Please type something.",status="error")
    try:
        return jsonify(response=chatbot.process_message(msg),
                       status="success",
                       timestamp=datetime.now().strftime("%H:%M"))
    except Exception as ex:
        return jsonify(response=f"Error: {ex}", status="error")

# ── data APIs ────────────────────────────────────────────
@app.route("/api/stats")
def api_stats():
    rooms=hotel.get_all_rooms_status()
    res=hotel.search_reservations()
    return jsonify(
        total_rooms=len(rooms),
        available=sum(1 for r in rooms if r['status']=='available'),
        occupied=sum(1 for r in rooms if r['status']=='occupied'),
        reservations=len(res),
        checked_in=sum(1 for r in res if r['status']=='checked_in'))

@app.route("/api/rooms")
def api_rooms():
    avail = request.args.get("available","false").lower()=="true"
    rt    = request.args.get("type")
    rms   = hotel.check_room_availability(rt) if avail else hotel.get_all_rooms_status()
    return jsonify(rooms=rms, count=len(rms))

@app.route("/api/reservations")
def api_reservations():
    return jsonify(reservations=hotel.search_reservations(
        guest_name=request.args.get("guest"),
        status=request.args.get("status")))

@app.route("/api/reservations/<rid>")
def api_res_detail(rid):
    r=hotel.get_reservation_details(rid)
    return jsonify(reservation=r) if r else (jsonify(error="Not found"),404)

@app.route("/api/promotions")
def api_promos():
    return jsonify(promotions=hotel.get_promotions())

@app.route("/api/activity-log")
def api_alog():
    return jsonify(logs=hotel.get_activity_log(30))

if __name__=="__main__":
    print("\n  Grand Royal Hotel – Web Chatbot")
    print("  http://localhost:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
''')


# ═══════════════════════════════════════════════════════════════
# 8. main.py  –  CLI (unchanged concept, just ensure imports)
# ═══════════════════════════════════════════════════════════════
write_file("main.py", r'''
#!/usr/bin/env python3
"""CLI chatbot – python main.py"""
from chatbot_engine import HospitalityChatbot

def main():
    bot = HospitalityChatbot()
    print("\n" + "="*55)
    print("  GRAND ROYAL HOTEL – AI Hospitality Chatbot (CLI)")
    print("="*55)
    print("  'hello' to start | 'help' for commands | 'bye' to exit")
    print("  Sample: Guests 1-10, Reservations RES-2024-001..010\n")
    while True:
        try:
            inp = input("\nYou: ").strip()
            if not inp: continue
            if inp.lower() in ("exit","quit","q"):
                print("\n"+bot.process_message("goodbye")); break
            print(f"\nAssistant:\n{bot.process_message(inp)}")
        except KeyboardInterrupt:
            print("\n\n"+bot.process_message("goodbye")); break
        except Exception as ex:
            print(f"\nError: {ex}")

if __name__=="__main__":
    main()
''')


# ═══════════════════════════════════════════════════════════════
# DONE
# ═══════════════════════════════════════════════════════════════
print(f"""
{'='*60}
  ✅  All 8 core files rewritten!

  Files updated:
    database.py        – 17-table adapter
    models.py          – extended enums
    hotel_manager.py   – full business logic
    intent_handler.py  – new intents (promotions, HK, etc.)
    utils.py           – formatters for all entities
    chatbot_engine.py  – handlers for every intent
    app.py             – Flask + new API endpoints
    main.py            – CLI entry point

  Next steps:

    1. Build the database (if not done yet):
       python setup_database.py --reset

    2. Start the web UI:
       python app.py
       → open http://localhost:5000

    3. Or use the CLI:
       python main.py

  The templates (templates/) and static files (static/)
  from the previous setup remain compatible – no changes needed.
{'='*60}
""")