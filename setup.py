from setuptools import setup, find_packages

setup(
    name="Demo",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "numpy",
        "pandas",
        "lxml",
        "pypowsybl",
        "pypowsybl_rte"
    ],
    extras_require={
        "test": ["pytest"]
    },
    entry_points={
        "console_scripts": [
            "demo=demo.main:demo",
        ],
    },
    python_requires=">=3.10",
)
