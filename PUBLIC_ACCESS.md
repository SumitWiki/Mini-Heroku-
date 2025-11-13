# 🌍 Mini Heroku - Public Access Information

## 🔗 Your Public HTTPS URL

```
https://coleman-intercalative-francina.ngrok-free.dev
```

## 📱 Access Information

### From Anywhere:
- ✅ Any mobile phone (no WiFi restrictions)
- ✅ Any computer worldwide
- ✅ Behind firewalls/NAT
- ✅ Secure HTTPS encryption

### Mobile Access:
1. Open browser (Chrome/Safari/Firefox)
2. Visit: `https://coleman-intercalative-francina.ngrok-free.dev`
3. Click "Visit Site" if you see ngrok warning (first time only)
4. Add to home screen for app-like experience

## 🎯 Features Available

- ✨ Ultra-dark premium theme with animated gradients
- 📦 Deploy applications from Git repositories
- 🗄️ Provision databases (PostgreSQL, MySQL, Redis, MongoDB)
- 📋 View real-time logs
- 🚀 Start/stop/restart applications
- ⚙️ Manage config variables
- 🔍 Monitor application health

## 🔧 ngrok Configuration

### Auth Token (Saved)
```
35QcaEb2Ezk33ImVf799s1a2jiw_4hi9Lt8bLe92ApH67SPmT
```

### Configuration File
```
/home/sumit-ranjan-jha/.config/ngrok/ngrok.yml
```

### Local Access URLs
- Local HTTP: `http://localhost:5000`
- Local IP: `http://172.16.1.125:5000`
- Public HTTPS: `https://coleman-intercalative-francina.ngrok-free.dev`

## 📊 Management

### Monitor Traffic
View ngrok dashboard at:
```
http://localhost:4040
```

### Control Commands

**Check if ngrok is running:**
```bash
ps aux | grep ngrok
```

**Start ngrok tunnel:**
```bash
ngrok http 5000
```

**Stop ngrok tunnel:**
```bash
pkill ngrok
```

**Get current public URL:**
```bash
curl -s http://localhost:4040/api/tunnels | python3 -c "import sys, json; data = json.load(sys.stdin); print(data['tunnels'][0]['public_url'])"
```

## 🛡️ Security Notes

- ngrok free tier shows interstitial warning page on first visit
- HTTPS encryption for all traffic
- Tunnel expires when computer is off or ngrok is stopped
- Auth token saved locally (keep secure)

## 🌟 Sharing

Share this URL with anyone:
```
https://coleman-intercalative-francina.ngrok-free.dev
```

They can:
- View deployed applications
- Deploy new applications (if you want to share access)
- Monitor running services
- Manage databases

## 🔄 Restarting ngrok

If your computer restarts or ngrok stops, run:
```bash
cd "/home/sumit-ranjan-jha/Desktop/Mini Heroku"
ngrok http 5000
```

Note: The URL will be different each time unless you upgrade to ngrok paid plan for static URLs.

## 📞 Support

- ngrok Dashboard: https://dashboard.ngrok.com
- Mini Heroku Local: http://localhost:5000
- Documentation: See other .md files in this directory

---

**Created:** November 13, 2025  
**Status:** ✅ Active and accessible worldwide  
**Platform:** Mini Heroku Pro - Enterprise Cloud Platform
