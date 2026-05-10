# cli.py
import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.live import Live
from rich.prompt import Prompt
import sys
from pathlib import Path

# Add scripts directory to path so we can import our YoctoRAG class
sys.path.append(str(Path(__file__).parent / "scripts"))
from test_rag import YoctoRAG

# Initialize Typer app and Rich console
app = typer.Typer(help="YoctoGPT CLI - Your Embedded Linux Assistant")
console = Console()

# Global instance for lazy loading
rag_instance = None

def get_rag():
    """Lazy load the RAG pipeline so the CLI starts up instantly"""
    global rag_instance
    if rag_instance is None:
        console.print("[yellow]Waking up YoctoGPT (Loading Database & Models)...[/yellow]")
        rag_instance = YoctoRAG()
    return rag_instance

@app.callback(invoke_without_command=True)
def interactive_menu(ctx: typer.Context):
    """Launch the interactive YoctoGPT Terminal"""
    # If the user typed a specific command (like `yoctogpt ask`), skip the menu
    if ctx.invoked_subcommand is not None:
        return

    ascii_art = r"""[bold cyan]
 __  __         __      ____  ____  ______
 \ \/ /__  ____/ /_____/ __ \/ __ \/_  __/
  \  / __ \/ __  / ___/ / / / /_/ / / /   
  / / /_/ / /_/ / /__/ /_/ / ____/ / /    
 /_/\____/\__,_/\___/\____/_/     /_/     
[/bold cyan][bold white]Embedded Linux Assistant v1.0[/bold white]\n"""
    
    console.print(ascii_art)
    
    # Show the Menu
    console.print("[1] Start a New Chat")
    console.print("[2] Load Existing Chat")
    console.print("[3] Exit")
    
    choice = Prompt.ask("\nSelect an option", choices=["1", "2", "3"])
    
    if choice == "3":
        console.print("Goodbye!")
        return

    console.print("\n[yellow]Waking up YoctoGPT (Loading Database & Models)...[/yellow]")
    rag = get_rag()
    session_id = None

    if choice == "2":
        sessions = rag.get_sessions()
        if not sessions:
            console.print("[red]No existing chats found. Starting a new one.[/red]")
            session_id = rag.create_session("Interactive Chat")
        else:
            console.print("\n[bold]Previous Chat Sessions:[/bold]")
            valid_ids = []
            for s in sessions:
                console.print(f"  [[cyan]{s[0]}[/cyan]] {s[1]} [dim]({s[2]})[/dim]")
                valid_ids.append(str(s[0]))
            
            selected = Prompt.ask("Enter Chat ID to load", choices=valid_ids)
            session_id = int(selected)
            console.print(f"\n[green]Loading Chat {session_id}...[/green]")
    else:
        # Prompt for a title for the new chat
        chat_title = Prompt.ask("Enter a short title for this chat (e.g., 'systemd debugging')")
        session_id = rag.create_session(chat_title)

    # ---------------------------------------------------------
    # The Interactive Chat Loop
    # ---------------------------------------------------------
    console.print(f"\n[bold green]Chat Session Started! Type 'exit' to quit.[/bold green]")
    console.print("─────────────────────────────────────────────────────────────────")
    
    while True:
        query = Prompt.ask("\n[bold blue]You[/bold blue]")
        if query.lower() in ['exit', 'quit', 'q']:
            console.print("[yellow]Saving session and exiting... Goodbye![/yellow]")
            break
            
        # 1. Retrieve and Generate
        docs = rag.retrieve(query)
        answer_stream, _ = rag.generate(query, docs, session_id)
        
        # 2. Print Sources
        console.print("\n[dim]Sources:[/dim]", end=" ")
        for i, doc in enumerate(docs, 1):
            source_type = doc['metadata'].get('source_type', 'Unknown')
            console.print(f"[[cyan]{i}[/cyan]] {source_type} ", end="")
            
        # 3. Stream Answer
        console.print("\n\n[bold green]YoctoGPT:[/bold green] ", end="")
        for chunk in answer_stream:
            print(chunk, end="", flush=True)
        print("\n")
        console.print("[dim]─────────────────────────────────────────────────────────────────[/dim]")

@app.command()
def ask(query: str = typer.Argument(..., help="Your Yocto question")):
    """Ask YoctoGPT a question and generate an AI response."""
    console.print(f"\n[bold blue]Question:[/bold blue] {query}\n")
    
    rag = get_rag()
    
    # 1. Retrieve relevant documents
    docs = rag.retrieve(query)
    
    # 2. Show the user what sources we found
    console.print("[bold]Retrieved Sources:[/bold]")
    for i, doc in enumerate(docs, 1):
        source_type = doc['metadata'].get('source_type', 'Unknown')
        source_url = doc['metadata'].get('source_url', 'Local Data')
        preview = doc['content'][:75].replace('\n', ' ').strip()
        console.print(f"  [[cyan]{i}[/cyan]] [bold]{source_type}[/bold]: {preview}...")
    console.print()
    
    # 3. Generate the response
    answer_stream, _ = rag.generate(query, docs)
    
    # 4. Stream the response directly to the terminal (Typewriter style)
    console.print("[bold green]YoctoGPT Answer:[/bold green]")
    console.print("[green]─────────────────────────────────────────────────────────────────[/green]")
    
    for chunk in answer_stream:
        # Use standard print with flush=True to instantly output each word
        print(chunk, end="", flush=True)
        
    print("\n") # Add a final newline when the stream finishes
    console.print("[green]─────────────────────────────────────────────────────────────────[/green]")

@app.command()
def stats():
    """Show database statistics."""
    import chromadb
    db_path = "data/vectordb"
    client = chromadb.PersistentClient(path=db_path)
    
    try:
        collection = client.get_collection("yocto_knowledge")
        count = collection.count()
        console.print("\n[bold]YoctoGPT Database Statistics[/bold]")
        console.print(f"Total documents loaded: [green]{count}[/green]\n")
    except Exception:
        console.print("[red]Database not found. Please run scripts/build_vectordb.py first.[/red]")

if __name__ == "__main__":
    app()