#!/usr/bin/env python3
"""
Freelance Ops Co-Pilot
Eddie's AI operations management system for multi-client e-commerce workflows.
"""

import sys
import os
from datetime import datetime, timezone
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from controllers.ops_controller import OpsController
from models.data_store import DataStore
from utils.timezone import BRISBANE_TZ


class FreelanceOpsCopilot:
    """Main application class for the Freelance Ops Co-Pilot system."""

    def __init__(self):
        self.data_store = DataStore()
        self.ops_controller = OpsController(self.data_store)
        self.running = True

    def start(self):
        """Start the interactive system."""
        print("🚀 Freelance Ops Co-Pilot - Eddie's Multi-Client Operations System")
        print("Type 'help' for commands or 'quit' to exit\n")

        # Show daily brief on startup
        self.ops_controller.daily_brief()

        while self.running:
            try:
                user_input = input("\n> ").strip()
                if user_input.lower() in ['quit', 'exit', 'q']:
                    self.running = False
                    print("👋 Goodbye!")
                else:
                    self.process_command(user_input)

            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                break
            except Exception as e:
                print(f"❌ Error: {e}")

    def process_command(self, command: str):
        """Process user commands and slash commands."""
        if command.startswith('/'):
            self.handle_slash_command(command)
        elif command.lower() == 'help':
            self.show_help()
        else:
            # Default to capture mode for free-form text
            self.ops_controller.capture_text(command)

    def handle_slash_command(self, command: str):
        """Handle slash commands."""
        parts = command[1:].split(' ', 1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        handlers = {
            'capture': lambda: self.ops_controller.capture_text(args),
            'plan': lambda: self.ops_controller.plan_week() if args == 'week' else print("Usage: /plan week"),
            'brief': lambda: self.ops_controller.daily_brief() if args == 'today' else print("Usage: /brief today"),
            'start': lambda: self.ops_controller.start_timer(args),
            'stop': lambda: self.ops_controller.stop_timer(args),
            'client': lambda: self.ops_controller.show_client_hub(args),
            'invoice': lambda: self.ops_controller.generate_invoice(args),
            'review': lambda: self.ops_controller.weekly_review(),
            'tasks': lambda: self.ops_controller.list_tasks(),
            'clients': lambda: self.ops_controller.list_clients(),
        }

        if cmd in handlers:
            handlers[cmd]()
        else:
            print(f"❌ Unknown command: /{cmd}")
            self.show_help()

    def show_help(self):
        """Show available commands."""
        help_text = """
📋 Available Commands:

Slash Commands:
  /capture <text>     - Parse notes into tasks/risks
  /plan week          - Generate weekly plan with ICE scores
  /brief today        - Daily top 3, blockers, leverage moves
  /start <task_id>    - Begin time tracking
  /stop <task_id>     - Stop time tracking
  /client <client_id> - Show client hub view
  /invoice <client_id> - Generate billing report
  /review             - Weekly review and next week planning
  /tasks              - List all tasks
  /clients            - List all clients

Other Commands:
  help                - Show this help
  quit/exit/q         - Exit the system

Any other text will be captured and parsed for tasks/notes.
"""
        print(help_text)


if __name__ == "__main__":
    app = FreelanceOpsCopilot()
    app.start()