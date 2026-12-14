# Windows VPS setup (Task Scheduler / NSSM)

This folder contains ready-to-use startup scripts:
- `start_bot.cmd`
- `start_fetch_rates.cmd`

Before use, edit both files:
- `PROJECT_DIR`
- `PYTHON_EXE` (if needed)
- `TELEGRAM_BOT_TOKEN`
- `EXCHANGE_RATE_API_KEY`

## Option A: Task Scheduler (built-in, no extra tools)

### 1) Bot task (always running)

1. Open **Task Scheduler** -> **Create Task**.
2. General:
- Name: `ConverterBot`
- Run whether user is logged on or not
- Run with highest privileges
3. Triggers:
- New -> At startup
4. Actions:
- New -> Start a program
- Program/script: path to `start_bot.cmd`
5. Settings:
- If the task fails, restart every: `1 minute`
- Attempt to restart up to: `999 times`
6. Save task.

### 2) Rates task (daily updates, recommended for Free plan)

1. Create another task: `ConverterRates`.
2. Trigger:
- Daily at a fixed time (for example `03:10`).
- Optional: add one more trigger later in the day (for example `15:10`) if you want 2 runs/day.
3. Action:
- Start `start_fetch_rates.cmd`.
4. Save task.

## Option B: NSSM as Windows Service (recommended for 24/7 bot)

NSSM: https://nssm.cc/download

### Install bot service

Run CMD as Administrator:

```bat
nssm install ConverterBot "C:\converter_deneg\deploy\windows\start_bot.cmd"
nssm set ConverterBot AppDirectory "C:\converter_deneg"
nssm set ConverterBot Start SERVICE_AUTO_START
nssm set ConverterBot AppThrottle 1500
nssm set ConverterBot AppRestartDelay 5000
nssm start ConverterBot
```

### Check logs

- If running from Task Scheduler: use Task History + script output redirection if needed.
- If running via NSSM: configure I/O in NSSM GUI (stdout/stderr log files).

## Notes

- Current `bot.py` already has internal restart loop on crashes.
- NSSM/Task Scheduler adds an extra safety layer if process stops completely.
- Keep tokens out of git history if repository is public.
