.PHONY: test install lint clean demo

test:
	python3 -m pytest tests/ -v

install:
	pip install -e .

lint:
	python3 -m py_compile git_done/*.py

clean:
	rm -rf build/ dist/ *.egg-info .pytest_cache __pycache__ .mypy_cache

demo:
	./git-done . --today --stats
