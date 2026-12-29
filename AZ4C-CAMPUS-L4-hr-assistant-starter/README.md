# AZ4C Campus Assignment, Level 4: HR policy assistant

Welcome. This is the level 4 problem in AZ4C's campus drive. It should take **about 15 to 20 hours**, and you have
**4 days** to submit it. You only need free tools: Python 3.10 or newer, Git and a GitHub account. A free local
model (Ollama) is optional.

Level 4 is hard on purpose. **An unfinished solution with clear reasoning can score more than a finished level 1.**
If you run out of time, stop, and write down what works, what doesn't, and what you would do next.

> **Keep the `assistant` folder and its function names as they are.** Our hidden tests run your code through
> them, so a renamed or moved folder can't be graded. Add your own files and modules around them. We grade
> one problem: if you started another level first, delete that level's folder before you hand in.

## The business problem

Tarangini Softworks (a made-up company) has 1,200 employees and a long employee handbook: 25 chapters, over 100
numbered sections, tables and appendices. Every day HR answers
the same questions: "How many leaves do I have?", "Can I work from home on Friday?", "What is the hotel limit in
Pune?". The answers are all in the handbook, but nobody reads it.

HR wants an assistant that:

1. answers **only from the handbook**, never from general knowledge;
2. says **which section** the answer comes from (for example "4.2 Earned leave"), so people can check it;
3. replies **"Please ask HR"** when the handbook doesn't cover the question, instead of guessing.

A wrong answer here is worse than no answer: an employee who is told the wrong notice period can lose money.

## Get started

```bash
python data/generate.py --me your.email@example.com   # use the email your invitation was sent to
python -m pip install -r requirements.txt
python -m pytest -q -p no:cacheprovider
```

The assistant and sample tests are implemented in this project. If you use the included virtual environment on
Windows, run `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` instead of the last command.

`generate.py` makes **your own** `data/handbook.md` and `data/sample_qa.json`. Every student's handbook has
different numbers, so please use the email your invitation was sent to.

Read the handbook before you write code. Look for the tricky parts: an old policy replaced by a new one, exceptions,
tables, sections that look alike, worked examples.

## Step 1: research first (RESEARCH.md)

Before you build, find out how this is usually done, and fill in `RESEARCH.md` (one page). Compare at least:

- **Chunking:** how to split a long document (by heading, by fixed size, with overlap...). What goes wrong with each?
- **Retrieval:** keyword search (for example BM25), vector search (embeddings), and hybrid (both). Which fits a
  handbook full of numbers and section names?
- **Stopping made-up answers:** how does your assistant know when the handbook doesn't answer the question?
- **Your test set:** write **at least 20 questions** with the right answer and section (include some the handbook
  does not cover, and some phrased differently from the handbook). Report your own accuracy on them.

## Step 2: build the assistant

Write `answer(question)` in `assistant/qa.py`. Its docstring is the contract:

```python
answer("How many earned leaves do I get?")
# {"answer": "You get 18 days of earned leave a year.", "section": "4.2 Earned leave"}

answer("Does the company pay for my gym?")
# {"answer": "The handbook does not cover this. Please ask HR.", "section": None}
```

You choose the method. Some options:

- **No model:** keyword retrieval plus rules to pull out the right sentence. Free, fast, and you can explain every
  answer.
- **With a model:** retrieve the right sections, then ask a model to answer from them only. `assistant/llm.py` calls
  any OpenAI-compatible endpoint (Ollama on your laptop is free; Azure for Students also works). Read its docstring.

You may use any library (list it in `requirements.txt`). Two rules:

- Always read the handbook with `load_handbook()`: we test on a handbook you have not seen (same sections, different
  numbers), so answers typed into your code will be wrong.
- We test with **our own model settings** (`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`), so don't hard-code yours, and
  never commit an API key.

## Deliverables

1. A **public GitHub repository** with your code, your own tests in `tests/`, and this README with your notes below.
2. `RESEARCH.md`, filled in.
3. A **video of at most 5 minutes** (screen and voice): run your assistant on a few questions, including one it
   should refuse, and explain one design choice in your own words. Upload it unlisted to YouTube, Loom or Google
   Drive.

