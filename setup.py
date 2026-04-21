from setuptools import setup, find_packages

setup(
    name="git-done",
    version="0.1.0",
    description="Generate standup summaries from recent git activity across repos",
    author="Your Name",
    packages=find_packages(),
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "git-done=git_done.cli:main",
            "sweet-cost=git_done.cost:main",
        ],
    },
)
