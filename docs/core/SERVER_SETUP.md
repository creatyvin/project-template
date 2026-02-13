# Server Setup Guide

> **When to use:** When setting up a new production or staging server from scratch.
> **Trust Level:** 3 — Human review required for all server security changes.

Complete guide for secure server setup with SSH hardening, Docker, and deployment infrastructure.

---

## Prerequisites

- Ubuntu 22.04+ VPS/VM
- Root SSH access (temporarily, for initial setup)
- Domain name (optional, for SSL)
- SSH key pair on your local machine

---

## Step 1: SSH Key Setup (Local Machine)

### 1.1 Check for Existing Keys

```bash
ls -la ~/.ssh/
# Look for id_ed25519 or id_rsa files
```

### 1.2 Generate New Key (if needed)

```bash
# Generate ed25519 key (recommended)
ssh-keygen -t ed25519 -C "your_email@example.com"

# Or RSA if ed25519 not supported
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
```

### 1.3 Copy Public Key to Server

```bash
# Option 1: Using ssh-copy-id (if password auth works)
ssh-copy-id root@YOUR_SERVER_IP

# Option 2: Manual copy
cat ~/.ssh/id_ed25519.pub
# Copy the output, then on server:
# mkdir -p ~/.ssh && echo "YOUR_PUBLIC_KEY" >> ~/.ssh/authorized_keys
```

### 1.4 Test SSH Key Login

```bash
# Should login without password
ssh root@YOUR_SERVER_IP
```

---

## Step 2: Create Deploy User

Run these commands on the server as root:

```bash
# Create user
adduser deploy
# Enter a strong password and save it securely

# Add to sudo group
usermod -aG sudo deploy

# Copy SSH key to deploy user
mkdir -p /home/deploy/.ssh
cp ~/.ssh/authorized_keys /home/deploy/.ssh/
chown -R deploy:deploy /home/deploy/.ssh
chmod 700 /home/deploy/.ssh
chmod 600 /home/deploy/.ssh/authorized_keys
```

### Verify Deploy User Access

**IMPORTANT:** Open a NEW terminal window and test:

```bash
ssh deploy@YOUR_SERVER_IP
# Should login without password

# Test sudo access
sudo whoami
# Should output: root
```

**DO NOT proceed until this works!**

---

## Step 3: Secure SSH Configuration

Edit SSH config (still as root in original terminal):

```bash
sudo nano /etc/ssh/sshd_config
```

Find and modify these lines:

```
# Disable root login
PermitRootLogin no

# Disable password authentication
PasswordAuthentication no
PubkeyAuthentication yes

# Optional: Change SSH port (recommended)
# Port 2222
```

**BEFORE restarting SSH:**
1. Ensure you're still logged in as root in one terminal
2. Verify deploy user can login in another terminal

Then restart SSH:

```bash
sudo systemctl restart sshd
```

### Verify Security

```bash
# This should now FAIL
ssh root@YOUR_SERVER_IP
# Permission denied (publickey)

# This should WORK
ssh deploy@YOUR_SERVER_IP
```

---

## Step 4: Firewall (UFW)

```bash
# Install UFW
sudo apt update
sudo apt install ufw -y

# Default policies
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH (use your port if changed)
sudo ufw allow 22/tcp

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow staging port (optional)
sudo ufw allow 8001/tcp

# Enable firewall
sudo ufw enable

# Verify
sudo ufw status verbose
```

Expected output:
```
Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), disabled (routed)

To                         Action      From
--                         ------      ----
22/tcp                     ALLOW IN    Anywhere
80/tcp                     ALLOW IN    Anywhere
443/tcp                    ALLOW IN    Anywhere
8001/tcp                   ALLOW IN    Anywhere
```

---

## Step 5: fail2ban

```bash
# Install
sudo apt install fail2ban -y

# Enable and start
sudo systemctl enable fail2ban
sudo systemctl start fail2ban

# Check status
sudo fail2ban-client status
sudo fail2ban-client status sshd
```

### Custom fail2ban Config (optional)

```bash
sudo nano /etc/fail2ban/jail.local
```

```ini
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 24h
```

```bash
sudo systemctl restart fail2ban
```

### Unban Your IP (if locked out)

```bash
# Check banned IPs
sudo fail2ban-client status sshd

# Unban specific IP
sudo fail2ban-client set sshd unbanip YOUR_IP
```

---

## Step 6: Install Docker

```bash
# Install Docker
curl -fsSL https://get.docker.com | sudo sh

# Add deploy user to docker group
sudo usermod -aG docker deploy

# Apply group changes (logout/login or use newgrp)
newgrp docker

# Verify
docker --version
docker compose version
```

---

## Step 7: Clone Project

### Production

```bash
mkdir -p ~/crm
cd ~/crm
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git .

# Copy and configure environment
cp .env.example .env
nano .env
```

### Staging (on same server)

