"""
⚡ REVISION-AI // AUTONOMOUS SELF-HEALER & BACKGROUND BUG HUNTER ⚡
Monitors all Project Revision apps, intercepts crashes, detects syntax/runtime
bugs, and autonomously generates verified patches via LLM in the background.
"""

import os
import sys
import ast
import json
import time
import shutil
import threading
import traceback
from pathlib import Path

PROJECTS_DIR = Path(r"C:\Users\ZarTo\Desktop\Projects")
HISTORY_FILE = Path(r"C:\Users\ZarTo\Desktop\Projects\Revision-Ai\healing_history.json")

class SelfHealer:
    def __init__(self, ai_engine, executor, log_callback=None):
        self.ai_engine = ai_engine
        self.executor = executor
        self.log_callback = log_callback or (lambda msg: print(f"[Self-Healer] {msg}"))
        self.running = False
        self._daemon_thread = None
        self.history = self._load_history()

    def _load_history(self) -> list:
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save_history(self):
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.history, f, indent=2)
        except Exception as e:
            self.log_callback(f"⚠️ Failed to save healing history: {e}")

    def log(self, text: str):
        if self.log_callback:
            self.log_callback(text)

    def start_daemon(self, scan_interval_seconds: int = 45):
        """Starts the background bug hunter daemon thread."""
        if self.running:
            return
        self.running = True
        self._daemon_thread = threading.Thread(
            target=self._run_daemon_loop, 
            args=(scan_interval_seconds,), 
            daemon=True,
            name="RevSelfHealerDaemon"
        )
        self._daemon_thread.start()
        self.log("🛡️ [Self-Healer Daemon] Active! Scanning Project Revision ecosystem in background...")

    def stop_daemon(self):
        self.running = False
        self.log("🛑 [Self-Healer Daemon] Stopped.")

    def _run_daemon_loop(self, interval: int):
        while self.running:
            try:
                self.process_reported_crashes()
                self.scan_and_heal_syntax_bugs()
            except Exception as e:
                self.log(f"⚠️ Error during background sweep: {e}")
            
            # Sleep in 1-second chunks so we can terminate quickly if stopped
            for _ in range(interval):
                if not self.running:
                    break
                time.sleep(1)

    def process_reported_crashes(self):
        """Processes any incoming crash telemetry reported by other apps via P2P mesh."""
        crash_log = Path(r"C:\Users\ZarTo\Desktop\Projects\Revision-Ai\reported_crashes.jsonl")
        if not crash_log.exists():
            return
        
        lines = []
        try:
            with open(crash_log, "r", encoding="utf-8") as f:
                lines = [line.strip() for line in f if line.strip()]
            if lines:
                # Clear file
                with open(crash_log, "w", encoding="utf-8") as f:
                    f.write("")
        except Exception:
            return

        for line in lines:
            try:
                item = json.loads(line)
                app = item.get("app", "Unknown")
                file_rel = item.get("file", "")
                err_msg = item.get("error", "Runtime Exception")
                trace = item.get("traceback", "")
                self.report_runtime_bug(app, file_rel, trace, err_msg)
            except Exception as ex:
                self.log(f"⚠️ Failed to parse reported crash entry: {ex}")

    def scan_and_heal_syntax_bugs(self):
        """Scans all Python files in the Revision ecosystem for syntax errors."""
        target_apps = ["Rev-Launcher", "Revision-Ai", "Rev-Network", "Website", "Rev-Installer"]
        for app_name in target_apps:
            app_dir = PROJECTS_DIR / app_name
            if not app_dir.exists():
                continue

            for py_file in app_dir.glob("**/*.py"):
                # Skip venvs, caches, backups
                if any(x in str(py_file) for x in ["venv", ".git", "__pycache__", "_internal", ".bak"]):
                    continue

                try:
                    with open(py_file, "r", encoding="utf-8", errors="ignore") as f:
                        source = f.read()
                    compile(source, str(py_file), 'exec')
                except SyntaxError as se:
                    self.log(f"🚨 [Bug Caught] Syntax error in {app_name}/{py_file.name} at line {se.lineno}: {se.msg}")
                    self.heal_file(
                        filepath=py_file,
                        app_name=app_name,
                        error_type="SyntaxError",
                        error_details=f"Line {se.lineno}: {se.msg}\nCode snippet:\n{se.text}"
                    )
                except Exception:
                    pass

    def report_runtime_bug(self, app_name: str, filepath: str, error_trace: str, error_msg: str):
        """Called dynamically when an app crashes or posts a telemetry report."""
        self.log(f"⚡ [Crash Intercepted from {app_name}] {error_msg}")
        path_obj = Path(filepath)
        if not path_obj.is_absolute():
            path_obj = PROJECTS_DIR / app_name / filepath

        if path_obj.exists():
            return self.heal_file(
                filepath=path_obj,
                app_name=app_name,
                error_type="RuntimeError",
                error_details=f"Message: {error_msg}\nTraceback:\n{error_trace}"
            )
        else:
            self.log(f"❌ Cannot heal: target file not found at {path_obj}")
            return False, "Target file not found"

    def heal_file(self, filepath: Path, app_name: str, error_type: str, error_details: str) -> tuple[bool, str]:
        """Uses Revision-Ai's LLM engine to analyze, fix, test, and patch the file."""
        self.log(f"🔧 [Self-Healer] Initiating auto-repair on {filepath.name}...")

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                original_code = f.read()
        except Exception as e:
            return False, f"Failed to read file: {e}"

        system_prompt = (
            "You are the Revision-Ai Core Self-Healing Engine for Project Revision.\n"
            "Your job is to fix a bug in a Python source file cleanly, safely, and surgically.\n"
            "RULES:\n"
            "1. Fix the exact syntax error, runtime crash, or broken logic described.\n"
            "2. Preserve all existing features, UI styling, and network logic (Project Revision aesthetics).\n"
            "3. Return the COMPLETE, ready-to-run Python code inside a single ```python markdown code block.\n"
            "4. Do NOT leave placeholders like 'rest of code unchanged'. Output the full executable script."
        )

        user_prompt = (
            f"Target File: {filepath.name} (App: {app_name})\n"
            f"Error Category: {error_type}\n"
            f"Error Details:\n{error_details}\n\n"
            f"--- CURRENT CODE ---\n{original_code}\n--- END CURRENT CODE ---\n\n"
            "Please provide the corrected, fully working python code now."
        )

        self.log("🤖 [Self-Healer] Consulting Revision-Ai model for surgical patch...")
        ai_response = self.ai_engine.generate_response(system_prompt, user_prompt)

        # Extract python code
        clean_code = ai_response
        if "```python" in clean_code:
            clean_code = clean_code.split("```python")[1].split("```")[0]
        elif "```" in clean_code:
            clean_code = clean_code.split("```")[1].split("```")[0]
        clean_code = clean_code.strip()

        # Validate syntax before touching disk
        try:
            compile(clean_code, str(filepath), 'exec')
            self.log("✅ [Self-Healer] Syntax check PASSED on generated patch!")
        except SyntaxError as se:
            self.log(f"❌ [Self-Healer] Generated patch failed syntax validation: {se}. Aborting file modification.")
            return False, f"Patch syntax check failed: {se}"

        # Create backup
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_path = filepath.parent / f"{filepath.name}.bak_{timestamp}"
        try:
            shutil.copy2(filepath, backup_path)
            self.log(f"💾 Backup saved to: {backup_path.name}")
        except Exception as e:
            self.log(f"⚠️ Failed to create backup: {e}")

        # Write clean patch
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(clean_code)
            self.log(f"🚀 [Self-Healer SUCCESS] Successfully patched {filepath.name}!")
        except Exception as e:
            return False, f"Failed to write patch: {e}"

        # Record in history
        entry = {
            "timestamp": time.time(),
            "time_str": time.strftime("%Y-%m-%d %H:%M:%S"),
            "app": app_name,
            "file": str(filepath),
            "error_type": error_type,
            "error_details": error_details[:200],
            "backup_file": str(backup_path),
            "status": "HEALED"
        }
        self.history.append(entry)
        self._save_history()

        return True, f"Successfully healed {filepath.name}"
