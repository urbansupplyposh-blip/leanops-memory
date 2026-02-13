# WaitlistBoost.co Prototype

A viral waitlist builder MVP.

## Features

✅ **Landing page** - Clean, dark-themed signup form  
✅ **Referral links** - Unique code per user (`?ref=ABC123`)  
✅ **Leaderboard** - Top 10 referrers, position updates based on referrals  
✅ **Admin panel** - Click ⚙️ Admin to view all signups, stats, export CSV  

## Tech Stack

- Single HTML file
- Vanilla JavaScript
- localStorage for persistence
- Zero dependencies

## Usage

```bash
# Local
open index.html

# Or serve it
python3 -m http.server 8000
```

## How It Works

1. User signs up with email
2. Gets unique referral link
3. Shares link → friends sign up with `?ref=` param
4. Referrer gets credit, moves up in queue
5. Leaderboard shows top referrers

## Admin Features

- Total signups & referrals
- Viral coefficient tracking
- Full user table with referral attribution
- CSV export
- Data clear option

---

Built by Tim for Waul 🚀
