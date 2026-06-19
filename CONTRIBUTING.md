# Contributing to anchor

Thank you for your interest in contributing!

## Development Setup

```bash
git clone https://github.com/nousresearch/anchor.git
cd anchor
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest tests/ -v
```

## Code Style

- Follow PEP 8
- Use type hints
- Add docstrings to public functions
- Keep functions focused and small

## Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Reporting Issues

Please use GitHub Issues to report bugs or request features. Include:
- A clear description
- Steps to reproduce (for bugs)
- Expected vs actual behavior
- Python version and OS
