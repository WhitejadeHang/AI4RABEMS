from setuptools import setup, find_packages

setup(
    name="ai4rabems",
    version="0.1.0",
    description="AI for Research: Agent-Based Electric Market Simulation & Equilibrium Deduction",
    author="WhitejadeHang",
    author_email="hangzhan@example.com",
    url="https://github.com/WhitejadeHang/AI4RABEMS",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "highspy>=1.7.0",
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "matplotlib>=3.7.0",
        "requests>=2.28.0",
        "scipy>=1.10.0",
        "pydantic>=2.0.0",
    ],
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Scientific/Engineering :: Energy",
    ],
)
