# DocQA

A command-line tool for asking questions about documents using AI.

DocQA enables users to ask natural language questions about files in a directory and receive intelligent, contextual answers. It can also generate reports and spreadsheets based on the analyzed content.

## Features

- **Natural Language Q&A**: Ask questions about your documents in plain English
- **Multi-format Support**: Analyze text, Markdown, PDF, Word (.docx), Excel (.xlsx, .xls), CSV, and more
- **Model Flexibility**: Switch between AI providers (Anthropic Claude, OpenAI, Ollama) without code changes
- **Report Generation**: Create Markdown reports summarizing your analysis
- **Spreadsheet Output**: Generate Excel files with structured data
- **Interactive Mode**: Have follow-up conversations about your documents

## Installation

### From Source

```bash
# Clone the repository
git clone https://github.com/willjones1977/domenu.git
cd domenu

# Install in development mode
pip install -e ".[dev]"
```

### Requirements

- Python 3.10 or higher
- An API key for your chosen AI provider (Anthropic, OpenAI) or a local Ollama installation

## Quick Start

1. **Set your API key** (for cloud providers):

```bash
# For Anthropic Claude
export ANTHROPIC_API_KEY="your-api-key"

# For OpenAI
export OPENAI_API_KEY="your-api-key"
```

2. **Ask a question about files in the current directory**:

```bash
docqa "What are the main topics in these documents?"
```

3. **Specify a directory**:

```bash
docqa --dir ./reports "Summarize the Q3 results"
```

## Usage

### Basic Query

```bash
docqa "What are the key points in these documents?"
```

### Specify Directory

```bash
docqa --dir ./reports "Summarize Q3 performance"
```

### Select Model

```bash
# Use OpenAI
docqa --model gpt-4o "What's in these files?"

# Use Ollama (local)
docqa --model ollama/llama3 "Summarize the documents"
```

### Generate Output Files

```bash
# Generate a Markdown report
docqa --dir ./data "Create a summary" --output summary.md

# Generate a spreadsheet
docqa "List all action items with dates" --output actions.xlsx
```

### Interactive Mode

```bash
docqa --interactive
```

In interactive mode, you can have follow-up conversations:

```
docqa> What's this project about?
This appears to be documentation for a payment processing system...

docqa> What authentication methods are supported?
According to auth-spec.md, the system supports OAuth 2.0 and API keys...

docqa> exit
```

### CLI Options

| Flag | Short | Description | Default |
|------|-------|-------------|---------|
| `--dir` | `-d` | Target directory to analyze | Current directory |
| `--model` | `-m` | AI model to use | `claude-sonnet-4-20250514` |
| `--output` | `-o` | Output file path | None (stdout only) |
| `--interactive` | `-i` | Enter interactive mode | False |
| `--verbose` | `-v` | Show detailed logging | False |
| `--config` | `-c` | Path to config file | `~/.config/docqa/config.yaml` |
| `--version` | | Show version | |
| `--help` | | Show help | |

## Configuration

Create a configuration file at `~/.config/docqa/config.yaml`:

```yaml
default_model: claude-sonnet-4-20250514

models:
  claude-sonnet-4-20250514:
    provider: anthropic
  gpt-4o:
    provider: openai
  llama3:
    provider: ollama
    base_url: http://localhost:11434

output_dir: ./docqa-outputs

max_file_size_kb: 1000

excluded_patterns:
  - "*.pyc"
  - "__pycache__"
  - ".git"
  - "node_modules"
```

## Supported File Types

| Type | Extensions |
|------|------------|
| Text | `.txt`, `.md`, `.json`, `.yaml`, `.yml`, `.csv`, `.log` |
| Code | `.py`, `.js`, `.ts`, `.java`, `.go`, `.rs`, `.rb`, and more |
| PDF | `.pdf` |
| Word | `.docx`, `.doc` |
| Excel | `.xlsx`, `.xls`, `.xlsm` |

## Examples

### Analyze Meeting Notes

```bash
docqa --dir ./meeting-notes "What action items came out of the March meetings?"
```

### Compare Documents

```bash
docqa --dir ./quarterly-reports "Compare revenue trends across all quarters" --output revenue-analysis.md
```

### Extract Structured Data

```bash
docqa "Create a spreadsheet with all contacts mentioned in these documents" --output contacts.xlsx
```

## Development

### Running Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run with coverage
pytest --cov=docqa
```

### Project Structure

```
docqa/
├── pyproject.toml
├── README.md
├── src/
│   └── docqa/
│       ├── __init__.py
│       ├── cli.py                # Entry point
│       ├── agent.py              # Agent loop logic
│       ├── config.py             # Configuration handling
│       ├── models/
│       │   ├── base.py           # Abstract model interface
│       │   ├── anthropic.py
│       │   ├── openai.py
│       │   └── ollama.py
│       ├── tools/
│       │   ├── registry.py       # Tool registration
│       │   ├── filesystem.py     # File operations
│       │   └── outputs.py        # Report/spreadsheet generation
│       └── parsers/
│           ├── base.py
│           ├── text.py
│           ├── pdf.py
│           ├── docx.py
│           └── xlsx.py
└── tests/
    ├── test_agent.py
    ├── test_config.py
    ├── test_parsers.py
    └── test_tools.py
```

## License

MIT License
