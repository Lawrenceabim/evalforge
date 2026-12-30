# Test DocuMind with EvalForge

[DocuMind](https://github.com/Lawrenceabim/documind) answers questions from uploaded documents. EvalForge can ask it a whole dataset of questions and score the answers, so you can change something in DocuMind, run again, and compare the two runs.

The two stay separate apps. EvalForge uses DocuMind's public API with an API key, like any other program. It costs nothing: DocuMind's model runs on your computer, and the `contains` and `exact_match` scorers are plain code.

## Start both on one computer

You need Docker, and DocuMind running at http://localhost:3000 with a language model that is ready. The commands are for PowerShell on Windows.

**1. Let DocuMind accept requests from EvalForge.** Django only answers to host names it knows. From inside EvalForge's container, your computer is called `host.docker.internal`.

```powershell
cd $HOME\documind
(Get-Content .env) -replace '^DJANGO_ALLOWED_HOSTS=.*', 'DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,host.docker.internal' | Set-Content .env
docker compose up -d
```

**2. Start EvalForge.**

```powershell
cd $HOME
git clone https://github.com/Lawrenceabim/evalforge
cd evalforge
docker compose --profile app up -d --build
```

Open http://localhost:5173 and create an account. It exists only on your computer.

**3. Connect them.**

1. In DocuMind, open **API keys and usage** and create a key with **Read** access for one knowledge base.
2. In EvalForge, open **API keys** and save it under **DocuMind**.

**4. Run the sample questions.**

1. In DocuMind, upload the four files from its `backend/tests/data` folder to a knowledge base.
2. In EvalForge, create a dataset and upload `examples/datasets/documind-sample-company.jsonl`. It has 11 questions with an answer in those files and 4 without.
3. Click **Start run**, pick `documind`, and paste the address of the knowledge base from your browser, such as `http://localhost:3000/…/…/ask`.

Stop EvalForge with `docker compose --profile app down`. Your data is kept.

## Write your own questions

One question per line. A list means that any one of the answers is enough:

```json
{"input": {"question": "How long is my notice period?"}, "expected": ["four weeks", "4 weeks"]}
{"input": {"question": "Who founded the company?"}, "expected": "I don't know"}
```

- **Use `contains`.** DocuMind answers in sentences, so `exact_match` fails nearly always. `contains` looks for a whole word or phrase. It cannot tell that "not 28 days" is wrong, so read the answers too.
- **"I don't know" can be the right answer.** Every reply without an answer from DocuMind starts with those words. Questions that the documents don't answer show whether DocuMind makes things up.
- **Citation marks are removed** before scoring. Otherwise the mark `[1]` would make an expected answer of `1` pass.
- `llm_judge` is not available, because DocuMind can't act as a judge.
- **Tokens and cost show as unknown.** DocuMind doesn't report how many tokens it used.

## Limits and errors

- EvalForge asks one question at a time, because DocuMind's local model answers one at a time.
- DocuMind allows 10 answers a minute and 200 a day by default. EvalForge waits for the next minute, and stops the run when the daily limit is reached. The wait is not counted as latency.
- A wrong key, a wrong knowledge base or a DocuMind that isn't running stops the run with the reason. If a single answer fails, only that item is marked as an error.

The reasons behind this design are in [ADR 0006](adr/0006-documind-as-a-provider.md).
