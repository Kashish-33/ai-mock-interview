# AI Voice Mock Interview

## Local backend setup

1. Copy the repository-root `.env.example` to `.env` and set `GROQ_API_KEY`.
   The key is read by the backend only. `GROQ_MODEL` defaults to
   `openai/gpt-oss-20b`; set it in `.env` to select another Groq chat model.
   The same Groq settings are documented in `backend/.env.example`.
2. From the repository root, install dependencies and migrate the database:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
   Set-Location backend
   ..\.venv\Scripts\python.exe -m alembic upgrade head
   ```

3. Start the backend from `backend`:

   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

4. In another terminal, start the frontend:

   ```powershell
   Set-Location frontend
   npm install
   npm run dev
   ```

Completed interviews with at least one answer can generate a performance report.
Groq failures leave the completed interview and submitted answers unchanged, and
the report can be retried after correcting the key, model, or provider availability.
