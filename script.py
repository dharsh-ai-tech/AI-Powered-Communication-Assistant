import os

# Create the complete project structure
project_structure = {
    "README.md": "",
    "requirements.txt": "",
    ".env.example": "",
    ".gitignore": "",
    "docker-compose.yml": "",
    "Dockerfile": "",
    "backend/": {
        "src/": {
            "__init__.py": "",
            "email_processing/": {
                "__init__.py": "",
                "gmail_client.py": "",
                "email_filter.py": "",
                "priority_queue.py": ""
            },
            "ai_models/": {
                "__init__.py": "",
                "sentiment_analyzer.py": "",
                "rag_system.py": ""
            },
            "database/": {
                "__init__.py": "",
                "models.py": "",
                "database.py": ""
            },
            "api/": {
                "__init__.py": "",
                "main.py": "",
                "routes.py": ""
            },
            "main.py": ""
        },
        "tests/": {
            "__init__.py": "",
            "test_email_processing.py": "",
            "test_ai_models.py": "",
            "test_api.py": ""
        },
        "requirements.txt": ""
    },
    "frontend/": {
        "package.json": "",
        "next.config.js": "",
        "tsconfig.json": "",
        "pages/": {
            "_app.tsx": "",
            "index.tsx": "",
            "dashboard.tsx": ""
        },
        "components/": {
            "EmailTable.tsx": "",
            "StatCards.tsx": "",
            "Charts.tsx": "",
            "ResponseDialog.tsx": ""
        },
        "styles/": {
            "globals.css": "",
            "Dashboard.module.css": ""
        },
        "utils/": {
            "api.ts": "",
            "types.ts": ""
        }
    },
    "data/": {
        "knowledge_base/": {
            "faq.txt": "",
            "troubleshooting.txt": "",
            "product_info.txt": ""
        },
        "email_samples/": {
            "sample_emails.json": ""
        }
    },
    "docs/": {
        "ARCHITECTURE.md": "",
        "API_DOCUMENTATION.md": "",
        "DEPLOYMENT.md": "",
        "COLAB_SETUP.md": ""
    },
    "scripts/": {
        "setup.sh": "",
        "colab_setup.py": "",
        "run_tests.sh": ""
    }
}

def create_structure(base_path, structure):
    for name, content in structure.items():
        path = os.path.join(base_path, name)
        if isinstance(content, dict):
            os.makedirs(path, exist_ok=True)
            create_structure(path, content)
        else:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as f:
                f.write("")  # Create empty file

# Create the project structure
create_structure("ai-email-assistant", project_structure)
print("Project structure created successfully!")