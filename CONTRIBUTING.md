# Contributing to PromptBench

Thank you for your interest in contributing to PromptBench! 🎉

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/PromptBench.git`
3. Install dependencies: `pip install -e ".[dev]"`
4. Run tests: `pytest tests/ -v`

## Development Guidelines

### Code Style

- Follow PEP 8
- Use type hints where possible
- Add docstrings to public functions and classes
- Keep functions focused and small

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add custom evaluator plugin system
fix: handle API timeout gracefully
docs: update README with new examples
test: add unit tests for pattern evaluator
refactor: simplify provider factory logic
chore: update dependencies
```

### Pull Request Process

1. Create a feature branch from `main`
2. Make your changes with clear commit messages
3. Ensure all tests pass: `pytest tests/ -v`
4. Update documentation if needed
5. Submit your PR with a clear description

## Reporting Issues

When reporting issues, please include:

- **Python version**: `python --version`
- **OS**: Operating system and version
- **Steps to reproduce**: Minimal reproduction steps
- **Expected behavior**: What you expected to happen
- **Actual behavior**: What actually happened
- **Error output**: Full error traceback if applicable

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