## How we score (100 points, plus a level 4 bonus of 15)

| Part | Points |
| --- | --- |
| Hidden tests: 30 questions on a handbook you haven't seen (right fact, right section, "ask HR" when it isn't there) | 50 |
| RESEARCH.md: what you compared, what you chose and why, your accuracy on your own test set | 15 |
| Video | 15 |
| Code quality | 10 |
| Your own tests | 5 |
| README notes and an honest AI-use note | 5 |

In the hidden tests, **a made-up answer to a question the handbook doesn't cover costs you points**; "Please ask HR"
does not. Some questions are phrased differently from the handbook, some have two parts, and some try to trick the
assistant.

## Rules

- Your own work. AI tools (ChatGPT, Copilot, others) are allowed: say how you used them in your notes. Be honest: it
  counts, and you must be able to explain your code in the video.
- Don't edit the generated data files. Don't commit API keys.

## Submit

Push your work to a public GitHub repository, then use the submit link in your invitation email to send us the
repository link and the video link before the deadline.

## Your notes

### How to run it

You need Python 3.10 or newer. Open PowerShell in this project folder and run:

```powershell
python data/generate.py --me your.invitation.email@example.com
python -m pip install -r requirements.txt
python -m assistant "How many earned leave days do I get?"
```

Use the email address that received the assignment invitation in the first command. It generates your own
`data/handbook.md` and `data/sample_qa.json`. The assistant reads the handbook on each question, so it uses the
numbers in your generated file. For an interactive prompt instead, run `python -m assistant` with no question.

To run the checks after generating the handbook, use:

```powershell
python -m pytest -q -p no:cacheprovider
```

`tests/test_sample.py` checks the assignment's generated examples. `tests/test_qa.py` makes a separate, temporary
handbook from a fixed synthetic test identity. It checks 20 supported questions, four unsupported questions, use
of the current work-from-home policy, a two-part question, and a question that tries to override the handbook.
The test handbook is built in memory and does not replace your generated data. The full suite currently passes
36 tests: 28 of our own checks and eight generated sample questions.

### How the code works

`assistant/qa.py` splits the handbook at its `###` section headings. It compares the question words with section
titles and text, gives rarer words more weight, and recognizes a short list of common employee phrases such as
“annual leave” and “work remotely.” A few direct topic hints resolve predictable ambiguities, such as weekly
work-from-home rules versus temporary remote work. For table questions, it can return the matching grade or
manager row. Appendix A is skipped because it contains replaced policies.

When there is too little matching evidence, the assistant returns “Please ask HR.” This is a small, explainable
keyword retrieval system; it does not use a language model, embeddings, or external services. `assistant/llm.py`
is provided as an optional model helper, but this solution does not call it.

### What was difficult and what could improve

The tricky part was avoiding a confident answer from a nearby but wrong section. Common words such as “leave” or
“limit” occur in many policies, and the handbook has both current rules and old rules. I split by section, favor
specific matching words, added a few explicit topic rules, excluded the superseded appendix, and use a conservative
refusal when evidence is weak. The approach is fast and requires no model setup. With more time, I would grow the
question set with more paraphrases and two-part cases, measure each failure, and compare this approach with a
proper BM25 or hybrid search implementation.

### AI use

AI assistance was used to implement and explain parts of this project and to help draft these notes. The code and
tests should be reviewed and understood by the person submitting them; update this note with any additional tools
you use and be prepared to explain the design in your own video.

### Before submitting

- Keep this project as the only assignment problem in the repository and keep the provided `assistant` package and
  function names unchanged.
- Run the test command above on your generated handbook.
- Push the work to the repository's default branch and make the GitHub repository public.
- Do not commit generated handbook/sample data or API keys. The provided `.gitignore` excludes generated data.
- Record a screen-and-voice demo of at most five minutes. Show normal answers and one refusal, then explain one
  design choice in your own words.
