#!/usr/bin/env python3
"""
Flask Web Application for Freelance Ops Co-Pilot
Web interface for Eddie's AI operations management system.
"""

import sys
import os
from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_cors import CORS
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from controllers.ops_controller import OpsController
from models.data_store import DataStore
from utils.timezone import now_brisbane, format_brisbane_time

app = Flask(__name__, template_folder='templates/web', static_folder='static')
CORS(app)

# Initialize the ops system
data_store = DataStore()
ops_controller = OpsController(data_store)

@app.route('/')
def dashboard():
    """Main dashboard view."""
    # Get dashboard data
    active_tasks = data_store.query('tasks', lambda x: x['status'] != 'done', limit=10)
    clients = data_store.query('clients', lambda x: x['status'] == 'active')
    active_timers = data_store.get_active_timers()

    # Calculate running timer durations
    timer_info = []
    for task_id, timer in active_timers.items():
        task = data_store.get_by_id('tasks', task_id)
        if task:
            start_time = datetime.fromisoformat(timer['start_time'])
            duration_minutes = int((now_brisbane() - start_time).total_seconds() / 60)
            timer_info.append({
                'task': task,
                'duration_minutes': duration_minutes,
                'timer_id': timer['id']
            })

    return render_template('dashboard.html',
                         tasks=active_tasks,
                         clients=clients,
                         timers=timer_info,
                         current_time=format_brisbane_time(now_brisbane()))

@app.route('/tasks')
def tasks():
    """Tasks management page."""
    status_filter = request.args.get('status', 'active')

    if status_filter == 'active':
        task_list = data_store.query('tasks', lambda x: x['status'] != 'done')
    else:
        task_list = data_store.query('tasks', lambda x: x['status'] == status_filter)

    # Get client names
    clients = {c['id']: c['name'] for c in data_store.query('clients')}

    return render_template('tasks.html',
                         tasks=task_list,
                         clients=clients,
                         status_filter=status_filter)

@app.route('/clients')
def clients():
    """Clients management page."""
    client_list = data_store.query('clients')

    # Get task counts per client
    for client in client_list:
        active_tasks = data_store.query('tasks',
                                      lambda x: x.get('client_id') == client['id'] and x['status'] != 'done')
        client['active_task_count'] = len(active_tasks)

    return render_template('clients.html', clients=client_list)

@app.route('/client/<client_id>')
def client_detail(client_id):
    """Individual client detail page."""
    client = data_store.get_by_id('clients', client_id)
    if not client:
        return redirect(url_for('clients'))

    client_tasks = data_store.query('tasks', lambda x: x.get('client_id') == client_id)
    active_tasks = [t for t in client_tasks if t['status'] != 'done']
    completed_tasks = [t for t in client_tasks if t['status'] == 'done']

    # Get time entries for this client
    time_entries = data_store.query('time_entries', lambda x: x.get('client_id') == client_id, limit=20)
    total_hours = sum(entry.get('minutes', 0) for entry in time_entries) / 60

    return render_template('client_detail.html',
                         client=client,
                         active_tasks=active_tasks,
                         completed_tasks=completed_tasks,
                         time_entries=time_entries,
                         total_hours=total_hours)

@app.route('/capture', methods=['GET', 'POST'])
def capture():
    """Text capture and task extraction page."""
    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        if text:
            result = ops_controller.capture_text(text)
            return render_template('capture.html',
                                 success=True,
                                 result=result,
                                 original_text=text)

    return render_template('capture.html')

# API Routes
@app.route('/api/tasks', methods=['POST'])
def api_create_task():
    """Create a new task via API."""
    task_data = request.json
    task_data['assignee'] = 'Eddie'
    task_data['status'] = 'todo'

    if not task_data.get('client_id'):
        task_data['client_id'] = 'client_general'

    try:
        task = data_store.upsert('tasks', task_data)
        return jsonify({'success': True, 'task': task})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/tasks/<task_id>/status', methods=['PUT'])
def api_update_task_status(task_id):
    """Update task status."""
    task = data_store.get_by_id('tasks', task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404

    new_status = request.json.get('status')
    if new_status not in ['todo', 'doing', 'blocked', 'done']:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400

    task['status'] = new_status
    data_store.upsert('tasks', task)

    return jsonify({'success': True, 'task': task})

@app.route('/api/timer/start/<task_id>', methods=['POST'])
def api_start_timer(task_id):
    """Start timer for a task."""
    task = data_store.get_by_id('tasks', task_id)
    if not task:
        return jsonify({'success': False, 'error': 'Task not found'}), 404

    # Check if timer already running
    active_timers = data_store.get_active_timers()
    if task_id in active_timers:
        return jsonify({'success': False, 'error': 'Timer already running'})

    timer = data_store.start_timer(task_id)

    # Update task status to doing
    if task['status'] == 'todo':
        task['status'] = 'doing'
        data_store.upsert('tasks', task)

    return jsonify({'success': True, 'timer': timer})

@app.route('/api/timer/stop/<task_id>', methods=['POST'])
def api_stop_timer(task_id):
    """Stop timer for a task."""
    time_entry = data_store.stop_timer(task_id)
    if time_entry:
        return jsonify({'success': True, 'time_entry': time_entry})
    else:
        return jsonify({'success': False, 'error': 'No active timer found'})

@app.route('/api/capture', methods=['POST'])
def api_capture():
    """Capture text and extract tasks via API."""
    text = request.json.get('text', '').strip()
    if not text:
        return jsonify({'success': False, 'error': 'No text provided'})

    result = ops_controller.capture_text(text)
    return jsonify({'success': True, 'result': result})

@app.route('/api/clients', methods=['POST'])
def api_create_client():
    """Create a new client via API."""
    client_data = request.json
    client_data['status'] = 'active'

    try:
        client = data_store.upsert('clients', client_data)
        return jsonify({'success': True, 'client': client})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

if __name__ == '__main__':
    # Run on all interfaces for VPS access
    app.run(host='0.0.0.0', port=3000, debug=True)