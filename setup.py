"""
Setup Script for Network Traffic Prediction
سكربت إعداد المشروع
"""
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="network-traffic-prediction",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Network Traffic Prediction and Management using LSTM in SDN Environment",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/network-traffic-prediction",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: System :: Networking",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=4.0",
            "black>=23.0",
            "flake8>=6.0",
            "mypy>=1.0",
        ],
        "docs": [
            "sphinx>=6.0",
            "sphinx-rtd-theme>=1.2",
        ],
    },
    entry_points={
        "console_scripts": [
            "network-prediction-train=train_lstm:main",
            "network-prediction-server=app:main",
            "network-prediction-simulate=mininet_simulation:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": ["*.html", "*.css", "*.js", "*.json", "*.yaml", "*.yml"],
    },
)
