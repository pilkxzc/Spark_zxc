import Database from 'better-sqlite3';
import path from 'path';
import { randomUUID } from 'crypto';

const db = new Database(path.resolve(process.cwd(), 'db.sqlite'));
db.pragma('busy_timeout = 5000'); // Додаємо таймаут очікування при блокуванні
db.pragma('journal_mode = WAL'); // Додаємо WAL-режим для кращої роботи з паралельними запитами

// Створення таблиць, якщо не існують
// balance_usdt, balance_spark, balance_btc, balance_eth — окремі поля
db.exec(`
CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  nickname TEXT,
  firstName TEXT,
  lastName TEXT,
  bio TEXT,
  role TEXT DEFAULT 'user',
  avatar TEXT,
  balance_usdt REAL DEFAULT 0,
  balance_spark REAL DEFAULT 0,
  balance_btc REAL DEFAULT 0,
  balance_eth REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS transactions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  type TEXT NOT NULL,
  coin TEXT NOT NULL,
  amount REAL NOT NULL,
  sender_id TEXT,
  recipient_id TEXT,
  timestamp TEXT NOT NULL
);
`);

// Міграція: додати поля firstName, lastName, bio, avatar якщо їх немає
const userTableInfo = db.prepare("PRAGMA table_info(users)").all();
const userColumns = userTableInfo.map((col: any) => col.name);
if (!userColumns.includes("firstName")) {
  db.exec('ALTER TABLE users ADD COLUMN firstName TEXT');
}
if (!userColumns.includes("lastName")) {
  db.exec('ALTER TABLE users ADD COLUMN lastName TEXT');
}
if (!userColumns.includes("bio")) {
  db.exec('ALTER TABLE users ADD COLUMN bio TEXT');
}
if (!userColumns.includes("avatar")) {
  db.exec('ALTER TABLE users ADD COLUMN avatar TEXT');
}

// Додаємо тестового користувача, якщо база порожня
const userCount = (db.prepare('SELECT COUNT(*) as count FROM users').get() as any).count;
if (userCount === 0) {
  db.prepare(`INSERT INTO users (id, email, password, nickname, role, balance_usdt, balance_spark, balance_btc, balance_eth)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`)
    .run(
      randomUUID(),
      'test@email.com',
      'test123', // plain password для тесту
      'TestUser',
      'user',
      100,
      0,
      0,
      0
    );
}

export default db; 