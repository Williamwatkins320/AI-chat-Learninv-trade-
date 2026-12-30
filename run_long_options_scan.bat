@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/long-options-strategy.md and strategy/long-options-config.json. Using the robinhood-trading MCP server, check get_portfolio for any open long_options position (match it to its trade_log.jsonl entry first - do not guess which broker position is which; if a logged position is missing from get_portfolio with no corresponding close logged, halt and log the discrepancy for manual review instead of guessing). Close it if it has hit the 50%% stop-loss, the 100%% profit-take, or is within 7 days of expiration. If no position is open, or an open position doesn't meet any exit condition yet, do nothing except note that the check ran with no action needed. Use your file-edit tool (not bash) to append the outcome to strategy/trade_log.jsonl (tagged strategy long_options, action scan_no_action, scan_exit, or scan_halt_reconciliation_mismatch), and commit and push it. As the very last line of your output, print exactly REBALANCE_STATUS: OK if the check completed, or exactly REBALANCE_STATUS: FAILED if any error occurred." --dangerously-skip-permissions > logs\last_run.txt 2>&1
type logs\last_run.txt >> logs\long_options_scan_log.txt
findstr /C:"REBALANCE_STATUS: FAILED" logs\last_run.txt >nul
if %errorlevel%==0 (
    powershell -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Long options scan FAILED - check logs\long_options_scan_log.txt','Options Scan Alert',0,48)"
)
