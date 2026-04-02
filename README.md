# promptctl

A CLI tool for managing and versioning prompts. Store, search, compare, and track prompt iterations locally with JSON storage.

## Features

- **Add / Get / Delete** — CRUD for prompt entries
- **List** — filter by tag, search by keyword, output as text or JSON
- **Rename** — change display name without affecting other fields
- **Update** — modify body with automatic version incrementing
- **Diff** — unified diff between any two prompts, with version labels
- **Export** — write prompt body to file or stdout
- **File input** — load body from file via `--file`

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Add a prompt
python main.py add --name "summarizer" --body "Summarize the following text..."

# Add from file
python main.py add --name "reviewer" --file prompt.txt --tag code --tag review

# List all
python main.py list
python main.py list --format json
python main.py list --search "summarize" --tag code

# Get by ID
python main.py get --id 1
python main.py get --id 1 --body-only

# Update body (version auto-increments)
python main.py update --id 1 --body "New body text"

# Rename
python main.py rename --id 1 --name "new-name"

# Compare two prompts
python main.py diff --id1 1 --id2 2

# Export
python main.py export --id 1 --output prompt.txt

# Delete
python main.py delete --id 1

# Version info
python main.py version
```

## Data Storage

Prompts are stored in `prompts.json` (local, gitignored). Override the path with:

```bash
export PROMPTCTL_DATA_PATH=/path/to/data.json
```

## Tests

```bash
pytest tests/ -v
```

## Project Structure

```
main.py          # CLI entry point (Click)
storage.py       # Storage abstraction + JSON backend
formatting.py    # Output formatting and input validation
constants.py     # Global constants
tests/           # Test suite
```
