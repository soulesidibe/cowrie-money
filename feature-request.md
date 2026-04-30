# Feature request: transaction aggregation and analysis

## Problem

I have transactions spread across multiple applications on my Android device. There is currently no way to pull all of them together or run any kind of research or analysis on a given type of transaction.

## Goal

Build an automation using Maestro that opens these apps for me, extracts transaction data, and lets an LLM analyze it.

## Inputs

The script accepts the following inputs:

- **Keyword** (optional): a search term used to filter transactions.
- **Date range** (optional): a start date and an end date.

## Behavior

- If no date range is provided, return the last 10 transactions.
- If only a start date is provided, use it as the lower bound and default the end date (to be defined, e.g., today).
- If a full range is provided, return transactions within that range.
- If a keyword is provided, filter the results to transactions matching that keyword.
