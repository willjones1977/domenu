"""CLI entry point for DocQA."""

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from docqa import __version__
from docqa.config import load_config, ConfigError
from docqa.agent import create_agent


app = typer.Typer(
    name="docqa",
    help="Ask questions about documents in a directory using AI.",
    add_completion=False,
)
console = Console()


def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        console.print(f"DocQA version {__version__}")
        raise typer.Exit()


@app.command()
def main(
    query: Optional[str] = typer.Argument(
        None,
        help="Question to ask about the documents",
    ),
    directory: Path = typer.Option(
        ".",
        "--dir",
        "-d",
        help="Directory containing documents to analyze",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
    model: Optional[str] = typer.Option(
        None,
        "--model",
        "-m",
        help="AI model to use (e.g., claude-sonnet-4-20250514, gpt-4o, ollama/llama3)",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output file path for generated reports",
    ),
    interactive: bool = typer.Option(
        False,
        "--interactive",
        "-i",
        help="Enter interactive mode for follow-up questions",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed logging",
    ),
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to configuration file",
    ),
    version: bool = typer.Option(
        False,
        "--version",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
) -> None:
    """Ask questions about documents using AI.

    DocQA analyzes files in a directory and uses AI to answer your questions
    about the content. It can also generate reports and spreadsheets.

    Examples:

        # Ask a simple question
        docqa "What are the main topics in these documents?"

        # Specify a directory
        docqa --dir ./reports "Summarize the Q3 results"

        # Use a specific model
        docqa --model gpt-4o "List all action items"

        # Generate a report
        docqa "Create a summary report" --output summary.md

        # Interactive mode
        docqa --interactive
    """
    # Load configuration
    try:
        config = load_config(config_path)
    except ConfigError as e:
        console.print(f"[red]Configuration error: {e}[/red]")
        raise typer.Exit(1)

    # Validate inputs
    if not interactive and not query:
        console.print("[red]Error: Please provide a query or use --interactive mode[/red]")
        console.print("\nUsage: docqa [OPTIONS] QUERY")
        console.print("\nExamples:")
        console.print('  docqa "What are the key points in these documents?"')
        console.print("  docqa --interactive")
        console.print("\nRun 'docqa --help' for more information.")
        raise typer.Exit(1)

    # Show directory being analyzed
    console.print(f"[dim]Analyzing directory: {directory}[/dim]")

    # Create agent
    try:
        agent = create_agent(
            config=config,
            model_name=model,
            directory=str(directory),
            verbose=verbose,
            console=console,
        )
    except ValueError as e:
        console.print(f"[red]Error creating agent: {e}[/red]")
        raise typer.Exit(1)

    if interactive:
        # Run interactive mode
        _run_interactive(agent, directory)
    else:
        # Run single query
        _run_query(agent, query, output)  # type: ignore


def _run_query(agent, query: str, output: Optional[Path]) -> None:
    """Run a single query and display the result."""
    # If output is specified, include it in the query
    if output:
        output_instruction = f"\n\nPlease save your response to a file named '{output.name}'."
        if output.suffix.lower() == ".md":
            output_instruction += " Use the write_markdown tool."
        elif output.suffix.lower() == ".xlsx":
            output_instruction += " Use the write_spreadsheet tool with appropriate structured data."
        query = query + output_instruction

    # Run the agent
    try:
        response = agent.run(query)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)

    # Display response
    console.print()
    console.print(Panel(Markdown(response), title="Response", border_style="green"))


def _run_interactive(agent, directory: Path) -> None:
    """Run the agent in interactive mode."""
    console.print(
        Panel(
            f"[bold]DocQA Interactive Mode[/bold]\n\n"
            f"Directory: {directory}\n"
            f"Model: {agent.model.model_name}\n\n"
            "Type your questions and press Enter.\n"
            "Type 'exit', 'quit', or 'q' to leave.",
            border_style="blue",
        )
    )

    # Keep conversation history for interactive mode
    from docqa.models.base import Message
    from rich.progress import Progress, SpinnerColumn, TextColumn

    SYSTEM_PROMPT = """You are DocQA, an intelligent document assistant that helps users understand and analyze files in a directory.

Your capabilities:
1. List and explore directory contents
2. Read and analyze various file formats (text, PDF, Word, Excel, CSV)
3. Search for files by name or content
4. Create Markdown reports summarizing your findings
5. Create Excel spreadsheets with structured data

When answering questions:
- First explore the directory to understand what files are available
- Read relevant files to gather information
- Provide clear, accurate answers based on the file contents
- If asked to create a report or spreadsheet, use the appropriate tool
- Always cite which files your information comes from

Be thorough but efficient - read files that are likely relevant to the user's question.
If you cannot find the information requested, say so clearly."""

    messages = [Message(role="system", content=SYSTEM_PROMPT)]
    tools = agent.tool_registry.get_tool_definitions()

    while True:
        try:
            console.print()
            query = console.input("[bold blue]docqa>[/bold blue] ")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye![/dim]")
            break

        query = query.strip()

        if not query:
            continue

        if query.lower() in ("exit", "quit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break

        # Add user message
        messages.append(Message(role="user", content=query))

        # Run agent loop
        iteration = 0
        finished = False

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task("Thinking...", total=None)

            while not finished and iteration < agent.max_iterations:
                iteration += 1
                progress.update(task, description=f"Thinking... (step {iteration})")

                try:
                    response = agent.model.chat(messages, tools=tools)
                except Exception as e:
                    console.print(f"[red]Error: {e}[/red]")
                    # Remove the user message on error
                    messages.pop()
                    break

                if response.has_tool_calls:
                    messages.append(
                        Message(
                            role="assistant",
                            content=response.content,
                            tool_calls=response.tool_calls,
                        )
                    )

                    for tool_call in response.tool_calls:
                        progress.update(task, description=f"Running {tool_call.name}...")

                        result = agent.tool_registry.execute(
                            tool_call.name,
                            tool_call.arguments,
                        )

                        messages.append(
                            Message(
                                role="tool",
                                content=result,
                                tool_call_id=tool_call.id,
                                name=tool_call.name,
                            )
                        )
                else:
                    finished = True
                    final_response = response.content or ""
                    messages.append(Message(role="assistant", content=final_response))

                    # Display response
                    console.print()
                    console.print(Markdown(final_response))


if __name__ == "__main__":
    app()
