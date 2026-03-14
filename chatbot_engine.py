"""
Main Chatbot Engine – processes intents and generates responses.
"""

from datetime import datetime
from intent_handler import Intent, IntentRecognizer
from hotel_manager import HotelManager
from utils import Formatter


class HospitalityChatbot:
    """AI Chatbot for hotel hospitality management."""

    def __init__(self):
        self.recognizer = IntentRecognizer()
        self.hotel = HotelManager()
        self.formatter = Formatter()
        self.context = {}  # Conversation context / state
        self.awaiting_input = None  # Track multi-step workflows

    def process_message(self, user_input: str) -> str:
        """Main entry point – process a user message and return a response."""

        # Handle multi-step input collection
        if self.awaiting_input:
            return self._handle_awaiting_input(user_input)

        intent, confidence, entities = self.recognizer.recognize(user_input)
        self.context['last_intent'] = intent
        self.context['last_entities'] = entities

        # Route to the appropriate handler
        handler_map = {
            Intent.GREET: self._handle_greet,
            Intent.GOODBYE: self._handle_goodbye,
            Intent.HELP: self._handle_help,

            Intent.CHECK_AVAILABILITY: self._handle_check_availability,
            Intent.ROOM_INFO: self._handle_room_info,
            Intent.ROOM_TYPES: self._handle_room_types,
            Intent.ROOM_RATES: self._handle_room_rates,

            Intent.MAKE_RESERVATION: self._handle_make_reservation,
            Intent.VIEW_RESERVATION: self._handle_view_reservation,
            Intent.CANCEL_RESERVATION: self._handle_cancel_reservation,
            Intent.MODIFY_RESERVATION: self._handle_modify_reservation,
            Intent.SEARCH_RESERVATION: self._handle_search_reservation,
            Intent.LIST_RESERVATIONS: self._handle_list_reservations,

            Intent.CHECK_IN: self._handle_checkin,
            Intent.CHECK_OUT: self._handle_checkout,
            Intent.CHECK_IN_INFO: self._handle_checkin_info,
            Intent.CHECK_OUT_INFO: self._handle_checkout_info,

            Intent.PAYMENT_METHODS: self._handle_payment_methods,
            Intent.MAKE_PAYMENT: self._handle_make_payment,
            Intent.PAYMENT_STATUS: self._handle_payment_status,
            Intent.VIEW_PAYMENTS: self._handle_view_payments,

            Intent.VIEW_REG_CARD: self._handle_view_reg_card,
            Intent.CREATE_REG_CARD: self._handle_create_reg_card,

            Intent.VIEW_INVOICE: self._handle_view_invoice,
            Intent.GENERATE_BILL: self._handle_generate_bill,
            Intent.LIST_INVOICES: self._handle_list_invoices,

            Intent.REGISTER_GUEST: self._handle_register_guest,
            Intent.FIND_GUEST: self._handle_find_guest,
            Intent.ADD_SERVICE: self._handle_add_service,
            Intent.HOTEL_INFO: self._handle_hotel_info,
        }

        handler = handler_map.get(intent, self._handle_unknown)
        return handler(entities)

    # ─── MULTI-STEP INPUT HANDLING ──────────────────────────────────
    def _handle_awaiting_input(self, user_input: str) -> str:
        """Process input when we're in a multi-step workflow."""
        workflow = self.awaiting_input
        step = workflow.get('step')
        data = workflow.get('data', {})

        if user_input.lower() in ('cancel', 'abort', 'stop', 'nevermind'):
            self.awaiting_input = None
            return "✖ Operation cancelled. How else can I help you?"

        # ── Make Reservation Workflow ────────────────────────
        if workflow['type'] == 'make_reservation':
            return self._reservation_workflow(step, user_input, data)

        # ── Make Payment Workflow ────────────────────────────
        if workflow['type'] == 'make_payment':
            return self._payment_workflow(step, user_input, data)

        # ── Register Guest Workflow ──────────────────────────
        if workflow['type'] == 'register_guest':
            return self._register_guest_workflow(step, user_input, data)

        # ── Add Service Workflow ─────────────────────────────
        if workflow['type'] == 'add_service':
            return self._add_service_workflow(step, user_input, data)

        self.awaiting_input = None
        return "Something went wrong. Let's start over. How can I help?"

    # ──────────────────────────────────────────────────────────────────
    # RESERVATION WORKFLOW
    # ──────────────────────────────────────────────────────────────────
    def _reservation_workflow(self, step, user_input, data):
        if step == 'guest_id':
            try:
                data['guest_id'] = int(user_input.strip())
                guest = self.hotel.get_guest_info(data['guest_id'])
                if not guest:
                    return ("❌ Guest not found. Please enter a valid Guest ID"
                            " or type 'cancel' to abort:")
                data['guest_name'] = f"{guest['first_name']} {guest['last_name']}"
                self.awaiting_input = {
                    'type': 'make_reservation', 'step': 'room_number', 'data': data}
                return (f"✅ Guest: {data['guest_name']}\n"
                        f"Please enter the Room Number (e.g., 101, 201, 301):")
            except ValueError:
                return "Please enter a numeric Guest ID:"

        elif step == 'room_number':
            data['room_number'] = user_input.strip()
            room = self.hotel.get_room_info(data['room_number'])
            if not room:
                return "❌ Room not found. Please enter a valid room number:"
            if room['status'] != 'available':
                return f"❌ Room {data['room_number']} is {room['status']}. Choose another room:"
            data['room_info'] = room
            self.awaiting_input = {
                'type': 'make_reservation', 'step': 'check_in_date', 'data': data}
            return (f"✅ Room {room['room_number']} ({room['room_type']}) "
                    f"– ${room['rate_per_night']}/night\n"
                    f"Enter check-in date (YYYY-MM-DD):")

        elif step == 'check_in_date':
            data['check_in_date'] = user_input.strip()
            self.awaiting_input = {
                'type': 'make_reservation', 'step': 'check_out_date', 'data': data}
            return "Enter check-out date (YYYY-MM-DD):"

        elif step == 'check_out_date':
            data['check_out_date'] = user_input.strip()
            self.awaiting_input = {
                'type': 'make_reservation', 'step': 'num_guests', 'data': data}
            return "Number of guests (press Enter for 1):"

        elif step == 'num_guests':
            data['num_guests'] = int(user_input.strip()) if user_input.strip() else 1
            self.awaiting_input = {
                'type': 'make_reservation', 'step': 'special_requests', 'data': data}
            return "Any special requests? (press Enter to skip):"

        elif step == 'special_requests':
            data['special_requests'] = user_input.strip()
            self.awaiting_input = None

            res_id, msg = self.hotel.create_reservation(
                guest_id=data['guest_id'],
                room_number=data['room_number'],
                check_in=data['check_in_date'],
                check_out=data['check_out_date'],
                num_guests=data['num_guests'],
                special_requests=data['special_requests']
            )
            if res_id:
                return self.formatter.format_reservation_confirmation(
                    res_id, data)
            return f"❌ {msg}"

        self.awaiting_input = None
        return "Workflow error. Please try again."

    # ──────────────────────────────────────────────────────────────────
    # PAYMENT WORKFLOW
    # ──────────────────────────────────────────────────────────────────
    def _payment_workflow(self, step, user_input, data):
        if step == 'reservation_id':
            data['reservation_id'] = user_input.strip().upper()
            res = self.hotel.get_reservation_details(data['reservation_id'])
            if not res:
                return "❌ Reservation not found. Enter a valid Reservation ID:"
            self.awaiting_input = {
                'type': 'make_payment', 'step': 'amount', 'data': data}
            return f"Reservation found for {res['first_name']} {res['last_name']}.\nEnter payment amount ($):"

        elif step == 'amount':
            try:
                data['amount'] = float(user_input.strip().replace('$', ''))
                self.awaiting_input = {
                    'type': 'make_payment', 'step': 'method', 'data': data}
                methods = ("Payment methods:\n"
                           "1. Credit Card\n2. Debit Card\n3. Cash\n"
                           "4. Bank Transfer\n5. UPI\n6. Digital Wallet\n7. Cheque\n"
                           "Enter choice (1-7):")
                return methods
            except ValueError:
                return "Please enter a valid amount:"

        elif step == 'method':
            method_map = {
                '1': 'credit_card', '2': 'debit_card', '3': 'cash',
                '4': 'bank_transfer', '5': 'upi',
                '6': 'digital_wallet', '7': 'cheque'
            }
            method = method_map.get(user_input.strip(), 'cash')
            data['payment_method'] = method
            self.awaiting_input = None

            result, msg = self.hotel.process_payment(
                data['reservation_id'], data['amount'], method)
            if result:
                return self.formatter.format_payment_receipt(result, data)
            return f"❌ {msg}"

        self.awaiting_input = None
        return "Workflow error. Please try again."

    # ──────────────────────────────────────────────────────────────────
    # REGISTER GUEST WORKFLOW
    # ──────────────────────────────────────────────────────────────────
    def _register_guest_workflow(self, step, user_input, data):
        fields = [
            ('first_name', "Enter last name:"),
            ('last_name', "Enter email:"),
            ('email', "Enter phone number:"),
            ('phone', "Enter country:"),
            ('country', "Enter ID type (Passport/Driver License/National ID):"),
            ('id_type', "Enter ID number:"),
            ('id_number', None)
        ]

        step_idx = next(
            (i for i, (f, _) in enumerate(fields) if f == step), -1)

        if step_idx == -1:
            self.awaiting_input = None
            return "Error in registration. Please try again."

        data[step] = user_input.strip()

        if step_idx + 1 < len(fields):
            next_field, next_prompt = fields[step_idx + 1]
            if next_prompt:
                self.awaiting_input = {
                    'type': 'register_guest',
                    'step': next_field, 'data': data}
                return next_prompt
        # Final step
        self.awaiting_input = None
        guest_id = self.hotel.register_guest(data)
        return (f"✅ Guest registered successfully!\n"
                f"   Guest ID: {guest_id}\n"
                f"   Name: {data['first_name']} {data['last_name']}\n"
                f"   Email: {data.get('email', 'N/A')}\n"
                f"   Phone: {data.get('phone', 'N/A')}")

    # ──────────────────────────────────────────────────────────────────
    # ADD SERVICE WORKFLOW
    # ──────────────────────────────────────────────────────────────────
    def _add_service_workflow(self, step, user_input, data):
        if step == 'reservation_id':
            data['reservation_id'] = user_input.strip().upper()
            res = self.hotel.get_reservation_details(data['reservation_id'])
            if not res:
                return "❌ Reservation not found. Enter valid ID:"
            self.awaiting_input = {
                'type': 'add_service', 'step': 'service_name', 'data': data}
            services = ("Available services:\n"
                        "  1. Room Service   2. Laundry   3. Spa\n"
                        "  4. Mini Bar   5. Airport Transfer   6. Other\n"
                        "Enter service name or number:")
            return services

        elif step == 'service_name':
            svc_map = {
                '1': 'Room Service', '2': 'Laundry', '3': 'Spa Treatment',
                '4': 'Mini Bar', '5': 'Airport Transfer', '6': 'Other'
            }
            data['service_name'] = svc_map.get(user_input.strip(),
                                                user_input.strip().title())
            self.awaiting_input = {
                'type': 'add_service', 'step': 'amount', 'data': data}
            return f"Enter charge amount for '{data['service_name']}' ($):"

        elif step == 'amount':
            try:
                data['amount'] = float(user_input.strip().replace('$', ''))
                self.awaiting_input = None
                success, msg = self.hotel.add_service(
                    data['reservation_id'], data['service_name'],
                    data['amount'])
                return f"✅ {msg}\n   Amount: ${data['amount']:.2f}"
            except ValueError:
                return "Please enter a valid amount:"

        self.awaiting_input = None
        return "Workflow error."

    # ──────────────────────────────────────────────────────────────────
    # INTENT HANDLERS
    # ──────────────────────────────────────────────────────────────────

    def _handle_greet(self, entities):
        hour = datetime.now().hour
        if hour < 12:
            greeting = "Good morning"
        elif hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        return (
            f"╔══════════════════════════════════════════════════════════╗\n"
            f"║  {greeting}! Welcome to {self.hotel.HOTEL_NAME}  ║\n"
            f"╚══════════════════════════════════════════════════════════╝\n\n"
            f"🏨 I'm your AI Hospitality Assistant. I can help you with:\n\n"
            f"  🛏️  Room Availability & Information\n"
            f"  📋 Reservations (Book, View, Modify, Cancel)\n"
            f"  ✅ Check-in & Check-out\n"
            f"  💳 Payments & Billing\n"
            f"  📄 Registration Cards\n"
            f"  🧾 Invoices & Folio\n"
            f"  👤 Guest Registration\n\n"
            f"Type 'help' for detailed commands, or just ask me anything!"
        )

    def _handle_goodbye(self, entities):
        return (
            "╔══════════════════════════════════════════════════════╗\n"
            "║  Thank you for using our Hospitality Assistant!     ║\n"
            "║  We hope you have a wonderful stay! 🌟              ║\n"
            "╚══════════════════════════════════════════════════════╝\n"
            "\nGoodbye! Feel free to reach out anytime. 👋"
        )

    def _handle_help(self, entities):
        return (
            "╔════════════════════════════════════════════════════════════╗\n"
            "║              🏨 HOSPITALITY ASSISTANT – HELP MENU        ║\n"
            "╠════════════════════════════════════════════════════════════╣\n"
            "║                                                          ║\n"
            "║  🛏️  ROOMS:                                              ║\n"
            "║    • 'Check room availability'                           ║\n"
            "║    • 'Show room types and rates'                         ║\n"
            "║    • 'Room info for 301'                                 ║\n"
            "║                                                          ║\n"
            "║  📋 RESERVATIONS:                                        ║\n"
            "║    • 'Make a reservation'                                ║\n"
            "║    • 'View reservation RES-2024-001'                     ║\n"
            "║    • 'Cancel reservation RES-2024-001'                   ║\n"
            "║    • 'List all reservations'                             ║\n"
            "║    • 'Search reservation for John'                       ║\n"
            "║                                                          ║\n"
            "║  ✅ CHECK-IN / CHECK-OUT:                                ║\n"
            "║    • 'Check in RES-2024-002'                             ║\n"
            "║    • 'Check out RES-2024-001'                            ║\n"
            "║    • 'Check-in time / policy'                            ║\n"
            "║    • 'Check-out procedure'                               ║\n"
            "║                                                          ║\n"
            "║  💳 PAYMENTS:                                            ║\n"
            "║    • 'Payment methods'                                   ║\n"
            "║    • 'Make a payment'                                    ║\n"
            "║    • 'View payments for RES-2024-001'                    ║\n"
            "║                                                          ║\n"
            "║  📄 REGISTRATION CARD:                                   ║\n"
            "║    • 'View registration card RES-2024-001'               ║\n"
            "║    • 'Create registration card'                          ║\n"
            "║                                                          ║\n"
            "║  🧾 INVOICES:                                            ║\n"
            "║    • 'View invoice INV-20241220-ABC123'                  ║\n"
            "║    • 'Generate bill for RES-2024-001'                    ║\n"
            "║    • 'List invoices for RES-2024-001'                    ║\n"
            "║                                                          ║\n"
            "║  👤 GUEST:                                               ║\n"
            "║    • 'Register new guest'                                ║\n"
            "║    • 'Find guest John'                                   ║\n"
            "║                                                          ║\n"
            "║  🔧 SERVICES:                                            ║\n"
            "║    • 'Add service charge'                                ║\n"
            "║                                                          ║\n"
            "║  ℹ️  'Hotel info'  |  'bye' to exit                      ║\n"
            "╚════════════════════════════════════════════════════════════╝"
        )

    # ── ROOMS ────────────────────────────────────────────────────────

    def _handle_check_availability(self, entities):
        room_type = entities.get('room_type')
        rooms = self.hotel.check_room_availability(room_type)

        if not rooms:
            type_str = f" of type '{room_type}'" if room_type else ""
            return f"😔 Sorry, no rooms{type_str} are currently available."

        return self.formatter.format_room_list(rooms, "Available Rooms")

    def _handle_room_info(self, entities):
        room_number = entities.get('room_number')
        if not room_number:
            return "Please specify a room number. For example: 'Room info for 301'"

        room = self.hotel.get_room_info(room_number)
        if not room:
            return f"❌ Room {room_number} not found."
        return self.formatter.format_room_detail(room)

    def _handle_room_types(self, entities):
        types = self.hotel.get_room_types_and_rates()
        return self.formatter.format_room_types(types)

    def _handle_room_rates(self, entities):
        types = self.hotel.get_room_types_and_rates()
        return self.formatter.format_room_rates(types)

    # ── RESERVATIONS ─────────────────────────────────────────────────

    def _handle_make_reservation(self, entities):
        self.awaiting_input = {
            'type': 'make_reservation', 'step': 'guest_id', 'data': {}}
        return ("📋 Let's create a new reservation!\n"
                "(Type 'cancel' at any time to abort)\n\n"
                "Please enter the Guest ID:")

    def _handle_view_reservation(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID. Example: 'View reservation RES-2024-001'"

        reservation = self.hotel.get_reservation_details(res_id)
        if not reservation:
            return f"❌ Reservation '{res_id}' not found."
        return self.formatter.format_reservation_detail(reservation)

    def _handle_cancel_reservation(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID to cancel."
        success, msg = self.hotel.cancel_reservation(res_id)
        return f"{'✅' if success else '❌'} {msg}"

    def _handle_modify_reservation(self, entities):
        return ("🔧 To modify a reservation, please contact the front desk "
                "or provide the Reservation ID and the changes needed.\n"
                "Supported modifications: dates, number of guests, "
                "special requests.")

    def _handle_search_reservation(self, entities):
        guest_name = entities.get('guest_name')
        if not guest_name:
            return "Please provide a guest name. Example: 'Search reservation for John'"

        results = self.hotel.search_reservations(guest_name=guest_name)
        if not results:
            return f"❌ No reservations found for '{guest_name}'."
        return self.formatter.format_reservation_list(results, guest_name)

    def _handle_list_reservations(self, entities):
        reservations = self.hotel.search_reservations()
        if not reservations:
            return "📋 No reservations found."
        return self.formatter.format_reservation_list(reservations)

    # ── CHECK-IN / CHECK-OUT ─────────────────────────────────────────

    def _handle_checkin(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return ("Please provide the Reservation ID for check-in.\n"
                    "Example: 'Check in RES-2024-002'")

        result, msg = self.hotel.process_checkin(res_id)
        if not result:
            return f"❌ {msg}"
        return self.formatter.format_checkin_confirmation(result)

    def _handle_checkout(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return ("Please provide the Reservation ID for check-out.\n"
                    "Example: 'Check out RES-2024-001'")

        result, msg = self.hotel.process_checkout(res_id)
        if not result:
            return f"❌ {msg}"
        return self.formatter.format_checkout_summary(result)

    def _handle_checkin_info(self, entities):
        return (
            "╔══════════════════════════════════════════╗\n"
            "║       ✅ CHECK-IN INFORMATION            ║\n"
            "╠══════════════════════════════════════════╣\n"
            "║                                          ║\n"
            "║  🕐 Check-in Time:  3:00 PM onwards      ║\n"
            "║  📋 Early Check-in: Subject to            ║\n"
            "║     availability (extra charge may apply) ║\n"
            "║                                          ║\n"
            "║  📄 Required Documents:                   ║\n"
            "║    • Valid Photo ID (Passport/DL)         ║\n"
            "║    • Reservation confirmation             ║\n"
            "║    • Credit card for incidentals          ║\n"
            "║                                          ║\n"
            "║  📝 Check-in Process:                     ║\n"
            "║    1. Present ID & reservation            ║\n"
            "║    2. Sign registration card              ║\n"
            "║    3. Collect key card                    ║\n"
            "║    4. Proceed to room                     ║\n"
            "║                                          ║\n"
            "║  💡 Express check-in available for        ║\n"
            "║     returning / VIP guests                ║\n"
            "╚══════════════════════════════════════════╝"
        )

    def _handle_checkout_info(self, entities):
        return (
            "╔══════════════════════════════════════════╗\n"
            "║      🚪 CHECK-OUT INFORMATION            ║\n"
            "╠══════════════════════════════════════════╣\n"
            "║                                          ║\n"
            "║  🕛 Check-out Time: 11:00 AM              ║\n"
            "║  📋 Late Check-out: Until 2 PM (+$50)    ║\n"
            "║     Until 6 PM (+50% day rate)           ║\n"
            "║                                          ║\n"
            "║  📝 Check-out Process:                    ║\n"
            "║    1. Review folio / charges              ║\n"
            "║    2. Settle outstanding balance          ║\n"
            "║    3. Return key cards                    ║\n"
            "║    4. Receive invoice / receipt           ║\n"
            "║                                          ║\n"
            "║  💡 Express check-out: Leave key in       ║\n"
            "║     room, invoice emailed to you          ║\n"
            "╚══════════════════════════════════════════╝"
        )

    # ── PAYMENTS ─────────────────────────────────────────────────────

    def _handle_payment_methods(self, entities):
        methods = self.hotel.get_accepted_payment_methods()
        return self.formatter.format_payment_methods(methods)

    def _handle_make_payment(self, entities):
        res_id = entities.get('reservation_id')
        if res_id:
            self.awaiting_input = {
                'type': 'make_payment', 'step': 'amount',
                'data': {'reservation_id': res_id}}
            return (f"💳 Processing payment for {res_id}\n"
                    f"Enter payment amount ($):")
        self.awaiting_input = {
            'type': 'make_payment', 'step': 'reservation_id', 'data': {}}
        return ("💳 Let's process a payment!\n"
                "(Type 'cancel' to abort)\n\n"
                "Enter the Reservation ID:")

    def _handle_payment_status(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID."
        info = self.hotel.get_payment_info(res_id)
        return self.formatter.format_payment_summary(info, res_id)

    def _handle_view_payments(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please specify a Reservation ID. Example: 'View payments for RES-2024-001'"
        info = self.hotel.get_payment_info(res_id)
        return self.formatter.format_payment_history(info, res_id)

    # ── REGISTRATION CARD ────────────────────────────────────────────

    def _handle_view_reg_card(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID. Example: 'View registration card RES-2024-001'"
        card = self.hotel.get_registration_card(res_id)
        if not card:
            return (f"❌ No registration card found for {res_id}.\n"
                    f"Tip: Registration cards are created during check-in.")
        return self.formatter.format_registration_card(card)

    def _handle_create_reg_card(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID."
        card_id, msg = self.hotel.create_registration_card(res_id)
        if card_id:
            return f"✅ {msg}\n   Card ID: {card_id}"
        return f"❌ {msg}"

    # ── INVOICES ─────────────────────────────────────────────────────

    def _handle_view_invoice(self, entities):
        inv_id = entities.get('invoice_id')
        if not inv_id:
            return "Please provide an Invoice ID. Example: 'View invoice INV-20241220-ABC123'"
        invoice = self.hotel.get_invoice_details(inv_id)
        if not invoice:
            return f"❌ Invoice '{inv_id}' not found."
        return self.formatter.format_invoice(invoice)

    def _handle_generate_bill(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID. Example: 'Generate bill for RES-2024-001'"
        bill = self.hotel.generate_bill_summary(res_id)
        if not bill:
            return f"❌ Reservation '{res_id}' not found."
        return self.formatter.format_bill_summary(bill)

    def _handle_list_invoices(self, entities):
        res_id = entities.get('reservation_id')
        if not res_id:
            return "Please provide a Reservation ID."
        invoices = self.hotel.get_invoices_for_reservation(res_id)
        if not invoices:
            return f"📋 No invoices found for {res_id}."
        return self.formatter.format_invoice_list(invoices, res_id)

    # ── GUEST ────────────────────────────────────────────────────────

    def _handle_register_guest(self, entities):
        self.awaiting_input = {
            'type': 'register_guest', 'step': 'first_name', 'data': {}}
        return ("👤 Let's register a new guest!\n"
                "(Type 'cancel' to abort)\n\n"
                "Enter first name:")

    def _handle_find_guest(self, entities):
        name = entities.get('guest_name')
        if not name:
            return "Please provide a guest name. Example: 'Find guest John'"
        guests = self.hotel.find_guest(name)
        if not guests:
            return f"❌ No guest found with name '{name}'."
        return self.formatter.format_guest_list(guests)

    # ── SERVICES ─────────────────────────────────────────────────────

    def _handle_add_service(self, entities):
        res_id = entities.get('reservation_id')
        if res_id:
            self.awaiting_input = {
                'type': 'add_service', 'step': 'service_name',
                'data': {'reservation_id': res_id}}
            return ("Available services:\n"
                    "  1. Room Service   2. Laundry   3. Spa\n"
                    "  4. Mini Bar   5. Airport Transfer   6. Other\n"
                    "Enter service name or number:")
        self.awaiting_input = {
            'type': 'add_service', 'step': 'reservation_id', 'data': {}}
        return ("🔧 Add Service Charge\n(Type 'cancel' to abort)\n\n"
                "Enter the Reservation ID:")

    # ── HOTEL INFO ───────────────────────────────────────────────────

    def _handle_hotel_info(self, entities):
        return (
            "╔══════════════════════════════════════════════════════╗\n"
            f"║  🏨 {self.hotel.HOTEL_NAME:<46} ║\n"
            "╠══════════════════════════════════════════════════════╣\n"
            f"║  📍 {self.hotel.HOTEL_ADDRESS:<46} ║\n"
            f"║  📞 {self.hotel.HOTEL_PHONE:<46} ║\n"
            f"║  ✉️  {self.hotel.HOTEL_EMAIL:<46} ║\n"
            "║                                                      ║\n"
            "║  🕐 Front Desk: 24/7                                 ║\n"
            "║  🅿️  Valet Parking Available                          ║\n"
            "║  🏊 Pool Hours: 6 AM – 10 PM                         ║\n"
            "║  🍽️  Restaurant: 7 AM – 11 PM                        ║\n"
            "║  💆 Spa: 9 AM – 9 PM                                 ║\n"
            "║  🏋️  Gym: 24/7 Access                                ║\n"
            "╚══════════════════════════════════════════════════════╝"
        )

    # ── UNKNOWN ──────────────────────────────────────────────────────

    def _handle_unknown(self, entities):
        return (
            "🤔 I'm not sure I understand that. Here are some things I can help with:\n\n"
            "  • 'Check room availability'\n"
            "  • 'Make a reservation'\n"
            "  • 'Check in / Check out'\n"
            "  • 'Payment methods' or 'Make a payment'\n"
            "  • 'View registration card'\n"
            "  • 'View invoice' or 'Generate bill'\n"
            "  • 'Register guest' or 'Find guest'\n\n"
            "Type 'help' for the full list of commands."
        )