# MSP Backend

FastAPI backend with PostgreSQL database.

## Quick Start with Gitpod

[![Open in Gitpod](https://gitpod.io/button/open-in-gitpod.svg)](https://gitpod.io/#https://github.com/Anu277/msp)

## Local Development

1. Copy environment file:
   ```bash
   cp env/.env.example env/.env
   ```

2. Update the `.env` file with your credentials

3. Run with Docker:
   ```bash
   docker-compose up --build
   ```

4. Access the API at `http://localhost:8000`

## API Documentation

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`