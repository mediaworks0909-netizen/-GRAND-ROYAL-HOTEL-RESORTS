#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════════════╗
║          🏨 AI HOSPITALITY CHATBOT – MAIN APPLICATION 🏨         ║
║                                                                   ║
║  A comprehensive AI-powered chatbot for hotel management          ║
║  including check-in, check-out, reservations, payments,           ║
║  registration cards, invoices, and more.                          ║
╚═══════════════════════════════════════════════════════════════════╝
"""

import sys
import os
from chatbot_engine import HospitalityChatbot


def print_banner():
    """Display the application startup banner."""
    banner = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║     🏨  GRAND ROYAL HOTEL & RESORTS  🏨                           ║
║         AI Hospitality Management Chatbot                         ║
║                                                                   ║
║     ┌─────────────────────────────────────────────┐               ║
║     │  ✅ Check-in / Check-out Assistance         │               ║
║     │  📋 Reservation Management                  │               ║
║     │  💳 Payment Processing                      │               ║
║     │  📄 Registration Cards                      │               ║
║     │  🧾 Invoice & Billing                       │               ║
║     │  👤 Guest Management                        │               ║
║     │  🛏️  Room Information                       │               ║
║     └─────────────────────────────────────────────┘               ║
║                                                                   ║
║     Type 'hello' to start  |  'help' for commands  | 'bye' exit  ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def print_sample_data_info():
    """Show info about pre-loaded sample data."""
    info = """
┌──────────────────────────────────────────────────────────────┐
│  📊 SAMPLE DATA LOADED                                       │
│                                                              │
│  Guests:                                                     │
│    ID 1: John Smith (Gold VIP)                               │
│    ID 2: Emily Johnson                                       │
│    ID 3: Raj Patel (Platinum VIP)                            │
│    ID 4: Sophie Martin                                       │
│                                                              │
│  Reservations:                                               │
│    RES-2024-001 : John Smith     | Room 103  | Checked In    │
│    RES-2024-002 : Emily Johnson  | Room 301  | Confirmed     │
│    RES-2024-003 : Raj Patel      | Room 401  | Checked In    │
│    RES-2024-004 : Sophie Martin  | Room 101  | Confirmed     │
│                                                              │
│  Try: "view reservation RES-2024-001"                        │
│       "check room availability"                              │
│       "check out RES-2024-001"                               │
│       "payment methods"                                      │
└──────────────────────────────────────────────────────────────┘
"""
    print(info)


def run_interactive_chat():
    """Run the interactive chatbot session."""
    chatbot = HospitalityChatbot()

    print_banner()
    print_sample_data_info()

    while True:
        try:
            user_input = input("\n🧑 You: ").strip()

            if not user_input:
                continue

            if user_input.lower() in ('exit', 'quit', 'q'):
                print("\n" + chatbot.process_message("goodbye"))
                break

            response = chatbot.process_message(user_input)
            print(f"\n🤖 Assistant:\n{response}")

        except KeyboardInterrupt:
            print("\n\n" + chatbot.process_message("goodbye"))
            break
        except Exception as e:
            print(f"\n⚠️  An error occurred: {str(e)}")
            print("   Please try again or type 'help' for assistance.")


def run_demo():
    """Run a demonstration of key chatbot features."""
    chatbot = HospitalityChatbot()

    print("\n" + "=" * 70)
    print("  🎬 RUNNING DEMO MODE – Showcasing Chatbot Capabilities")
    print("=" * 70)

    demo_messages = [
        ("Greeting", "Hello"),
        ("Room Availability", "Check room availability"),
        ("Room Types", "Show room types and rates"),
        ("Room Info", "Room info for 301"),
        ("View Reservation", "View reservation RES-2024-001"),
        ("List Reservations", "List all reservations"),
        ("Search Guest", "Find guest John"),
        ("Payment Methods", "What payment methods do you accept?"),
        ("Check-in Info", "What is the check-in time?"),
        ("Check-out Info", "Check-out procedure"),
        ("Generate Bill", "Generate bill for RES-2024-001"),
        ("Hotel Info", "Tell me about the hotel"),
        ("Help", "help"),
    ]

    for title, message in demo_messages:
        print(f"\n{'─' * 70}")
        print(f"  📝 Demo: {title}")
        print(f"  🧑 User: \"{message}\"")
        print(f"{'─' * 70}")
        response = chatbot.process_message(message)
        print(f"  🤖 Response:\n{response}")
        input("  [Press Enter to continue...]")

    print("\n" + "=" * 70)
    print("  ✅ Demo Complete! Run the chatbot interactively for full features.")
    print("=" * 70)


def main():
    """Main entry point for the application."""
    # Clean up old DB for fresh start (optional)
    if '--fresh' in sys.argv:
        if os.path.exists('hotel_management.db'):
            os.remove('hotel_management.db')
            print("🔄 Fresh database created.")

    if '--demo' in sys.argv:
        run_demo()
    else:
        run_interactive_chat()


if __name__ == "__main__":
    main()