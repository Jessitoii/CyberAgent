---
description: Start the Kali container and install all essential security tools.
---
// turbo-all
1. Start the Kali container:
   docker run -d --name kali-agent --network host kalilinux/kali-rolling tail -f /dev/null

2. Update and install security tools:
   docker exec kali-agent apt-get update
   docker exec kali-agent apt-get install -y nmap nikto gobuster hydra sqlmap netcat-openbsd curl wget whois dnsrecon subfinder
