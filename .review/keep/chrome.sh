nohup /opt/pw-browsers/chromium --headless=new --no-sandbox --remote-debugging-port=9333 --user-data-dir=$PWD/.review/profile --ignore-gpu-blocklist --use-angle=swiftshader --enable-unsafe-swiftshader --mute-audio --disable-renderer-backgrounding --disable-background-timer-throttling about:blank > .review/chrome.log 2>&1 &
echo $! > .review/chrome.pid
