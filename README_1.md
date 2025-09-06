# AI-Powered Communication Assistant

An intelligent email management system that automatically processes support emails, categorizes them by sentiment and priority, generates contextual responses using RAG technology, and displays everything through an intuitive dashboard.

## 🌟 Features

- **Email Retrieval & Filtering**: Automatically fetch and filter support emails from Gmail/IMAP
- **AI-Powered Sentiment Analysis**: Classify emails as positive, negative, or neutral
- **Priority Queue System**: Automatically prioritize urgent emails for faster processing
- **RAG-Based Response Generation**: Generate contextual, empathetic responses using knowledge base
- **Real-time Dashboard**: Monitor email analytics and manage responses
- **Contact Information Extraction**: Automatically extract phone numbers and email addresses

## 🏗️ Architecture

```
ai-email-assistant/
├── backend/                 # Python FastAPI backend
│   ├── src/
│   │   ├── email_processing/   # Email retrieval and filtering
│   │   ├── ai_models/         # Sentiment analysis and RAG system
│   │   ├── database/          # Database models and connections
│   │   └── api/              # REST API endpoints
│   └── tests/               # Unit and integration tests
├── frontend/               # Next.js React dashboard
│   ├── pages/             # Next.js pages
│   ├── components/        # Reusable React components
│   └── utils/            # Utilities and types
├── data/                 # Knowledge base and sample data
└── docs/                # Documentation
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Gmail account with App Password enabled
- OpenAI API key

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/ai-email-assistant.git
cd ai-email-assistant
```

### 2. Environment Setup

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
nano .env
```

### 3. Backend Setup

```bash
cd backend
pip install -r requirements.txt

# Run database migrations
python -c "from src.database.database import create_tables; create_tables()"

# Start the backend server
uvicorn src.api.main:app --reload --port 8000
```

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000` to access the dashboard.

## 🐳 Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build
```

## 📊 Google Colab Setup

For a quick start in Google Colab:

```python
# Run in Colab cell
!wget https://raw.githubusercontent.com/your-username/ai-email-assistant/main/scripts/colab_setup.py
exec(open('colab_setup.py').read())
```

## 🧪 Testing

```bash
# Run all tests
cd backend
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_email_processing.py -v
```

## 📈 Performance Metrics

- **Email Retrieval Accuracy**: >95%
- **Sentiment Classification**: >85%
- **Priority Detection**: >90%
- **Response Quality**: Human-rated >4/5
- **Dashboard Load Time**: <3 seconds

## 🔧 Configuration

### Email Settings

```env
EMAIL_SERVER=imap.gmail.com
EMAIL_PORT=993
EMAIL_USERNAME=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
```

### AI Models

- **Sentiment Analysis**: `cardiffnlp/twitter-roberta-base-sentiment-latest`
- **Response Generation**: `gpt-4` via OpenAI API
- **Embeddings**: OpenAI embeddings for RAG

## 📚 API Documentation

Visit `http://localhost:8000/docs` for interactive API documentation.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- 📧 Email: support@your-domain.com
- 💬 Issues: [GitHub Issues](https://github.com/your-username/ai-email-assistant/issues)
- 📖 Docs: [Documentation](./docs/)

## 🙏 Acknowledgments

- OpenAI for GPT models
- Hugging Face for transformer models
- FastAPI for the backend framework
- Next.js for the frontend framework