err-poll
========

*This is a voting and poll plugin for [errbot](https://errbot.io/).*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-poll`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-poll.git
```

Errbot will automatically discover the plugin via the `errbot.plugins` entry point.


Usage
-----

Execute `!help Poll` to get an overview of available commands.

### Examples

```text
!poll new Where should we eat?
!poll option Pizza
!poll option Sushi
!poll
!vote 1
!poll end
!poll list
!poll start Where should we eat?
!poll remove Where should we eat?
```


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
