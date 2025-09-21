"""
Operations Controller - Main business logic for the Ops Co-Pilot.
Handles task capture, planning, briefs, and client management.
"""

import re
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from models.data_store import DataStore
from utils.timezone import now_brisbane, format_brisbane_time


class OpsController:
    """Main controller for operations management."""

    def __init__(self, data_store: DataStore):
        self.data_store = data_store

    def capture_text(self, text: str) -> Dict:
        """Parse free-form text into tasks, notes, and risks."""
        print(f"📝 Capturing: {text[:100]}...")

        # Simple task extraction patterns
        tasks = self._extract_tasks(text)
        notes = self._extract_notes(text)
        risks = self._extract_risks(text)

        result = {
            'tasks_created': len(tasks),
            'notes_created': len(notes),
            'risks_identified': len(risks)
        }

        # Create tasks
        for task_data in tasks:
            task = self.data_store.upsert('tasks', task_data)
            print(f"✅ Created task: {task['title']} [{task['id']}]")

        # Create notes
        for note_data in notes:
            note = self.data_store.upsert('notes', note_data)
            print(f"📄 Created note: {note['content'][:50]}...")

        if len(risks) > 0:
            print(f"⚠️  Identified {len(risks)} potential risks")

        return result

    def _extract_tasks(self, text: str) -> List[Dict]:
        """Extract tasks from text using patterns."""
        tasks = []

        # Look for action words and patterns
        action_patterns = [
            r'(need to|should|must|todo|task:?)\s+(.+?)(?:\.|$|\n)',
            r'(implement|create|build|fix|update|add)\s+(.+?)(?:\.|$|\n)',
            r'[-*]\s*(.+?)(?:\.|$|\n)',  # Bullet points
        ]

        for pattern in action_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                task_text = match.group(-1).strip()
                if len(task_text) > 5:  # Filter out very short matches
                    task = {
                        'title': task_text,
                        'description': f"Extracted from: {text[:100]}...",
                        'client_id': 'client_general',  # Default client
                        'status': 'todo',
                        'priority': 'P2',
                        'assignee': 'Eddie',
                        'area': 'General',
                        'impact': 3,
                        'confidence': 0.7,
                        'effort': 3
                    }
                    tasks.append(task)

        return tasks

    def _extract_notes(self, text: str) -> List[Dict]:
        """Extract general notes from text."""
        # For now, treat the whole text as a note if no tasks were extracted
        notes = []
        if not self._extract_tasks(text):
            note = {
                'type': 'note',
                'content': text,
                'client_id': 'client_general',
                'owner': 'Eddie'
            }
            notes.append(note)
        return notes

    def _extract_risks(self, text: str) -> List[str]:
        """Extract potential risks from text."""
        risk_keywords = ['risk', 'concern', 'worry', 'problem', 'issue', 'blocker']
        risks = []

        for keyword in risk_keywords:
            if keyword in text.lower():
                risks.append(f"Potential risk identified: {keyword} mentioned in context")

        return risks

    def daily_brief(self):
        """Generate and display daily brief."""
        print("\n🌅 Daily Brief - " + format_brisbane_time(now_brisbane()))
        print("=" * 60)

        # Top 3 tasks for today
        today_tasks = self._get_today_tasks()
        print("\n📋 Top 3 Tasks Today:")
        for i, task in enumerate(today_tasks[:3], 1):
            status_emoji = {'todo': '⏳', 'doing': '🔄', 'blocked': '🚫', 'done': '✅'}
            print(f"  {i}. {status_emoji.get(task['status'], '❓')} {task['title']}")
            if task.get('client_id'):
                client = self.data_store.get_by_id('clients', task['client_id'])
                client_name = client['name'] if client else task['client_id']
                print(f"     Client: {client_name}")

        # Active blockers
        blocked_tasks = self.data_store.query('tasks', lambda x: x['status'] == 'blocked')
        if blocked_tasks:
            print(f"\n🚫 Blockers ({len(blocked_tasks)}):")
            for task in blocked_tasks[:3]:
                print(f"  • {task['title']}")

        # Running timers
        active_timers = self.data_store.get_active_timers()
        if active_timers:
            print(f"\n⏱️  Active Timers ({len(active_timers)}):")
            for task_id, timer in active_timers.items():
                task = self.data_store.get_by_id('tasks', task_id)
                if task:
                    start_time = datetime.fromisoformat(timer['start_time'])
                    duration = now_brisbane() - start_time
                    print(f"  • {task['title']} ({int(duration.total_seconds() / 60)}m)")

        # One leverage move suggestion
        print("\n💡 Leverage Move:")
        print("  Consider batching similar tasks or automating repetitive work")

    def _get_today_tasks(self) -> List[Dict]:
        """Get tasks prioritized for today."""
        # Get high priority tasks, sort by ICE score
        tasks = self.data_store.query('tasks', lambda x: x['status'] in ['todo', 'doing'])

        # Calculate ICE scores and sort
        for task in tasks:
            ice_score = (task.get('impact', 3) * task.get('confidence', 0.7)) / task.get('effort', 3)
            task['_ice_score'] = ice_score

        tasks.sort(key=lambda x: x.get('_ice_score', 0), reverse=True)
        return tasks

    def plan_week(self):
        """Generate weekly plan with ICE prioritization."""
        print("\n📅 Weekly Plan - Week of " + format_brisbane_time(now_brisbane()))
        print("=" * 60)

        # Get all pending tasks by client
        tasks = self.data_store.query('tasks', lambda x: x['status'] in ['todo', 'doing'])
        clients = self.data_store.query('clients')

        client_map = {c['id']: c['name'] for c in clients}

        # Group by client
        by_client = {}
        for task in tasks:
            client_id = task.get('client_id', 'unknown')
            if client_id not in by_client:
                by_client[client_id] = []
            by_client[client_id].append(task)

        # Display plan by client
        for client_id, client_tasks in by_client.items():
            client_name = client_map.get(client_id, client_id)
            print(f"\n🏢 {client_name}")

            # Sort by ICE score
            for task in client_tasks:
                ice_score = (task.get('impact', 3) * task.get('confidence', 0.7)) / task.get('effort', 3)
                task['_ice_score'] = ice_score

            client_tasks.sort(key=lambda x: x.get('_ice_score', 0), reverse=True)

            for task in client_tasks[:5]:  # Top 5 per client
                ice = task.get('_ice_score', 0)
                hours = task.get('est_hours', 'TBD')
                print(f"  • {task['title']} (ICE: {ice:.1f}, Est: {hours}h)")

    def start_timer(self, task_id: str):
        """Start time tracking for a task."""
        if not task_id:
            print("❌ Please provide a task ID")
            return

        task = self.data_store.get_by_id('tasks', task_id)
        if not task:
            print(f"❌ Task not found: {task_id}")
            return

        # Check if already running
        active_timers = self.data_store.get_active_timers()
        if task_id in active_timers:
            print(f"⏱️  Timer already running for: {task['title']}")
            return

        # Start timer
        timer = self.data_store.start_timer(task_id)
        print(f"▶️  Started timer for: {task['title']}")

        # Update task status to 'doing' if it was 'todo'
        if task['status'] == 'todo':
            task['status'] = 'doing'
            self.data_store.upsert('tasks', task)

    def stop_timer(self, task_id: str):
        """Stop time tracking for a task."""
        if not task_id:
            print("❌ Please provide a task ID")
            return

        time_entry = self.data_store.stop_timer(task_id)
        if time_entry:
            minutes = time_entry['minutes']
            task = self.data_store.get_by_id('tasks', task_id)
            print(f"⏹️  Stopped timer: {minutes}m logged for {task['title']}")
        else:
            print(f"❌ No active timer found for task: {task_id}")

    def list_tasks(self):
        """List all active tasks."""
        tasks = self.data_store.query('tasks', lambda x: x['status'] != 'done')

        if not tasks:
            print("📝 No active tasks found")
            return

        print(f"\n📋 Active Tasks ({len(tasks)})")
        print("=" * 60)

        for task in tasks:
            status_emoji = {'todo': '⏳', 'doing': '🔄', 'blocked': '🚫'}
            client = self.data_store.get_by_id('clients', task.get('client_id', ''))
            client_name = client['name'] if client else 'Unknown'

            print(f"{status_emoji.get(task['status'], '❓')} {task['id']}: {task['title']}")
            print(f"   Client: {client_name} | Priority: {task.get('priority', 'P2')} | Area: {task.get('area', 'General')}")

    def list_clients(self):
        """List all clients."""
        clients = self.data_store.query('clients')

        if not clients:
            print("🏢 No clients found")
            return

        print(f"\n🏢 Clients ({len(clients)})")
        print("=" * 40)

        for client in clients:
            status_emoji = {'active': '🟢', 'inactive': '🔴', 'paused': '🟡', 'archived': '⚫'}
            print(f"{status_emoji.get(client['status'], '❓')} {client['id']}: {client['name']}")
            if client.get('billing_model'):
                billing = client['billing_model']
                print(f"   Billing: {billing['type']} @ {billing['rate']} {billing['currency']}")

    def show_client_hub(self, client_id: str):
        """Show comprehensive client view."""
        if not client_id:
            print("❌ Please provide a client ID")
            return

        client = self.data_store.get_by_id('clients', client_id)
        if not client:
            print(f"❌ Client not found: {client_id}")
            return

        print(f"\n🏢 Client Hub: {client['name']}")
        print("=" * 60)

        # Basic info
        print(f"Status: {client['status']}")
        if client.get('billing_model'):
            billing = client['billing_model']
            print(f"Billing: {billing['type']} @ {billing['rate']} {billing['currency']}")

        # Goals and constraints
        if client.get('goals'):
            print(f"\n🎯 Goals:")
            for goal in client['goals']:
                print(f"  • {goal}")

        if client.get('constraints'):
            print(f"\n⚠️  Constraints:")
            for constraint in client['constraints']:
                print(f"  • {constraint}")

        # Active tasks
        tasks = self.data_store.query('tasks', lambda x: x.get('client_id') == client_id and x['status'] != 'done')
        if tasks:
            print(f"\n📋 Active Tasks ({len(tasks)}):")
            for task in tasks[:5]:
                status_emoji = {'todo': '⏳', 'doing': '🔄', 'blocked': '🚫'}
                print(f"  {status_emoji.get(task['status'], '❓')} {task['title']}")

    def generate_invoice(self, client_id: str):
        """Generate billing report for client."""
        print(f"💰 Invoice generation for {client_id} - Feature coming soon!")

    def weekly_review(self):
        """Generate weekly review."""
        print(f"\n📊 Weekly Review - {format_brisbane_time(now_brisbane())}")
        print("=" * 60)
        print("📈 Outcomes vs Plan: Review feature coming soon")
        print("📋 Next Week Planning: Planning feature coming soon")