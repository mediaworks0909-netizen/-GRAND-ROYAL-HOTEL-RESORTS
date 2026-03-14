"""
Database layer for the Hospitality Management System.
Uses SQLite for persistent storage of all hotel data.
"""

import sqlite3
import os
from datetime import datetime


class HotelDatabase:
    """Manages all database operations for the hotel system."""

    def __init__(self, db_name="hotel_management.db"):
        self.db_name = db_name
        self.conn = None
        self.cursor = None
        self.connect()
        self.create_tables()
        self._seed_initial_data()

    def connect(self):
        """Establish database connection."""
        self.conn = sqlite3.connect(self.db_name)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def create_tables(self):
        """Create all necessary tables for the hotel system."""

        # Rooms Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                room_id INTEGER PRIMARY KEY,
                room_number TEXT UNIQUE NOT NULL,
                room_type TEXT NOT NULL,
                floor INTEGER NOT NULL,
                capacity INTEGER NOT NULL,
                rate_per_night REAL NOT NULL,
                status TEXT DEFAULT 'available',
                amenities TEXT,
                description TEXT
            )
        ''')

        # Guests Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS guests (
                guest_id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                address TEXT,
                city TEXT,
                country TEXT,
                id_type TEXT,
                id_number TEXT,
                date_of_birth TEXT,
                nationality TEXT,
                vip_status TEXT DEFAULT 'regular',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Reservations Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS reservations (
                reservation_id TEXT PRIMARY KEY,
                guest_id INTEGER NOT NULL,
                room_id INTEGER NOT NULL,
                check_in_date TEXT NOT NULL,
                check_out_date TEXT NOT NULL,
                num_guests INTEGER DEFAULT 1,
                status TEXT DEFAULT 'confirmed',
                special_requests TEXT,
                booking_source TEXT DEFAULT 'direct',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (guest_id) REFERENCES guests(guest_id),
                FOREIGN KEY (room_id) REFERENCES rooms(room_id)
            )
        ''')

        # Check-in/Check-out Records
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS checkin_checkout (
                record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT NOT NULL,
                guest_id INTEGER NOT NULL,
                room_id INTEGER NOT NULL,
                check_in_time TEXT,
                check_out_time TEXT,
                checked_in_by TEXT,
                checked_out_by TEXT,
                key_card_number TEXT,
                status TEXT DEFAULT 'checked_in',
                FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id),
                FOREIGN KEY (guest_id) REFERENCES guests(guest_id),
                FOREIGN KEY (room_id) REFERENCES rooms(room_id)
            )
        ''')

        # Registration Cards
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS registration_cards (
                card_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT NOT NULL,
                guest_id INTEGER NOT NULL,
                room_number TEXT,
                arrival_date TEXT,
                departure_date TEXT,
                purpose_of_visit TEXT,
                coming_from TEXT,
                going_to TEXT,
                vehicle_number TEXT,
                signature_status TEXT DEFAULT 'pending',
                id_proof_collected INTEGER DEFAULT 0,
                terms_accepted INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id),
                FOREIGN KEY (guest_id) REFERENCES guests(guest_id)
            )
        ''')

        # Payments Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS payments (
                payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT NOT NULL,
                guest_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                payment_status TEXT DEFAULT 'pending',
                transaction_id TEXT,
                card_last_four TEXT,
                payment_date TEXT DEFAULT CURRENT_TIMESTAMP,
                description TEXT,
                FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id),
                FOREIGN KEY (guest_id) REFERENCES guests(guest_id)
            )
        ''')

        # Invoices Table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id TEXT PRIMARY KEY,
                reservation_id TEXT NOT NULL,
                guest_id INTEGER NOT NULL,
                invoice_date TEXT DEFAULT CURRENT_TIMESTAMP,
                subtotal REAL NOT NULL,
                tax_amount REAL DEFAULT 0,
                discount_amount REAL DEFAULT 0,
                total_amount REAL NOT NULL,
                status TEXT DEFAULT 'unpaid',
                due_date TEXT,
                notes TEXT,
                FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id),
                FOREIGN KEY (guest_id) REFERENCES guests(guest_id)
            )
        ''')

        # Invoice Line Items
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS invoice_items (
                item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id TEXT NOT NULL,
                description TEXT NOT NULL,
                quantity INTEGER DEFAULT 1,
                unit_price REAL NOT NULL,
                total_price REAL NOT NULL,
                category TEXT,
                FOREIGN KEY (invoice_id) REFERENCES invoices(invoice_id)
            )
        ''')

        # Services / Charges
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS services (
                service_id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_id TEXT NOT NULL,
                service_name TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL,
                quantity INTEGER DEFAULT 1,
                service_date TEXT DEFAULT CURRENT_TIMESTAMP,
                category TEXT,
                FOREIGN KEY (reservation_id) REFERENCES reservations(reservation_id)
            )
        ''')

        self.conn.commit()

    def _seed_initial_data(self):
        """Seed the database with sample room data if empty."""
        self.cursor.execute("SELECT COUNT(*) FROM rooms")
        count = self.cursor.fetchone()[0]

        if count == 0:
            rooms = [
                ('101', 'Standard', 1, 2, 100.00, 'available',
                 'WiFi, TV, AC, Mini Bar', 'Cozy standard room'),
                ('102', 'Standard', 1, 2, 100.00, 'available',
                 'WiFi, TV, AC, Mini Bar', 'Cozy standard room'),
                ('103', 'Standard', 1, 2, 100.00, 'occupied',
                 'WiFi, TV, AC, Mini Bar', 'Cozy standard room'),
                ('201', 'Deluxe', 2, 3, 180.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Balcony, Bathtub',
                 'Spacious deluxe room with city view'),
                ('202', 'Deluxe', 2, 3, 180.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Balcony, Bathtub',
                 'Spacious deluxe room with city view'),
                ('203', 'Deluxe', 2, 3, 180.00, 'maintenance',
                 'WiFi, TV, AC, Mini Bar, Balcony, Bathtub',
                 'Spacious deluxe room with city view'),
                ('301', 'Suite', 3, 4, 350.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Balcony, Bathtub, Living Area, Kitchen',
                 'Luxury suite with panoramic view'),
                ('302', 'Suite', 3, 4, 350.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Balcony, Bathtub, Living Area, Kitchen',
                 'Luxury suite with panoramic view'),
                ('401', 'Presidential', 4, 6, 750.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Balcony, Jacuzzi, Living Area, Kitchen, Office',
                 'Premium presidential suite'),
                ('402', 'Penthouse', 4, 4, 1000.00, 'available',
                 'WiFi, TV, AC, Mini Bar, Terrace, Jacuzzi, Living Area, Kitchen, Private Pool',
                 'Exclusive penthouse with private pool'),
            ]

            self.cursor.executemany('''
                INSERT INTO rooms (room_number, room_type, floor, capacity,
                                   rate_per_night, status, amenities, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', rooms)

            # Seed sample guests
            guests = [
                ('John', 'Smith', 'john.smith@email.com', '+1-555-0101',
                 '123 Main St', 'New York', 'USA', 'Passport', 'P12345678',
                 '1985-03-15', 'American', 'gold'),
                ('Emily', 'Johnson', 'emily.j@email.com', '+1-555-0102',
                 '456 Oak Ave', 'Los Angeles', 'USA', 'Driver License',
                 'DL98765432', '1990-07-22', 'American', 'regular'),
                ('Raj', 'Patel', 'raj.patel@email.com', '+91-9876543210',
                 '789 MG Road', 'Mumbai', 'India', 'Passport', 'IN87654321',
                 '1988-11-10', 'Indian', 'platinum'),
                ('Sophie', 'Martin', 'sophie.m@email.com', '+33-555-0103',
                 '10 Rue de Paris', 'Paris', 'France', 'Passport', 'FR11223344',
                 '1992-01-28', 'French', 'regular'),
            ]

            self.cursor.executemany('''
                INSERT INTO guests (first_name, last_name, email, phone,
                                    address, city, country, id_type, id_number,
                                    date_of_birth, nationality, vip_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', guests)

            # Seed sample reservations
            reservations = [
                ('RES-2024-001', 1, 3, '2024-12-20', '2024-12-25', 2,
                 'checked_in', 'Late check-out requested', 'direct'),
                ('RES-2024-002', 2, 7, '2024-12-22', '2024-12-28', 2,
                 'confirmed', 'Extra pillows', 'booking.com'),
                ('RES-2024-003', 3, 9, '2024-12-18', '2024-12-30', 3,
                 'checked_in', 'Airport pickup arranged', 'direct'),
                ('RES-2024-004', 4, 1, '2025-01-05', '2025-01-10', 1,
                 'confirmed', None, 'expedia'),
            ]

            self.cursor.executemany('''
                INSERT INTO reservations (reservation_id, guest_id, room_id,
                                          check_in_date, check_out_date,
                                          num_guests, status, special_requests,
                                          booking_source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', reservations)

            self.conn.commit()

    # ─── ROOM OPERATIONS ────────────────────────────────────────────
    def get_all_rooms(self):
        self.cursor.execute("SELECT * FROM rooms")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_available_rooms(self, room_type=None):
        if room_type:
            self.cursor.execute(
                "SELECT * FROM rooms WHERE status='available' AND room_type=?",
                (room_type,))
        else:
            self.cursor.execute(
                "SELECT * FROM rooms WHERE status='available'")
        return [dict(row) for row in self.cursor.fetchall()]

    def get_room_by_number(self, room_number):
        self.cursor.execute(
            "SELECT * FROM rooms WHERE room_number=?", (room_number,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def update_room_status(self, room_id, status):
        self.cursor.execute(
            "UPDATE rooms SET status=? WHERE room_id=?", (status, room_id))
        self.conn.commit()

    # ─── GUEST OPERATIONS ───────────────────────────────────────────
    def get_guest_by_id(self, guest_id):
        self.cursor.execute(
            "SELECT * FROM guests WHERE guest_id=?", (guest_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def get_guest_by_name(self, name):
        self.cursor.execute(
            "SELECT * FROM guests WHERE first_name LIKE ? OR last_name LIKE ?",
            (f'%{name}%', f'%{name}%'))
        return [dict(row) for row in self.cursor.fetchall()]

    def add_guest(self, guest_data):
        self.cursor.execute('''
            INSERT INTO guests (first_name, last_name, email, phone,
                                address, city, country, id_type, id_number,
                                date_of_birth, nationality, vip_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            guest_data['first_name'], guest_data['last_name'],
            guest_data.get('email', ''), guest_data.get('phone', ''),
            guest_data.get('address', ''), guest_data.get('city', ''),
            guest_data.get('country', ''), guest_data.get('id_type', ''),
            guest_data.get('id_number', ''), guest_data.get('date_of_birth', ''),
            guest_data.get('nationality', ''),
            guest_data.get('vip_status', 'regular')
        ))
        self.conn.commit()
        return self.cursor.lastrowid

    # ─── RESERVATION OPERATIONS ─────────────────────────────────────
    def get_reservation(self, reservation_id):
        self.cursor.execute('''
            SELECT r.*, g.first_name, g.last_name, g.email, g.phone,
                   rm.room_number, rm.room_type, rm.rate_per_night
            FROM reservations r
            JOIN guests g ON r.guest_id = g.guest_id
            JOIN rooms rm ON r.room_id = rm.room_id
            WHERE r.reservation_id = ?
        ''', (reservation_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def get_reservations_by_guest(self, guest_id):
        self.cursor.execute('''
            SELECT r.*, rm.room_number, rm.room_type
            FROM reservations r
            JOIN rooms rm ON r.room_id = rm.room_id
            WHERE r.guest_id = ?
            ORDER BY r.check_in_date DESC
        ''', (guest_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def get_all_reservations(self, status=None):
        if status:
            self.cursor.execute('''
                SELECT r.*, g.first_name, g.last_name,
                       rm.room_number, rm.room_type
                FROM reservations r
                JOIN guests g ON r.guest_id = g.guest_id
                JOIN rooms rm ON r.room_id = rm.room_id
                WHERE r.status = ?
                ORDER BY r.check_in_date
            ''', (status,))
        else:
            self.cursor.execute('''
                SELECT r.*, g.first_name, g.last_name,
                       rm.room_number, rm.room_type
                FROM reservations r
                JOIN guests g ON r.guest_id = g.guest_id
                JOIN rooms rm ON r.room_id = rm.room_id
                ORDER BY r.check_in_date
            ''')
        return [dict(row) for row in self.cursor.fetchall()]

    def create_reservation(self, res_data):
        self.cursor.execute('''
            INSERT INTO reservations (reservation_id, guest_id, room_id,
                                       check_in_date, check_out_date,
                                       num_guests, status, special_requests,
                                       booking_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            res_data['reservation_id'], res_data['guest_id'],
            res_data['room_id'], res_data['check_in_date'],
            res_data['check_out_date'], res_data.get('num_guests', 1),
            res_data.get('status', 'confirmed'),
            res_data.get('special_requests', ''),
            res_data.get('booking_source', 'direct')
        ))
        self.conn.commit()

    def update_reservation_status(self, reservation_id, status):
        self.cursor.execute('''
            UPDATE reservations SET status=?, updated_at=?
            WHERE reservation_id=?
        ''', (status, datetime.now().isoformat(), reservation_id))
        self.conn.commit()

    def cancel_reservation(self, reservation_id):
        self.update_reservation_status(reservation_id, 'cancelled')

    # ─── CHECK-IN / CHECK-OUT OPERATIONS ────────────────────────────
    def create_checkin_record(self, data):
        self.cursor.execute('''
            INSERT INTO checkin_checkout (reservation_id, guest_id, room_id,
                                          check_in_time, checked_in_by,
                                          key_card_number, status)
            VALUES (?, ?, ?, ?, ?, ?, 'checked_in')
        ''', (
            data['reservation_id'], data['guest_id'], data['room_id'],
            data['check_in_time'], data.get('checked_in_by', 'system'),
            data.get('key_card_number', '')
        ))
        self.conn.commit()
        return self.cursor.lastrowid

    def process_checkout(self, reservation_id):
        self.cursor.execute('''
            UPDATE checkin_checkout SET check_out_time=?, status='checked_out',
                                        checked_out_by='system'
            WHERE reservation_id=? AND status='checked_in'
        ''', (datetime.now().isoformat(), reservation_id))
        self.conn.commit()

    def get_checkin_record(self, reservation_id):
        self.cursor.execute('''
            SELECT * FROM checkin_checkout WHERE reservation_id=?
        ''', (reservation_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    # ─── REGISTRATION CARD OPERATIONS ───────────────────────────────
    def create_registration_card(self, data):
        self.cursor.execute('''
            INSERT INTO registration_cards (reservation_id, guest_id,
                                             room_number, arrival_date,
                                             departure_date, purpose_of_visit,
                                             coming_from, going_to,
                                             vehicle_number, signature_status,
                                             id_proof_collected, terms_accepted)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['reservation_id'], data['guest_id'],
            data.get('room_number', ''), data.get('arrival_date', ''),
            data.get('departure_date', ''),
            data.get('purpose_of_visit', 'leisure'),
            data.get('coming_from', ''), data.get('going_to', ''),
            data.get('vehicle_number', ''),
            data.get('signature_status', 'pending'),
            data.get('id_proof_collected', 0),
            data.get('terms_accepted', 0)
        ))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_registration_card(self, reservation_id):
        self.cursor.execute('''
            SELECT rc.*, g.first_name, g.last_name, g.email, g.phone,
                   g.address, g.city, g.country, g.id_type, g.id_number,
                   g.nationality, g.date_of_birth
            FROM registration_cards rc
            JOIN guests g ON rc.guest_id = g.guest_id
            WHERE rc.reservation_id = ?
        ''', (reservation_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    # ─── PAYMENT OPERATIONS ─────────────────────────────────────────
    def add_payment(self, payment_data):
        self.cursor.execute('''
            INSERT INTO payments (reservation_id, guest_id, amount,
                                   payment_method, payment_status,
                                   transaction_id, card_last_four, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            payment_data['reservation_id'], payment_data['guest_id'],
            payment_data['amount'], payment_data['payment_method'],
            payment_data.get('payment_status', 'completed'),
            payment_data.get('transaction_id', ''),
            payment_data.get('card_last_four', ''),
            payment_data.get('description', '')
        ))
        self.conn.commit()
        return self.cursor.lastrowid

    def get_payments_by_reservation(self, reservation_id):
        self.cursor.execute('''
            SELECT * FROM payments WHERE reservation_id=?
            ORDER BY payment_date DESC
        ''', (reservation_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def get_payment_summary(self, reservation_id):
        self.cursor.execute('''
            SELECT SUM(amount) as total_paid,
                   COUNT(*) as num_payments
            FROM payments
            WHERE reservation_id=? AND payment_status='completed'
        ''', (reservation_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else {'total_paid': 0, 'num_payments': 0}

    # ─── INVOICE OPERATIONS ─────────────────────────────────────────
    def create_invoice(self, invoice_data):
        self.cursor.execute('''
            INSERT INTO invoices (invoice_id, reservation_id, guest_id,
                                   subtotal, tax_amount, discount_amount,
                                   total_amount, status, due_date, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            invoice_data['invoice_id'], invoice_data['reservation_id'],
            invoice_data['guest_id'], invoice_data['subtotal'],
            invoice_data.get('tax_amount', 0),
            invoice_data.get('discount_amount', 0),
            invoice_data['total_amount'],
            invoice_data.get('status', 'unpaid'),
            invoice_data.get('due_date', ''),
            invoice_data.get('notes', '')
        ))
        self.conn.commit()

    def add_invoice_item(self, item_data):
        self.cursor.execute('''
            INSERT INTO invoice_items (invoice_id, description, quantity,
                                        unit_price, total_price, category)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            item_data['invoice_id'], item_data['description'],
            item_data.get('quantity', 1), item_data['unit_price'],
            item_data['total_price'], item_data.get('category', 'room')
        ))
        self.conn.commit()

    def get_invoice(self, invoice_id):
        self.cursor.execute('''
            SELECT i.*, g.first_name, g.last_name, g.email, g.phone,
                   g.address, g.city, g.country
            FROM invoices i
            JOIN guests g ON i.guest_id = g.guest_id
            WHERE i.invoice_id = ?
        ''', (invoice_id,))
        row = self.cursor.fetchone()
        return dict(row) if row else None

    def get_invoice_items(self, invoice_id):
        self.cursor.execute(
            "SELECT * FROM invoice_items WHERE invoice_id=?", (invoice_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def get_invoices_by_reservation(self, reservation_id):
        self.cursor.execute('''
            SELECT * FROM invoices WHERE reservation_id=?
            ORDER BY invoice_date DESC
        ''', (reservation_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    # ─── SERVICE OPERATIONS ─────────────────────────────────────────
    def add_service_charge(self, service_data):
        self.cursor.execute('''
            INSERT INTO services (reservation_id, service_name, description,
                                   amount, quantity, category)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            service_data['reservation_id'], service_data['service_name'],
            service_data.get('description', ''), service_data['amount'],
            service_data.get('quantity', 1),
            service_data.get('category', 'general')
        ))
        self.conn.commit()

    def get_services_by_reservation(self, reservation_id):
        self.cursor.execute(
            "SELECT * FROM services WHERE reservation_id=?",
            (reservation_id,))
        return [dict(row) for row in self.cursor.fetchall()]