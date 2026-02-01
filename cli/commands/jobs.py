"""
PURPOSE: CLI command to manage and list agent jobs.
CONTEXT: Valis CLI Layer / Commands.
COMPONENTS: JobsCommand.
PHASE: Phase 6 (Task Management)
"""
import argparse
from python_engine.cli.registry import register_command
from python_engine.core.job_manager import JobManager
from rich.table import Table
from rich.console import Console

class JobsCommand:
    """Command to manage and list agent jobs."""
    help = "Monitor and manage agent jobs, including listing active sessions and cleaning up crashed processes."
    
    @staticmethod
    def register_arguments(parser: argparse.ArgumentParser) -> None:
        """Registers arguments for the jobs command."""
        subparsers = parser.add_subparsers(dest="subcommand", help="Jobs subcommands")
        
        list_parser = subparsers.add_parser("list", help="List all jobs")
        list_parser.add_argument("--active", action="store_true", help="Only show running/pending jobs")
        
        cleanup_parser = subparsers.add_parser("cleanup", help="Identify and mark crashed jobs")

    @staticmethod
    def run(args: argparse.Namespace) -> None:
        """Executes the jobs command logic."""
        jm = JobManager()
        console = Console()

        if args.subcommand == "list":
            status_filter = "RUNNING" if args.active else None
            jobs = jm.get_jobs(status=status_filter)
            
            if not jobs:
                print("No jobs found.")
                return

            table = Table(title="Agent Jobs")
            table.add_column("Session ID", style="cyan")
            table.add_column("PID", style="magenta")
            table.add_column("Status", style="bold")
            table.add_column("Start Time", style="green")
            table.add_column("Prompt", style="white", no_wrap=True)

            for job in jobs:
                status_style = "green" if job['status'] == "COMPLETED" else "yellow"
                if job['status'] in ["FAILED", "CRASHED"]:
                    status_style = "red"
                
                table.add_row(
                    job['session_id'],
                    str(job['pid']),
                    f"[{status_style}]{job['status']}[/]",
                    job['start_time'][:19],
                    job['prompt'][:50] + "..." if len(job['prompt']) > 50 else job['prompt']
                )
            
            console.print(table)

        elif args.subcommand == "cleanup":
            print("Scanning for crashed jobs...")
            jm.cleanup_crashed_jobs()
            print("Cleanup complete.")
        else:
            print("Invalid subcommand. Use 'list' or 'cleanup'.")

# Register the command
register_command("jobs", JobsCommand)
