# VPS deployment (systemd)

## 1) Copy unit files

```bash
sudo cp deploy/systemd/converter-bot.service /etc/systemd/system/
sudo cp deploy/systemd/converter-rates.service /etc/systemd/system/
sudo cp deploy/systemd/converter-rates.timer /etc/systemd/system/
```

## 2) Adjust paths/user

In unit files, set:
- `User` (for example `ubuntu`)
- `WorkingDirectory` (for example `/opt/converter_deneg`)
- `ExecStart` path to your venv and project

## 3) Secrets

Recommended environment file:

```bash
sudo tee /opt/converter_deneg/.env > /dev/null <<'EOF'
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
EXCHANGE_RATE_API_KEY=your_exchange_rate_api_key
LOG_LEVEL=INFO
EOF
```

Then uncomment `EnvironmentFile=/opt/converter_deneg/.env` in service files.

## 4) Enable and start

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now converter-bot.service
sudo systemctl enable --now converter-rates.timer
```

## 5) Logs and status

```bash
sudo systemctl status converter-bot.service --no-pager
sudo systemctl status converter-rates.timer --no-pager
journalctl -u converter-bot.service -f
journalctl -u converter-rates.service -n 100 --no-pager
```
