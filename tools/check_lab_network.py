import paramiko
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('10.18.1.16', username='mrunmayee', password='BT23cse019')

cmd = """
echo "=== HOSTNAME & IP ==="
hostname
ip addr show | grep inet

echo "=== /etc/hosts ==="
cat /etc/hosts

echo "=== ARP CACHE ==="
arp -n 2>/dev/null || ip neigh show

echo "=== PING ATTEMPTS ==="
ping -c 1 -W 1 aipcone 2>/dev/null || echo "aipcone not resolved"
ping -c 1 -W 1 aipctwo 2>/dev/null || echo "aipctwo not resolved"
"""

stdin, stdout, stderr = ssh.exec_command(cmd)
print(stdout.read().decode('utf-8', errors='replace'))
ssh.close()

