# Hybrid: Python core and API, TypeScript web app

tbweightcalc started as a Python CLI. To add a web and phone app, we keep the
Python core (the program math, the plate math and the text output) and add a
FastAPI API on top of it. Only the web app is in TypeScript (React + Vite).
The CLI and the API import the same core; the web app calls the API.

## Considered Options

- Full rewrite in TypeScript, so one language runs everywhere. Rejected: the
  core is tested and correct, and a rewrite risks changing the numbers that
  lifters rely on. The golden fixtures (tests/golden/) freeze today's output
  so the core can change shape without changing results.
- A Python-to-web framework (for example Streamlit, Reflex, Flet). Rejected:
  weaker phone UX and fewer UI components than React.

## Consequences

- The program math exists once, in Python. The web app does no math of its
  own; live results come from `POST /api/v1/programs/calculate`.
- The web app's API client is generated from the FastAPI OpenAPI spec, so
  the two languages share one contract.
