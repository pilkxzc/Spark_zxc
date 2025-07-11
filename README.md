# Spark — Modern Crypto Exchange

Spark is a modern, full-featured cryptocurrency exchange platform built with Next.js, Tailwind CSS, Supabase, and react-three-fiber. It offers a seamless trading experience, advanced security, and a beautiful, responsive UI. 

**Current Version:** v3 (Stable OAuth, UX improvements, protected pages, Deposit, Portfolio, Mining, Market, Admin, bugfixes for real-time balance updates)

---

## ✨ Features

- **Authentication & Roles:**
  - Secure registration, login, and role-based access (user/admin)
  - Session management, protected routes, and 2FA
- **OAuth Integration:**
  - Discord account linking via OAuth2 with robust error handling and token management
- **Profile Management:**
  - Edit profile, upload avatar, view referral link, connect Discord
  - Real-time balance and avatar updates from Supabase
- **Market:**
  - View all available coins (SPARK, USDT, BTC, ETH, and admin-created tokens)
  - Real-time prices, changes, and instant buy/sell
  - Modal trading for SPARK, dedicated pages for all coins
- **Trading:**
  - Live TradingView charts, instant buy/sell, multiple timeframes
- **Portfolio:**
  - See all your balances, total portfolio value, and coin breakdown
  - Balances always synced with Supabase
- **Deposit:**
  - Deposit any supported currency via card, crypto wallet, or other methods
- **Mining:**
  - Gamified mining of SPARK token with leaderboard
  - Real-time balance update after mining
- **Admin Panel:**
  - Manage users, coins, balances, ban users, edit coins, and more
  - Edit user balances and coin info directly
- **Referral System:**
  - Unique referral links for user growth
- **Loading & UX:**
  - Unified loading spinner, smooth navigation, and page state preservation after reload
- **Security:**
  - Protected routes, session management, and prevention of OAuth code reuse
  - 2FA for enhanced account security
- **Bugfixes:**
  - Real-time balance and profile updates after any operation (market, mining, deposit)
  - No local state for balances — always from Supabase

---

## 🛠️ Stack

- **Frontend:** Next.js 13+, React, Tailwind CSS, react-three-fiber, TradingView widgets
- **Backend:** Supabase (Postgres, Auth, Storage)
- **OAuth:** Discord
- **State:** React Context API, Zustand
- **Other:** Lucide, React Icons

---

## 🚀 Quick Start

1. **Clone the repo:**
   ```bash
   git clone https://github.com/gerberaa/Spark_zxc.git
   cd Spark_zxc
   ```
2. **Install dependencies:**
   ```bash
   npm install
   ```
3. **Configure environment variables:**
   - Copy `.env.example` to `.env.local` and fill in your Supabase keys and other secrets
4. **Run locally:**
   ```bash
   npm run dev
   ```
5. **Deploy:**
   - Deploy to Vercel, Netlify, or your favorite platform
   - Set all required environment variables in your deployment settings

---

## 📂 Project Structure

- `app/` — Next.js app routes (pages, API, layouts)
- `components/` — UI components (Header, Modals, Spinners, etc.)
- `contexts/` — React Contexts (Auth, etc.)
- `lib/` — API and service logic (auth, coins)
- `public/` — Static assets (images, icons)
- `README.md` — This file

---

## 📝 Changelog (v3)

- Fixed OAuth Discord integration (no more 401/400/500 errors)
- Prevented double code usage in OAuth
- Added 2FA and Discord linking to profile
- Improved protected routes and page reload UX
- Added Deposit page with multi-currency support
- Unified loading spinner for all protected pages
- Admin panel improvements (user/coin management)
- Refactored AuthContext for stable navigation
- **Bugfix:** Real-time balance/profile update after any operation (market, mining, deposit)
- **Bugfix:** No local state for balances — always from Supabase
- UI/UX polish

---

## 🧑‍💻 For Developers

- **TypeScript** throughout the codebase
- **ESLint** and **Prettier** for code quality
- **Atomic components** and modern React patterns
- **API routes** for backend logic (Next.js API, Supabase)
- **Easy to extend:** Add new coins, features, or integrations
- **Testing:** (Add your preferred testing framework)

---

## 🛡️ Security & Best Practices

- All sensitive data is stored in Supabase (no local storage for balances)
- OAuth tokens are handled securely
- 2FA and Discord linking for extra security
- Protected routes and session checks everywhere
- No sensitive data in the frontend code

---

## 🏗️ Deployment

- **Vercel:** Recommended for Next.js
- **Netlify, Render, Railway:** Also supported
- **Supabase:** Free tier is enough for MVP, but upgrade for production
- **Environment variables:** Set all Supabase keys, Discord OAuth, etc.

---

## 🐞 Bug Reporting & Support

- [GitHub Issues](https://github.com/gerberaa/Spark_zxc/issues) — for bugs, feature requests, and questions
- [Discord](https://discord.gg/your-link) — for community support

---

## ❓ FAQ

**Q: Why is my balance not updating after trading/mining?**
A: All balances are now always fetched from Supabase after any operation. If you still see issues, try reloading or check your Supabase data.

**Q: How do I add a new coin?**
A: Use the Admin Panel to add/edit coins. They will appear in the market automatically.

**Q: How do I reset my password or enable 2FA?**
A: Go to your profile page for all security settings.

**Q: Can I use my own Supabase instance?**
A: Yes! Just set your Supabase keys in `.env.local`.

---

# Українською

# Spark — Сучасна Криптобіржа

Spark — це сучасна платформа для обміну криптовалют, створена на Next.js, Tailwind CSS, Supabase та react-three-fiber. Вона забезпечує зручний трейдинг, розширену безпеку та стильний інтерфейс.

**Версія:** v3 (Стабільний OAuth, покращення UX, захист сторінок, Deposit, Portfolio, Mining, Market, Admin, багфікси для балансу)

---

### Можливості

- Аутентифікація, ролі, 2FA, Discord OAuth
- Профіль, аватар, реферальна система
- Маркет (SPARK, USDT, BTC, ETH, додані токени)
- Портфоліо, депозити, майнінг, трейдинг
- Адмін-панель (керування користувачами, монетами, балансами)
- Баланс завжди з бази, без локального кешу
- Миттєве оновлення балансу після будь-якої операції
- Захищені сторінки, сесії, безпечний бекенд

---

### Швидкий старт

1. Клонувати репозиторій:
   ```bash
   git clone https://github.com/gerberaa/Spark_zxc.git
   cd Spark_zxc
   ```
2. Встановити залежності:
   ```bash
   npm install
   ```
3. Налаштувати змінні середовища (`.env.local`)
4. Запустити локально:
   ```bash
   npm run dev
   ```
5. Деплой на Vercel або іншу платформу

---

### Контакти

- [GitHub Issues](https://github.com/gerberaa/Spark_zxc/issues)
- [Discord](https://discord.gg/your-link)

---

### Автори та підтримка

- [gerberaa](https://github.com/gerberaa) — автор та мейнтейнер
- Всі, хто допомагав з тестуванням, багфіксами та ідеями!

---

<<<<<<< HEAD
**Завжди актуальна документація та підтримка — у цьому README та на Discord!** 
=======
**Завжди актуальна документація та підтримка — у цьому README та на Discord!** 
>>>>>>> eae26a7854b578d9bd93134776f84f8a19fd3c57