```bash
mkdir -p ~/crm-staging
cd ~/crm-staging
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git .
git checkout develop

# Copy and configure staging environment
cp .env.example .env.staging
nano .env.staging
```

**Important `.env.staging` changes:**
- Different `DATABASE_URL` (separate database)
- Different `SECRET_KEY`
- `DEBUG=false`

---

## Step 8: Create Data Directories

```bash
# Production
sudo mkdir -p /home/deploy/data/prod/{app,postgres}
sudo chown -R deploy:deploy /home/deploy/data/prod

# Staging
sudo mkdir -p /home/deploy/data/staging/{app,postgres}
sudo chown -R deploy:deploy /home/deploy/data/staging
```

---

## Step 9: GitHub Secrets

In your GitHub repository:
**Settings → Secrets and variables → Actions → New repository secret**

| Secret | Value |
|--------|-------|
| `SERVER_HOST` | Your server IP |
| `STAGING_HOST` | Same as SERVER_HOST (if Docker on one server) |
| `SSH_PRIVATE_KEY` | Contents of `~/.ssh/id_ed25519` (PRIVATE key!) |

### Get Private Key

On your **local machine**:

```bash
cat ~/.ssh/id_ed25519
# Copy ENTIRE output including -----BEGIN/END----- lines
```

---

## Port Mapping Reference

| Environment | Internal Port | External Port | Nginx Proxy |
|-------------|---------------|---------------|-------------|
| **Production** | 8000 | 8000 | `proxy_pass http://127.0.0.1:8000` |
| **Staging** | 8000 | 8001 | `proxy_pass http://127.0.0.1:8001` |
| **Development** | 8000 | 8000 | - |

**Important:** Docker containers internally always use port 8000. The external mapping differs per environment.

---

## Step 10: First Deployment

### Manual First Deploy

**IMPORTANT:** Use ONLY the environment-specific compose file. Do NOT combine with base `docker-compose.yml` — this causes port conflicts!

```bash
# Production (port 8000)
cd /home/deploy/crm
docker compose -f docker-compose.prod.yml up -d

# Staging (port 8001)
cd /home/deploy/crm-staging
docker compose -f docker-compose.staging.yml up -d
```

### Verify

```bash
# Production
curl http://localhost:8000/health

# Staging
curl http://localhost:8001/health
```

---

## Project-Specific Server Credentials

Server-specific details (IP addresses, domains, SSH keys, deploy commands) should be stored in a separate file that is **NOT committed to git**:

```
config/server_credentials.md
```

This file contains:
- Server IP and hostname
- SSH connection commands
- GitHub deploy key location
- Nginx configuration
- Deploy commands (one-liner and step-by-step)
- Useful server commands

**Setup:**
1. Copy `config/server_credentials.md.example` to `config/server_credentials.md`
2. Fill in your server details
3. The file is already in `.gitignore`

---

## Troubleshooting

### Cannot SSH as deploy user

```bash
# Check SSH logs (via VPS console)
sudo tail -f /var/log/auth.log

# Check SSH config
sudo sshd -t

# Check permissions
ls -la /home/deploy/.ssh/
# authorized_keys should be 600
# .ssh directory should be 700
```

### Docker permission denied

```bash
# Re-login to apply group
exit
ssh deploy@YOUR_SERVER_IP

# Or force group refresh
newgrp docker
```

### fail2ban blocked my IP

```bash
# Via VPS console
sudo fail2ban-client set sshd unbanip YOUR_IP
```

### UFW blocking connections

```bash
# Check status
sudo ufw status verbose

# Temporarily disable (for debugging)
sudo ufw disable

# Re-enable after fixing
sudo ufw enable
```

### Docker containers not starting

```bash
# Check logs
docker compose logs app
docker compose logs db

# Check disk space
df -h

# Check memory
free -h
```

---

## Security Checklist

- [ ] Root SSH login disabled
- [ ] Password authentication disabled
- [ ] SSH key-only authentication
- [ ] UFW firewall enabled
- [ ] fail2ban running
- [ ] Non-root user for deployments
- [ ] Separate staging environment
- [ ] GitHub secrets configured
- [ ] Health checks working

---

## Maintenance Commands

### Check Services

```bash
# Docker status
docker compose ps
docker stats

# Firewall status
sudo ufw status

# fail2ban status
sudo fail2ban-client status sshd

# Disk usage
df -h

# Memory usage
free -h
```

### Logs

```bash
# Application logs
docker compose logs -f app

# System logs
sudo journalctl -u ssh -f

# Auth logs
sudo tail -f /var/log/auth.log
```

### Updates

```bash
# System updates
sudo apt update && sudo apt upgrade -y

# Docker cleanup
docker system prune -f
docker image prune -a -f
```

---

## See Also

- [DEPLOYMENT.md](DEPLOYMENT.md) — CI/CD pipelines, rollback strategies
- [SECURITY.md](SECURITY.md) — Application security
- [DATABASE_STRATEGY.md](DATABASE_STRATEGY.md) — Database migrations
