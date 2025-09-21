"""
Data Store - JSON-based persistent storage for all system data.
Implements the canonical data storage with validation.
"""

import os
import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import jsonschema

from utils.timezone import now_brisbane, BRISBANE_TZ


class DataStore:
    """JSON-based data store with schema validation."""

    def __init__(self, data_dir: str = "data/stores"):
        self.data_dir = Path(data_dir)
        self.schema_dir = Path("data/schemas")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Initialize data files
        self.files = {
            'clients': self.data_dir / 'clients.json',
            'projects': self.data_dir / 'projects.json',
            'tasks': self.data_dir / 'tasks.json',
            'notes': self.data_dir / 'notes.json',
            'time_entries': self.data_dir / 'time_entries.json',
            'active_timers': self.data_dir / 'active_timers.json'
        }

        # Load schemas
        self.schemas = {}
        self._load_schemas()

        # Initialize empty data files if they don't exist
        for key, filepath in self.files.items():
            if not filepath.exists():
                # active_timers should be a dict, others are lists
                default_data = {} if key == 'active_timers' else []
                self._write_json(filepath, default_data)

    def _load_schemas(self):
        """Load JSON schemas for validation."""
        schema_files = {
            'client': 'client.json',
            'task': 'task.json'
        }

        for schema_name, filename in schema_files.items():
            schema_path = self.schema_dir / filename
            if schema_path.exists():
                self.schemas[schema_name] = self._read_json(schema_path)

    def _read_json(self, filepath: Path) -> Any:
        """Read JSON from file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _write_json(self, filepath: Path, data: Any):
        """Write JSON to file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)

    def _validate_object(self, obj_type: str, data: Dict) -> bool:
        """Validate object against its schema."""
        if obj_type in self.schemas:
            try:
                jsonschema.validate(data, self.schemas[obj_type])
                return True
            except jsonschema.ValidationError as e:
                print(f"❌ Validation error for {obj_type}: {e.message}")
                return False
        return True  # No schema means no validation

    def _generate_id(self, prefix: str) -> str:
        """Generate unique ID with prefix."""
        return f"{prefix}_{uuid.uuid4().hex[:8]}"

    def upsert(self, obj_type: str, data: Dict) -> Dict:
        """Insert or update object."""
        # Add timestamps
        now = now_brisbane()
        if 'id' not in data:
            data['id'] = self._generate_id(obj_type.rstrip('s'))
            data['created_at'] = now.isoformat()
        data['updated_at'] = now.isoformat()

        # Validate
        if not self._validate_object(obj_type.rstrip('s'), data):
            raise ValueError(f"Invalid {obj_type} data")

        # Load existing data
        filepath = self.files.get(obj_type, self.data_dir / f"{obj_type}.json")
        objects = self._read_json(filepath)

        # Find existing object or append new one
        existing_index = None
        for i, obj in enumerate(objects):
            if obj.get('id') == data['id']:
                existing_index = i
                break

        if existing_index is not None:
            objects[existing_index] = data
        else:
            objects.append(data)

        # Save
        self._write_json(filepath, objects)
        return data

    def query(self, obj_type: str, filter_func=None, sort_key=None, limit=None) -> List[Dict]:
        """Query objects with optional filtering and sorting."""
        filepath = self.files.get(obj_type, self.data_dir / f"{obj_type}.json")
        objects = self._read_json(filepath)

        # Apply filter
        if filter_func:
            objects = [obj for obj in objects if filter_func(obj)]

        # Apply sorting
        if sort_key:
            reverse = sort_key.startswith('-')
            key = sort_key.lstrip('-')
            objects.sort(key=lambda x: x.get(key, ''), reverse=reverse)

        # Apply limit
        if limit:
            objects = objects[:limit]

        return objects

    def get_by_id(self, obj_type: str, obj_id: str) -> Optional[Dict]:
        """Get single object by ID."""
        results = self.query(obj_type, lambda x: x.get('id') == obj_id, limit=1)
        return results[0] if results else None

    def delete(self, obj_type: str, obj_id: str) -> bool:
        """Delete object by ID."""
        filepath = self.files.get(obj_type, self.data_dir / f"{obj_type}.json")
        objects = self._read_json(filepath)

        original_length = len(objects)
        objects = [obj for obj in objects if obj.get('id') != obj_id]

        if len(objects) < original_length:
            self._write_json(filepath, objects)
            return True
        return False

    def get_active_timers(self) -> Dict:
        """Get currently running timers."""
        timers = self._read_json(self.files['active_timers'])
        # Ensure we always return a dict, not a list
        if isinstance(timers, list):
            return {}
        return timers

    def start_timer(self, task_id: str) -> Dict:
        """Start timer for a task."""
        timers = self.get_active_timers()
        timer_data = {
            'task_id': task_id,
            'start_time': now_brisbane().isoformat(),
            'id': self._generate_id('timer')
        }
        timers[task_id] = timer_data
        self._write_json(self.files['active_timers'], timers)
        return timer_data

    def stop_timer(self, task_id: str) -> Optional[Dict]:
        """Stop timer and create time entry."""
        timers = self.get_active_timers()
        if task_id not in timers:
            return None

        timer = timers.pop(task_id)
        end_time = now_brisbane()
        start_time = datetime.fromisoformat(timer['start_time'])
        minutes = int((end_time - start_time).total_seconds() / 60)

        # Get task to find client_id
        task = self.get_by_id('tasks', task_id)
        if not task:
            return None

        # Create time entry
        time_entry = {
            'task_id': task_id,
            'client_id': task['client_id'],
            'project_id': task.get('project_id'),
            'start': timer['start_time'],
            'end': end_time.isoformat(),
            'minutes': minutes,
            'billable': True,
            'notes': f"Work on: {task['title']}"
        }

        # Save time entry and update task
        self.upsert('time_entries', time_entry)

        # Update task logged minutes
        task['logged_minutes'] = task.get('logged_minutes', 0) + minutes
        self.upsert('tasks', task)

        # Save updated timers
        self._write_json(self.files['active_timers'], timers)

        return time_entry