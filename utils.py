"""
Formatting utilities for displaying hotel data in the chatbot.
"""

from datetime import datetime


class Formatter:
    """Formats hotel data into readable chatbot responses."""

    HOTEL_NAME = "Grand Royal Hotel & Resorts"

    @staticmethod
    def _line(char='─', length=58):
        return char * length

    @staticmethod
    def _box_line(text, width=56):
        return f"║ {text:<{width}} ║"

    # ─── ROOM FORMATTERS ────────────────────────────────────────────

    def format_room_list(self, rooms, title="Rooms"):
        lines = [
            f"╔{'═' * 58}╗",
            f"║  🛏️  {title.upper():<51} ║",
            f"╠{'═' * 58}╣",
        ]
        for r in rooms:
            status_emoji = {
                'available': '🟢', 'occupied': '🔴',
                'maintenance': '🟡', 'reserved': '🔵', 'cleaning': '🟠'
            }.get(r['status'], '⚪')

            lines.append(
                f"║  {status_emoji} Room {r['room_number']:<5} │ "
                f"{r['room_type']:<14} │ "
                f"${r['rate_per_night']:<8.2f}/night   ║"
            )
            lines.append(
                f"║    Capacity: {r['capacity']} │ "
                f"Floor: {r['floor']}  │ Status: {r['status']:<12}  ║"
            )
            lines.append(f"║{'─' * 58}║")
        lines.append(f"║  Total: {len(rooms)} room(s) found{' ' * 33}║")
        lines.append(f"╚{'═' * 58}╝")
        return '\n'.join(lines)

    def format_room_detail(self, room):
        status_emoji = {
            'available': '🟢 Available', 'occupied': '🔴 Occupied',
            'maintenance': '🟡 Maintenance', 'reserved': '🔵 Reserved',
            'cleaning': '🟠 Cleaning'
        }.get(room['status'], room['status'])

        return (
            f"╔{'═' * 58}╗\n"
            f"║  🛏️  ROOM {room['room_number']} DETAILS{' ' * 35}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Room Number : {room['room_number']:<41}║\n"
            f"║  Room Type   : {room['room_type']:<41}║\n"
            f"║  Floor       : {room['floor']:<41}║\n"
            f"║  Capacity    : {room['capacity']} guest(s){' ' * 32}║\n"
            f"║  Rate        : ${room['rate_per_night']:.2f} per night{' ' * 27}║\n"
            f"║  Status      : {status_emoji:<41}║\n"
            f"║{'─' * 58}║\n"
            f"║  Amenities:{'  ' * 23}║\n"
            f"║  {room.get('amenities', 'N/A'):<56}║\n"
            f"║{'─' * 58}║\n"
            f"║  {room.get('description', ''):<56}║\n"
            f"╚{'═' * 58}╝"
        )

    def format_room_types(self, types):
        lines = [
            f"╔{'═' * 58}╗",
            f"║  🏨  ROOM TYPES & CATEGORIES{' ' * 29}║",
            f"╠{'═' * 58}╣",
        ]
        for t in types:
            lines.append(f"║{'─' * 58}║")
            lines.append(f"║  🔹 {t['type']:<52}║")
            lines.append(f"║    Rate      : ${t['rate']:.2f}/night{' ' * 28}║")
            lines.append(f"║    Capacity  : Up to {t['capacity']} guests{' ' * 25}║")
            lines.append(f"║    Available : {t['available_count']} room(s){' ' * 30}║")
            amenities = t.get('amenities', 'N/A')
            lines.append(f"║    Amenities : {amenities[:40]:<41}║")
        lines.append(f"╚{'═' * 58}╝")
        return '\n'.join(lines)

    def format_room_rates(self, types):
        lines = [
            f"╔{'═' * 50}╗",
            f"║  💰  ROOM RATES{' ' * 34}║",
            f"╠{'═' * 50}╣",
            f"║  {'Room Type':<20} │ {'Rate/Night':<12} │ {'Avail':<6} ║",
            f"║{'─' * 50}║",
        ]
        for t in types:
            lines.append(
                f"║  {t['type']:<20} │ ${t['rate']:<11.2f} │ {t['available_count']:<6} ║")
        lines.append(f"║{'─' * 50}║")
        lines.append(f"║  * Rates are per night, excluding taxes{' ' * 10}║")
        lines.append(f"║  * Tax rate: 18%{' ' * 33}║")
        lines.append(f"╚{'═' * 50}╝")
        return '\n'.join(lines)

    # ─── RESERVATION FORMATTERS ─────────────────────────────────────

    def format_reservation_detail(self, res):
        status_emoji = {
            'confirmed': '✅', 'checked_in': '🏨',
            'checked_out': '🚪', 'cancelled': '❌', 'no_show': '⚠️'
        }.get(res['status'], '❔')

        return (
            f"╔{'═' * 58}╗\n"
            f"║  📋 RESERVATION DETAILS{' ' * 35}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Reservation ID : {res['reservation_id']:<38}║\n"
            f"║  Status         : {status_emoji} {res['status'].upper():<35}║\n"
            f"║{'─' * 58}║\n"
            f"║  Guest Name     : {res['first_name']} {res['last_name']:<30}║\n"
            f"║  Email          : {res.get('email', 'N/A'):<38}║\n"
            f"║  Phone          : {res.get('phone', 'N/A'):<38}║\n"
            f"║{'─' * 58}║\n"
            f"║  Room Number    : {res['room_number']:<38}║\n"
            f"║  Room Type      : {res['room_type']:<38}║\n"
            f"║  Rate/Night     : ${res['rate_per_night']:<37.2f}║\n"
            f"║{'─' * 58}║\n"
            f"║  Check-in Date  : {res['check_in_date']:<38}║\n"
            f"║  Check-out Date : {res['check_out_date']:<38}║\n"
            f"║  Guests         : {res['num_guests']:<38}║\n"
            f"║{'─' * 58}║\n"
            f"║  Special Requests: {(res.get('special_requests') or 'None'):<37}║\n"
            f"║  Booking Source  : {(res.get('booking_source') or 'direct'):<37}║\n"
            f"╚{'═' * 58}╝"
        )

    def format_reservation_confirmation(self, res_id, data):
        return (
            f"╔{'═' * 58}╗\n"
            f"║  ✅ RESERVATION CONFIRMED!{' ' * 32}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Reservation ID : {res_id:<38}║\n"
            f"║  Guest          : {data.get('guest_name', 'N/A'):<38}║\n"
            f"║  Room           : {data['room_number']:<38}║\n"
            f"║  Check-in       : {data['check_in_date']:<38}║\n"
            f"║  Check-out      : {data['check_out_date']:<38}║\n"
            f"║  Guests         : {data.get('num_guests', 1):<38}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Please arrive after 3:00 PM on check-in day.{' ' * 12}║\n"
            f"║  Bring a valid photo ID and this reservation ID.{' ' * 8}║\n"
            f"╚{'═' * 58}╝"
        )

    def format_reservation_list(self, reservations, guest_name=None):
        title = f"RESERVATIONS FOR {guest_name.upper()}" if guest_name else "ALL RESERVATIONS"
        lines = [
            f"╔{'═' * 70}╗",
            f"║  📋 {title:<64}║",
            f"╠{'═' * 70}╣",
            f"║  {'Reservation ID':<20} │ {'Guest':<15} │ {'Room':<6} │ {'Status':<12} │ {'Check-in':<10} ║",
            f"║{'─' * 70}║",
        ]
        for r in reservations:
            name = f"{r.get('first_name', '')[:7]} {r.get('last_name', '')[:6]}"
            lines.append(
                f"║  {r['reservation_id']:<20} │ {name:<15} │ "
                f"{r['room_number']:<6} │ {r['status']:<12} │ "
                f"{r['check_in_date']:<10} ║"
            )
        lines.append(f"║{'─' * 70}║")
        lines.append(f"║  Total: {len(reservations)} reservation(s){' ' * 43}║")
        lines.append(f"╚{'═' * 70}╝")
        return '\n'.join(lines)

    # ─── CHECK-IN / CHECK-OUT FORMATTERS ────────────────────────────

    def format_checkin_confirmation(self, result):
        return (
            f"╔{'═' * 58}╗\n"
            f"║  ✅ CHECK-IN SUCCESSFUL!{' ' * 34}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Reservation  : {result['reservation_id']:<39}║\n"
            f"║  Guest        : {result['guest_name']:<39}║\n"
            f"║  Room         : {result['room_number']} ({result['room_type']}){' ' * 25}║\n"
            f"║  Key Card     : {result['key_card']:<39}║\n"
            f"║  Check-in Time: {result['check_in_time'][:19]:<39}║\n"
            f"║  Check-out    : {result['check_out_date']:<39}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  🔑 Please keep your key card safe.{' ' * 22}║\n"
            f"║  📞 Dial '0' from room phone for reception.{' ' * 14}║\n"
            f"║  🍽️  Restaurant hours: 7 AM – 11 PM{' ' * 22}║\n"
            f"║  📶 WiFi Password: GrandRoyal2024{' ' * 24}║\n"
            f"╚{'═' * 58}╝"
        )

    def format_checkout_summary(self, result):
        return (
            f"╔{'═' * 58}╗\n"
            f"║  🚪 CHECK-OUT SUMMARY{' ' * 37}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Reservation  : {result['reservation_id']:<39}║\n"
            f"║  Guest        : {result['guest_name']:<39}║\n"
            f"║  Room         : {result['room_number']:<39}║\n"
            f"║  Nights Stayed: {result['nights']:<39}║\n"
            f"║{'─' * 58}║\n"
            f"║  CHARGES BREAKDOWN:{' ' * 38}║\n"
            f"║    Room Charges   : ${result['room_charges']:>10.2f}{' ' * 24}║\n"
            f"║    Services       : ${result['services_charges']:>10.2f}{' ' * 24}║\n"
            f"║    Subtotal       : ${result['subtotal']:>10.2f}{' ' * 24}║\n"
            f"║    Tax (18%)      : ${result['tax']:>10.2f}{' ' * 24}║\n"
            f"║{'─' * 58}║\n"
            f"║    TOTAL          : ${result['total']:>10.2f}{' ' * 24}║\n"
            f"║    Already Paid   : ${result['total_paid']:>10.2f}{' ' * 24}║\n"
            f"║    BALANCE DUE    : ${result['balance_due']:>10.2f}{' ' * 24}║\n"
            f"║{'─' * 58}║\n"
            f"║  Invoice ID: {result['invoice_id']:<43}║\n"
            f"║  Check-out : {result['check_out_time'][:19]:<43}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Thank you for staying with us! We hope to see you{' ' * 6}║\n"
            f"║  again soon. 🌟{' ' * 42}║\n"
            f"╚{'═' * 58}╝"
        )

    # ─── PAYMENT FORMATTERS ─────────────────────────────────────────

    def format_payment_methods(self, methods):
        lines = [
            f"╔{'═' * 58}╗",
            f"║  💳 ACCEPTED PAYMENT METHODS{' ' * 30}║",
            f"╠{'═' * 58}╣",
        ]
        emojis = {
            'credit_card': '💳', 'debit_card': '💳', 'cash': '💵',
            'bank_transfer': '🏦', 'upi': '📱',
            'digital_wallet': '📲', 'cheque': '📝'
        }
        for key, info in methods.items():
            emoji = emojis.get(key, '💰')
            lines.append(f"║{'─' * 58}║")
            lines.append(f"║  {emoji} {info['name']:<53}║")
            lines.append(f"║    {info['description']:<54}║")
            lines.append(f"║    Processing Fee: {info['processing_fee']:<37}║")
        lines.append(f"╚{'═' * 58}╝")
        return '\n'.join(lines)

    def format_payment_receipt(self, result, data):
        return (
            f"╔{'═' * 50}╗\n"
            f"║  ✅ PAYMENT RECEIPT{' ' * 31}║\n"
            f"╠{'═' * 50}╣\n"
            f"║  Transaction ID : {result['transaction_id']:<30}║\n"
            f"║  Reservation    : {data['reservation_id']:<30}║\n"
            f"║  Amount         : ${result['amount']:<29.2f}║\n"
            f"║  Method         : {result['method']:<30}║\n"
            f"║  Status         : ✅ {result['status'].upper():<27}║\n"
            f"║  Date           : {datetime.now().strftime('%Y-%m-%d %H:%M'):<30}║\n"
            f"╚{'═' * 50}╝"
        )

    def format_payment_summary(self, info, res_id):
        return (
            f"💳 Payment Summary for {res_id}\n"
            f"   Total Paid   : ${info['total_paid']:.2f}\n"
            f"   Transactions : {info['num_payments']}"
        )

    def format_payment_history(self, info, res_id):
        lines = [
            f"╔{'═' * 65}╗",
            f"║  💳 PAYMENT HISTORY – {res_id:<41}║",
            f"╠{'═' * 65}╣",
            f"║  {'Date':<20} │ {'Method':<15} │ {'Amount':>10} │ {'Status':<10}  ║",
            f"║{'─' * 65}║",
        ]
        for p in info['payments']:
            date = str(p.get('payment_date', ''))[:19]
            lines.append(
                f"║  {date:<20} │ {p['payment_method']:<15} │ "
                f"${p['amount']:>9.2f} │ {p['payment_status']:<10}  ║")
        lines.append(f"║{'─' * 65}║")
        lines.append(f"║  Total Paid: ${info['total_paid']:.2f}{' ' * 40}║")
        lines.append(f"╚{'═' * 65}╝")
        return '\n'.join(lines)

    # ─── REGISTRATION CARD FORMATTER ────────────────────────────────

    def format_registration_card(self, card):
        return (
            f"╔{'═' * 58}╗\n"
            f"║  📄 GUEST REGISTRATION CARD{' ' * 31}║\n"
            f"║  {self.HOTEL_NAME:<56}║\n"
            f"╠{'═' * 58}╣\n"
            f"║  Reservation ID : {card['reservation_id']:<38}║\n"
            f"║  Card ID        : {card['card_id']:<38}║\n"
            f"║{'─' * 58}║\n"
            f"║  GUEST INFORMATION:{' ' * 38}║\n"
            f"║  Name       : {card['first_name']} {card['last_name']:<37}║\n"
            f"║  Email      : {card.get('email', 'N/A'):<42}║\n"
            f"║  Phone      : {card.get('phone', 'N/A'):<42}║\n"
            f"║  Address    : {card.get('address', 'N/A'):<42}║\n"
            f"║  City       : {card.get('city', 'N/A'):<42}║\n"
            f"║  Country    : {card.get('country', 'N/A'):<42}║\n"
            f"║  Nationality: {card.get('nationality', 'N/A'):<42}║\n"
            f"║  DOB        : {card.get('date_of_birth', 'N/A'):<42}║\n"
            f"║{'─' * 58}║\n"
            f"║  ID VERIFICATION:{' ' * 40}║\n"
            f"║  ID Type    : {card.get('id_type', 'N/A'):<42}║\n"
            f"║  ID Number  : {card.get('id_number', 'N/A'):<42}║\n"
            f"║  Collected  : {'✅ Yes' if card.get('id_proof_collected') else '❌ No':<42}║\n"
            f"║{'─' * 58}║\n"
            f"║  STAY DETAILS:{' ' * 43}║\n"
            f"║  Room       : {card.get('room_number', 'N/A'):<42}║\n"
            f"║  Arrival    : {card.get('arrival_date', 'N/A'):<42}║\n"
            f"║  Departure  : {card.get('departure_date', 'N/A'):<42}║\n"
            f"║  Purpose    : {card.get('purpose_of_visit', 'N/A'):<42}║\n"
            f"║  Coming From: {card.get('coming_from', 'N/A'):<42}║\n"
            f"║  Going To   : {card.get('going_to', 'N/A'):<42}║\n"
            f"║  Vehicle    : {card.get('vehicle_number', 'N/A'):<42}║\n"
            f"║{'─' * 58}║\n"
            f"║  Signature  : {('✅ Signed' if card.get('signature_status') == 'signed' else '⏳ Pending'):<42}║\n"
            f"║  Terms      : {'✅ Accepted' if card.get('terms_accepted') else '❌ Pending':<42}║\n"
            f"║  Created    : {str(card.get('created_at', ''))[:19]:<42}║\n"
            f"╚{'═' * 58}╝"
        )

    # ─── INVOICE FORMATTERS ─────────────────────────────────────────

    def format_invoice(self, invoice):
        lines = [
            f"╔{'═' * 58}╗",
            f"║  🧾 INVOICE{' ' * 47}║",
            f"║  {self.HOTEL_NAME:<56}║",
            f"╠{'═' * 58}╣",
            f"║  Invoice ID    : {invoice['invoice_id']:<39}║",
            f"║  Date          : {str(invoice.get('invoice_date', ''))[:10]:<39}║",
            f"║  Status        : {invoice['status'].upper():<39}║",
            f"║{'─' * 58}║",
            f"║  BILL TO:{' ' * 48}║",
            f"║  {invoice['first_name']} {invoice['last_name']:<48}║",
            f"║  {invoice.get('email', ''):<56}║",
            f"║{'─' * 58}║",
            f"║  ITEMS:{' ' * 50}║",
            f"║  {'Description':<30} {'Qty':>4} {'Price':>9} {'Total':>9}  ║",
            f"║{'─' * 58}║",
        ]
        for item in invoice.get('items', []):
            desc = item['description'][:30]
            lines.append(
                f"║  {desc:<30} {item['quantity']:>4} "
                f"${item['unit_price']:>8.2f} ${item['total_price']:>8.2f}  ║")

        lines.extend([
            f"║{'─' * 58}║",
            f"║  {'Subtotal':>44} : ${invoice['subtotal']:>8.2f}  ║",
            f"║  {'Tax (18%)':>44} : ${invoice.get('tax_amount', 0):>8.2f}  ║",
            f"║  {'Discount':>44} : -${invoice.get('discount_amount', 0):>7.2f}  ║",
            f"║{'═' * 58}║",
            f"║  {'TOTAL':>44} : ${invoice['total_amount']:>8.2f}  ║",
            f"╚{'═' * 58}╝",
        ])
        return '\n'.join(lines)

    def format_bill_summary(self, bill):
        lines = [
            f"╔{'═' * 58}╗",
            f"║  🧾 BILL SUMMARY{' ' * 41}║",
            f"╠{'═' * 58}╣",
            f"║  Reservation : {bill['reservation_id']:<41}║",
            f"║  Guest       : {bill['guest_name']:<41}║",
            f"║  Room        : {bill['room_number']} ({bill['room_type']}){' ' * 27}║",
            f"║  Stay        : {bill['check_in']} to {bill['check_out']:<19}║",
            f"║  Nights      : {bill['nights']:<41}║",
            f"║{'─' * 58}║",
            f"║  ROOM CHARGES:{' ' * 43}║",
            f"║    {bill['nights']} night(s) × ${bill['room_rate']:.2f} = ${bill['room_total']:.2f}{' ' * 20}║",
            f"║{'─' * 58}║",
        ]
        if bill['services']:
            lines.append(f"║  ADDITIONAL SERVICES:{' ' * 36}║")
            for svc in bill['services']:
                lines.append(
                    f"║    {svc['service_name']:<30} ${svc['amount'] * svc['quantity']:.2f}{' ' * 15}║")
            lines.append(
                f"║    Services Total: ${bill['services_total']:.2f}{' ' * 27}║")
        else:
            lines.append(f"║  No additional services{' ' * 34}║")

        lines.extend([
            f"║{'─' * 58}║",
            f"║  Subtotal    : ${bill['subtotal']:>10.2f}{' ' * 29}║",
            f"║  Tax ({bill['tax_rate']:.0f}%)   : ${bill['tax_amount']:>10.2f}{' ' * 29}║",
            f"║{'═' * 58}║",
            f"║  TOTAL       : ${bill['total']:>10.2f}{' ' * 29}║",
            f"║  Paid        : ${bill['total_paid']:>10.2f}{' ' * 29}║",
            f"║  BALANCE DUE : ${bill['balance_due']:>10.2f}{' ' * 29}║",
            f"╚{'═' * 58}╝",
        ])
        return '\n'.join(lines)

    def format_invoice_list(self, invoices, res_id):
        lines = [
            f"╔{'═' * 60}╗",
            f"║  🧾 INVOICES FOR {res_id:<41}║",
            f"╠{'═' * 60}╣",
            f"║  {'Invoice ID':<25} │ {'Total':>10} │ {'Status':<10} │ {'Date':<10} ║",
            f"║{'─' * 60}║",
        ]
        for inv in invoices:
            lines.append(
                f"║  {inv['invoice_id']:<25} │ "
                f"${inv['total_amount']:>9.2f} │ "
                f"{inv['status']:<10} │ "
                f"{str(inv.get('invoice_date', ''))[:10]:<10} ║")
        lines.append(f"╚{'═' * 60}╝")
        return '\n'.join(lines)

    # ─── GUEST FORMATTERS ───────────────────────────────────────────

    def format_guest_list(self, guests):
        lines = [
            f"╔{'═' * 60}╗",
            f"║  👤 GUEST SEARCH RESULTS{' ' * 35}║",
            f"╠{'═' * 60}╣",
        ]
        for g in guests:
            vip_badge = {'gold': '🥇', 'platinum': '🏆',
                         'diamond': '💎'}.get(g.get('vip_status'), '')
            lines.append(f"║{'─' * 60}║")
            lines.append(
                f"║  ID: {g['guest_id']} │ {g['first_name']} {g['last_name']} {vip_badge}{' ' * 30}║")
            lines.append(
                f"║  Email: {g.get('email', 'N/A'):<50}║")
            lines.append(
                f"║  Phone: {g.get('phone', 'N/A')} │ {g.get('country', 'N/A')}{' ' * 25}║")
            lines.append(
                f"║  VIP: {g.get('vip_status', 'regular'):<52}║")
        lines.append(f"╚{'═' * 60}╝")
        return '\n'.join(lines)