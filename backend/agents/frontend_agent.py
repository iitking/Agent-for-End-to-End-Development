import logging
from backend.agents.base import BaseAgent
from backend.schemas.agent_contract import AgentInput, AgentResult
from backend.tools.command_runner import CommandRunner
from backend.tools.file_manager import FileManager

logger = logging.getLogger("agents.frontend")


class FrontendAgent(BaseAgent):
    def __init__(self, llm=None):
        super().__init__(name="frontend_agent", llm=llm)

    def execute(
        self,
        task_input: AgentInput,
        file_manager: FileManager,
        command_runner: CommandRunner,
    ) -> AgentResult:
        logger.info("Generating frontend dashboard for: %s", task_input.project_name)

        html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Application Dashboard</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-900 text-slate-100 min-h-screen p-8">
  <div class="max-w-4xl mx-auto space-y-6">
    <header class="border-b border-slate-700 pb-4 flex justify-between items-center">
      <div>
        <h1 class="text-2xl font-bold text-white tracking-wide" id="app-title">Application Console</h1>
        <p class="text-sm text-slate-400">Live API Management Interface</p>
      </div>
      <div id="connection-badge" class="px-3 py-1 bg-emerald-950 text-emerald-400 text-xs rounded-full border border-emerald-800">
        API Connected
      </div>
    </header>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div class="bg-slate-800/80 p-5 rounded-xl border border-slate-700 md:col-span-1 space-y-4">
        <h2 class="text-lg font-semibold text-slate-200">New Item</h2>
        <form id="create-form" class="space-y-3">
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Title</label>
            <input id="item-title" required class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500" placeholder="Enter title" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-400 mb-1">Description</label>
            <textarea id="item-desc" rows="3" class="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500" placeholder="Optional details"></textarea>
          </div>
          <button type="submit" class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-medium py-2 rounded-lg text-sm transition">
            Save Item
          </button>
        </form>
      </div>

      <div class="bg-slate-800/80 p-5 rounded-xl border border-slate-700 md:col-span-2 space-y-4">
        <div class="flex justify-between items-center">
          <h2 class="text-lg font-semibold text-slate-200">Items List</h2>
          <select id="filter-status" class="bg-slate-900 border border-slate-700 text-xs text-slate-300 rounded-lg px-2 py-1">
            <option value="">All Statuses</option>
            <option value="pending">Pending</option>
            <option value="in_progress">In Progress</option>
            <option value="completed">Completed</option>
          </select>
        </div>
        <div id="items-container" class="space-y-2 max-h-96 overflow-y-auto">
          <p class="text-slate-500 text-sm">Loading items...</p>
        </div>
      </div>
    </div>
  </div>

  <script>
    async function loadItems() {
      const container = document.getElementById('items-container');
      const statusFilter = document.getElementById('filter-status').value;
      const url = statusFilter ? `/api/v1/tasks?status=${statusFilter}` : '/api/v1/tasks';
      try {
        const res = await fetch(url);
        if (!res.ok) throw new Error('Failed to load items');
        const items = await res.json();
        if (items.length === 0) {
          container.innerHTML = '<p class="text-slate-500 text-sm italic">No items found.</p>';
          return;
        }
        container.innerHTML = items.map(item => `
          <div class="p-3 bg-slate-900/90 rounded-lg border border-slate-800 flex justify-between items-start">
            <div>
              <span class="font-medium text-white text-sm">${item.title}</span>
              ${item.description ? `<p class="text-xs text-slate-400 mt-1">${item.description}</p>` : ''}
              <span class="inline-block mt-2 px-2 py-0.5 text-xs rounded bg-slate-800 text-indigo-300 border border-slate-700">${item.status}</span>
            </div>
            <button onclick="deleteItem('${item.id}')" class="text-rose-400 hover:text-rose-300 text-xs">Delete</button>
          </div>
        `).join('');
      } catch (err) {
        container.innerHTML = `<p class="text-rose-400 text-xs">Error connecting to backend: ${err.message}</p>`;
      }
    }

    async function deleteItem(id) {
      await fetch(`/api/v1/tasks/${id}`, { method: 'DELETE' });
      loadItems();
    }

    document.getElementById('create-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const title = document.getElementById('item-title').value;
      const description = document.getElementById('item-desc').value;
      await fetch('/api/v1/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, description, status: 'pending' })
      });
      document.getElementById('item-title').value = '';
      document.getElementById('item-desc').value = '';
      loadItems();
    });

    document.getElementById('filter-status').addEventListener('change', loadItems);
    loadItems();
  </script>
</body>
</html>
'''
        file_manager.write_file("static/index.html", html_content)

        return AgentResult(
            task_id=task_input.task_id,
            status="completed",
            summary="Generated responsive web dashboard in static/index.html with CRUD & filtering controls.",
            files_changed=["static/index.html"],
        )
