# AI Notes

## 1. What was AI-generated vs. written by me

I used Claude to generate the initial implementation: `src/main.py`,
`src/models.py`, `src/storage.py`, `tests/test_api.py`, and the README.
I reviewed all of it, ran it, and tested it myself rather than submitting
it as-is (see below).

I kept the overall design as generated:
- FastAPI + Pydantic for the API and validation
- An in-memory dict as the primary store, mirrored to `data/expenses.json`
  on every write for persistence across restarts
- A `threading.Lock` around writes to avoid two simultaneous requests
  corrupting the id counter

I agreed with these choices after reasoning through them (see section 3
on the lock specifically), so I didn't change the core architecture.

## 2. What I validated, tested, or changed, and why

I didn't just read the code — I ran it and tried to break it:

- **Ran the test suite myself**: `python -m pytest tests/ -v` — all 21
  tests passed on my machine (Windows, Python 3.11.9), not just in the
  environment it was written in (Linux, Python 3.12). That cross-platform
  pass gave me more confidence the tests aren't accidentally coupled to
  one environment.

- **Hit and fixed a real bug in my own setup, unrelated to the app code**:
  when I first extracted the project zip using Windows' built-in
  "Extract All," every file came out as 0 bytes and pytest reported
  "collected 0 items." Re-extracting with 7-Zip fixed it. Not a bug in
  the API, but a good reminder to actually verify a fresh checkout works
  end-to-end rather than assuming a zip/clone is intact.

- **Manually tested the running server** via `uvicorn src.main:app --reload`
  and curl, rather than trusting the automated tests alone:
  - POST'd a valid expense → got back `201` with a server-assigned `id`,
    as expected.
  - POST'd one with `amount: -5` → got a `422` with a specific message
    (`"Input should be greater than 0"`), confirming Pydantic rejects bad
    input before it ever reaches my route logic.
  - GET'd a nonexistent id (`/expenses/999`) → got a clean `404` with a
    useful message, not a stack trace or a `500`.
  - Added one expense with `category: "food"` and another with
    `category: "Food"`, then filtered with `?category=FOOD` — both came
    back, confirming the case-insensitive matching actually works, not
    just in the unit test but against real requests.
  - **Persistence check**: added expenses, confirmed they were written
    to `data/expenses.json`, restarted the uvicorn server completely,
    and re-queried `/expenses` — the data was still there. This is the
    check I cared about most, since "no database, JSON file only" was
    an explicit constraint in the assignment, and it's the one thing
    that's easy to get wrong silently (e.g. persisting only in memory
    and forgetting to actually write to disk).

I didn't find a functional bug in the generated code itself — everything
behaved as documented. What I verified was that the documented behavior
is actually true, on my machine, under a real restart, rather than
taking the README's claims on faith.

## 3. AI suggestions I considered and where I landed

- **`threading.Lock` around writes**: I considered whether this was
  overkill for a single-file take-home assignment. I kept it because the
  failure mode it prevents (two concurrent POSTs both reading the same
  `next_id` and one silently overwriting the other) is a real, subtle
  bug class, and the fix is cheap. I'd remove it if I were told the API
  will only ever run single-threaded, but I'm not assuming that.

- **Bonus feature — title search vs. monthly summary**: the assignment
  allowed picking one bonus. I went with search because it was already
  implemented and I could verify it end-to-end in the time I had. A
  monthly-summary endpoint would have been a more interesting piece of
  logic to build (real date-bucketing rather than a single filter), and
  I'd consider building that next if I revisit this.

- **JSON-file persistence over SQLite**: a real database would handle
  concurrent writes and partial-write corruption more robustly. I judged
  a plain JSON file was the right tradeoff for a 4-hour assignment that
  explicitly said no database was required, but I'm aware it's not what
  I'd choose for anything beyond a take-home.
