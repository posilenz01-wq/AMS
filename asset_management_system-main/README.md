# Asset Management System

A comprehensive solution for tracking, managing, and optimizing organizational assets throughout their lifecycle.

## Project Overview

The Asset Management System provides organizations with tools to efficiently manage their physical and digital assets, reduce costs, improve efficiency, and make better-informed decisions about their assets.

## Documentation

This project includes comprehensive documentation built with MkDocs and the Material theme. The documentation covers:

- Project Vision
- Requirements (Functional and Non-functional)
- Design (Architecture and UI/UX)
- Code Documentation (Frontend and Backend)

### Documentation Structure

```
docs/
├── index.md                  # Home page
├── vision/                   # Project vision documentation
│   └── index.md
├── requirements/             # Requirements documentation
│   ├── index.md
│   └── functional.md
├── design/                   # Design documentation
│   ├── architecture.md
│   └── ui-ux.md
└── code/                     # Code documentation
    ├── index.md
    ├── frontend/
    │   └── index.md
    └── backend/
        └── index.md
```

## Getting Started

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/asset-management-system.git
   cd asset-management-system
   ```

2. Create a virtual environment:
   ```
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On Windows:
     ```
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```
     source venv/bin/activate
     ```

4. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```

### Running the Documentation Site

To serve the documentation site locally:

```
mkdocs serve
```

This will start a local server at http://127.0.0.1:8000/ where you can view the documentation.

### Building the Documentation

To build the static site:

```
mkdocs build
```

This will create a `site` directory with the built documentation.

## Contributing

Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- MkDocs for the documentation framework
- Material for MkDocs for the theme

[![Open in Coder](https://vrhiet71vesrq.pit-1.try.coder.app/open-in-coder.svg)](https://vrhiet71vesrq.pit-1.try.coder.app/templates/neurcode-clone/workspace?param.git_repo=https://github.com/NeuralRaysAI/asset_management_system)