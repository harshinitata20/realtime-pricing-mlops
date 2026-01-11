from setuptools import setup, find_packages

setup(
    name="pricesurge-x",
    version="1.0.0",
    description="Production-grade real-time dynamic pricing system for Indian market",
    author="PriceSurge-X Team",
    author_email="team@pricesurge-x.ai",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=[
        # Dependencies already installed, keeping minimal list
    ],
    extras_require={
        "dev": [
            "black==23.12.1",
            "flake8==7.0.0",
            "mypy==1.7.1",
            "isort==5.13.2",
            "pre-commit==3.6.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "pricesurge-ingest=src.pipelines.ingestion:main",
            "pricesurge-train=src.pipelines.training:main",
            "pricesurge-serve=src.api.main:run",
            "pricesurge-dashboard=streamlit_app.app:main",
        ]
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
