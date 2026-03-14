"""
Hotel Manager: Business logic layer for all hotel operations.
"""

import uuid
from datetime import datetime, timedelta
from database import HotelDatabase
from models import (
    RoomStatus, ReservationStatus, PaymentMethod,
    PAYMENT_METHOD_INFO
)


class HotelManager:
    """Handles all hotel management business logic."""

    TAX_RATE = 0.18  # 18% tax
    HOTEL_NAME = "Grand Royal Hotel & Resorts"
    HOTEL_ADDRESS = "123 Luxury Avenue, Downtown, NY 10001"
    HOTEL_PHONE = "+1-800-555-HOTEL"
    HOTEL_EMAIL = "info@grandroyalhotel.com"

    def __init__(self):
        self.db = HotelDatabase()

    # ─── ROOM MANAGEMENT ────────────────────────────────────────────
    def check_room_availability(self, room_type=None):
        """Get available rooms, optionally filtered by type."""
        rooms = self.db.get_available_rooms(room_type)
        return rooms

    def get_room_info(self, room_number):
        """Get detailed room information."""
        return self.db.get_room_by_number(room_number)

    def get_all_rooms_status(self):
        """Get status of all rooms."""
        return self.db.get_all_rooms()

    def get_room_types_and_rates(self):
        """Get unique room types with their rates."""
        rooms = self.db.get_all_rooms()
        types = {}
        for room in rooms:
            rt = room['room_type']
            if rt not in types:
                types[rt] = {
                    'type': rt,
                    'rate': room['rate_per_night'],
                    'amenities': room['amenities'],
                    'capacity': room['capacity'],
                    'available_count': 0
                }
            if room['status'] == 'available':
                types[rt]['available_count'] += 1
        return list(types.values())

    # ─── RESERVATION MANAGEMENT ─────────────────────────────────────
    def create_reservation(self, guest_id, room_number, check_in, check_out,
                           num_guests=1, special_requests='',
                           booking_source='direct'):
        """Create a new reservation."""
        room = self.db.get_room_by_number(room_number)
        if not room:
            return None, "Room not found."
        if room['status'] != 'available':
            return None, f"Room {room_number} is not available (current status: {room['status']})."

        guest = self.db.get_guest_by_id(guest_id)
        if not guest:
            return None, "Guest not found. Please register the guest first."

        reservation_id = f"RES-{datetime.now().strftime('%Y')}-{str(uuid.uuid4())[:8].upper()}"

        res_data = {
            'reservation_id': reservation_id,
            'guest_id': guest_id,
            'room_id': room['room_id'],
            'check_in_date': check_in,
            'check_out_date': check_out,
            'num_guests': num_guests,
            'status': 'confirmed',
            'special_requests': special_requests,
            'booking_source': booking_source
        }

        self.db.create_reservation(res_data)
        self.db.update_room_status(room['room_id'], 'reserved')

        return reservation_id, "Reservation created successfully!"

    def get_reservation_details(self, reservation_id):
        """Get complete reservation details."""
        return self.db.get_reservation(reservation_id)

    def search_reservations(self, guest_name=None, status=None):
        """Search reservations by guest name or status."""
        if guest_name:
            guests = self.db.get_guest_by_name(guest_name)
            results = []
            for guest in guests:
                reservations = self.db.get_reservations_by_guest(
                    guest['guest_id'])
                results.extend(reservations)
            return results
        return self.db.get_all_reservations(status)

    def cancel_reservation(self, reservation_id):
        """Cancel a reservation."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return False, "Reservation not found."
        if reservation['status'] in ('checked_in', 'checked_out'):
            return False, "Cannot cancel – guest has already checked in."
        self.db.cancel_reservation(reservation_id)
        self.db.update_room_status(reservation['room_id'], 'available')
        return True, "Reservation cancelled successfully."

    def modify_reservation(self, reservation_id, **kwargs):
        """Modify reservation details (dates, guests, requests)."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return False, "Reservation not found."
        # Simplified modification
        return True, "Reservation modified. (Simplified – extend as needed.)"

    # ─── CHECK-IN ───────────────────────────────────────────────────
    def process_checkin(self, reservation_id):
        """Process guest check-in."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return None, "Reservation not found."
        if reservation['status'] == 'checked_in':
            return None, "Guest is already checked in."
        if reservation['status'] == 'cancelled':
            return None, "This reservation has been cancelled."

        key_card = f"KC-{str(uuid.uuid4())[:8].upper()}"

        checkin_data = {
            'reservation_id': reservation_id,
            'guest_id': reservation['guest_id'],
            'room_id': reservation['room_id'],
            'check_in_time': datetime.now().isoformat(),
            'checked_in_by': 'Front Desk',
            'key_card_number': key_card
        }

        self.db.create_checkin_record(checkin_data)
        self.db.update_reservation_status(reservation_id, 'checked_in')
        self.db.update_room_status(reservation['room_id'], 'occupied')

        # Create registration card
        reg_data = {
            'reservation_id': reservation_id,
            'guest_id': reservation['guest_id'],
            'room_number': reservation['room_number'],
            'arrival_date': reservation['check_in_date'],
            'departure_date': reservation['check_out_date'],
            'purpose_of_visit': 'leisure',
            'coming_from': '',
            'going_to': '',
            'vehicle_number': '',
            'signature_status': 'pending',
            'id_proof_collected': 1,
            'terms_accepted': 1
        }
        self.db.create_registration_card(reg_data)

        result = {
            'reservation_id': reservation_id,
            'guest_name': f"{reservation['first_name']} {reservation['last_name']}",
            'room_number': reservation['room_number'],
            'room_type': reservation['room_type'],
            'key_card': key_card,
            'check_in_time': checkin_data['check_in_time'],
            'check_out_date': reservation['check_out_date']
        }

        return result, "Check-in completed successfully!"

    # ─── CHECK-OUT ──────────────────────────────────────────────────
    def process_checkout(self, reservation_id):
        """Process guest check-out with billing."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return None, "Reservation not found."
        if reservation['status'] != 'checked_in':
            return None, "Guest is not currently checked in."

        # Calculate stay charges
        check_in = datetime.strptime(
            reservation['check_in_date'], '%Y-%m-%d')
        check_out = datetime.now()
        nights = max((check_out - check_in).days, 1)
        room_total = nights * reservation['rate_per_night']

        # Get additional services
        services = self.db.get_services_by_reservation(reservation_id)
        services_total = sum(s['amount'] * s['quantity'] for s in services)

        subtotal = room_total + services_total
        tax = subtotal * self.TAX_RATE
        total = subtotal + tax

        # Get existing payments
        payment_summary = self.db.get_payment_summary(reservation_id)
        total_paid = payment_summary['total_paid'] or 0
        balance = total - total_paid

        # Generate invoice
        invoice_id = f"INV-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
        invoice_data = {
            'invoice_id': invoice_id,
            'reservation_id': reservation_id,
            'guest_id': reservation['guest_id'],
            'subtotal': subtotal,
            'tax_amount': tax,
            'discount_amount': 0,
            'total_amount': total,
            'status': 'paid' if balance <= 0 else 'unpaid',
            'due_date': datetime.now().strftime('%Y-%m-%d'),
            'notes': f'Check-out invoice for {nights} night(s)'
        }
        self.db.create_invoice(invoice_data)

        # Add room charge as line item
        self.db.add_invoice_item({
            'invoice_id': invoice_id,
            'description': f"Room {reservation['room_number']} ({reservation['room_type']}) – {nights} night(s)",
            'quantity': nights,
            'unit_price': reservation['rate_per_night'],
            'total_price': room_total,
            'category': 'room'
        })

        # Add services as line items
        for svc in services:
            self.db.add_invoice_item({
                'invoice_id': invoice_id,
                'description': svc['service_name'],
                'quantity': svc['quantity'],
                'unit_price': svc['amount'],
                'total_price': svc['amount'] * svc['quantity'],
                'category': svc['category']
            })

        # Process check-out
        self.db.process_checkout(reservation_id)
        self.db.update_reservation_status(reservation_id, 'checked_out')
        self.db.update_room_status(reservation['room_id'], 'cleaning')

        result = {
            'reservation_id': reservation_id,
            'guest_name': f"{reservation['first_name']} {reservation['last_name']}",
            'room_number': reservation['room_number'],
            'nights': nights,
            'room_charges': room_total,
            'services_charges': services_total,
            'subtotal': subtotal,
            'tax': tax,
            'total': total,
            'total_paid': total_paid,
            'balance_due': max(balance, 0),
            'invoice_id': invoice_id,
            'check_out_time': datetime.now().isoformat()
        }

        return result, "Check-out completed successfully!"

    # ─── PAYMENT MANAGEMENT ─────────────────────────────────────────
    def process_payment(self, reservation_id, amount, method,
                        card_last_four=''):
        """Process a payment for a reservation."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return None, "Reservation not found."

        transaction_id = f"TXN-{str(uuid.uuid4())[:10].upper()}"

        payment_data = {
            'reservation_id': reservation_id,
            'guest_id': reservation['guest_id'],
            'amount': amount,
            'payment_method': method,
            'payment_status': 'completed',
            'transaction_id': transaction_id,
            'card_last_four': card_last_four,
            'description': f'Payment for reservation {reservation_id}'
        }

        payment_id = self.db.add_payment(payment_data)

        return {
            'payment_id': payment_id,
            'transaction_id': transaction_id,
            'amount': amount,
            'method': method,
            'status': 'completed'
        }, "Payment processed successfully!"

    def get_payment_info(self, reservation_id):
        """Get payment details for a reservation."""
        payments = self.db.get_payments_by_reservation(reservation_id)
        summary = self.db.get_payment_summary(reservation_id)
        return {
            'payments': payments,
            'total_paid': summary['total_paid'] or 0,
            'num_payments': summary['num_payments']
        }

    def get_accepted_payment_methods(self):
        """Return all accepted payment methods."""
        return PAYMENT_METHOD_INFO

    # ─── REGISTRATION CARD ──────────────────────────────────────────
    def get_registration_card(self, reservation_id):
        """Get registration card for a reservation."""
        return self.db.get_registration_card(reservation_id)

    def create_registration_card(self, reservation_id, extra_data=None):
        """Create a registration card manually."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return None, "Reservation not found."

        data = {
            'reservation_id': reservation_id,
            'guest_id': reservation['guest_id'],
            'room_number': reservation['room_number'],
            'arrival_date': reservation['check_in_date'],
            'departure_date': reservation['check_out_date'],
            'purpose_of_visit': 'leisure',
            'signature_status': 'signed',
            'id_proof_collected': 1,
            'terms_accepted': 1
        }

        if extra_data:
            data.update(extra_data)

        card_id = self.db.create_registration_card(data)
        return card_id, "Registration card created successfully."

    # ─── INVOICE MANAGEMENT ─────────────────────────────────────────
    def get_invoice_details(self, invoice_id):
        """Get complete invoice with line items."""
        invoice = self.db.get_invoice(invoice_id)
        if not invoice:
            return None
        items = self.db.get_invoice_items(invoice_id)
        invoice['items'] = items
        return invoice

    def get_invoices_for_reservation(self, reservation_id):
        """Get all invoices for a reservation."""
        return self.db.get_invoices_by_reservation(reservation_id)

    def generate_bill_summary(self, reservation_id):
        """Generate a bill summary for a reservation."""
        reservation = self.db.get_reservation(reservation_id)
        if not reservation:
            return None

        check_in = datetime.strptime(
            reservation['check_in_date'], '%Y-%m-%d')
        check_out = datetime.strptime(
            reservation['check_out_date'], '%Y-%m-%d')
        nights = max((check_out - check_in).days, 1)
        room_total = nights * reservation['rate_per_night']

        services = self.db.get_services_by_reservation(reservation_id)
        services_total = sum(s['amount'] * s['quantity'] for s in services)

        subtotal = room_total + services_total
        tax = subtotal * self.TAX_RATE
        total = subtotal + tax

        payment_summary = self.db.get_payment_summary(reservation_id)
        total_paid = payment_summary['total_paid'] or 0

        return {
            'reservation_id': reservation_id,
            'guest_name': f"{reservation['first_name']} {reservation['last_name']}",
            'room_number': reservation['room_number'],
            'room_type': reservation['room_type'],
            'check_in': reservation['check_in_date'],
            'check_out': reservation['check_out_date'],
            'nights': nights,
            'room_rate': reservation['rate_per_night'],
            'room_total': room_total,
            'services': services,
            'services_total': services_total,
            'subtotal': subtotal,
            'tax_rate': self.TAX_RATE * 100,
            'tax_amount': tax,
            'total': total,
            'total_paid': total_paid,
            'balance_due': max(total - total_paid, 0)
        }

    # ─── GUEST MANAGEMENT ───────────────────────────────────────────
    def register_guest(self, guest_data):
        """Register a new guest."""
        guest_id = self.db.add_guest(guest_data)
        return guest_id

    def find_guest(self, name):
        """Search for a guest by name."""
        return self.db.get_guest_by_name(name)

    def get_guest_info(self, guest_id):
        """Get guest details."""
        return self.db.get_guest_by_id(guest_id)

    # ─── SERVICE MANAGEMENT ─────────────────────────────────────────
    def add_service(self, reservation_id, service_name, amount,
                    quantity=1, category='general'):
        """Add a service charge to a reservation."""
        self.db.add_service_charge({
            'reservation_id': reservation_id,
            'service_name': service_name,
            'description': '',
            'amount': amount,
            'quantity': quantity,
            'category': category
        })
        return True, f"Service '{service_name}' added successfully."