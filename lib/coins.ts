export interface Coin {
  id: string;
  symbol: string;
  name: string;
  icon: string;
  price: number;
  change: number;
  description?: string;
  link?: string;
  image?: string;
}

class CoinService {
  private coinsKey = "spark_coins";

  getCoins(): Coin[] {
    if (typeof window === "undefined") return [];
    const coins = localStorage.getItem(this.coinsKey);
    return coins ? JSON.parse(coins) : [];
  }

  saveCoins(coins: Coin[]): void {
    localStorage.setItem(this.coinsKey, JSON.stringify(coins));
  }

  addCoin(coin: Omit<Coin, "id">): Coin {
    const coins = this.getCoins();
    const newCoin: Coin = { ...coin, id: Date.now().toString() };
    coins.push(newCoin);
    this.saveCoins(coins);
    return newCoin;
  }

  updateCoin(id: string, updates: Partial<Coin>): Coin | null {
    const coins = this.getCoins();
    const idx = coins.findIndex(c => c.id === id);
    if (idx === -1) return null;
    coins[idx] = { ...coins[idx], ...updates };
    this.saveCoins(coins);
    return coins[idx];
  }

  deleteCoin(id: string): boolean {
    const coins = this.getCoins();
    const filtered = coins.filter(c => c.id !== id);
    if (filtered.length === coins.length) return false;
    this.saveCoins(filtered);
    return true;
  }
}

export const coinService = new CoinService(); 