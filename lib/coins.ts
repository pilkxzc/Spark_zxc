import { supabase } from './supabaseClient';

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

export class CoinService {
  async getCoins() {
    const { data, error } = await supabase.from('coins').select('*');
    if (error) return [];
    return data;
  }

  async addCoin(coin: Omit<any, 'id'>) {
    const { data, error } = await supabase.from('coins').insert([coin]).select().single();
    if (error) return null;
    return data;
  }

  async updateCoin(id: number, updates: any) {
    const { data, error } = await supabase.from('coins').update(updates).eq('id', id).select().single();
    if (error) return null;
    return data;
  }

  async deleteCoin(id: number) {
    const { error } = await supabase.from('coins').delete().eq('id', id);
    return !error;
  }
}

export const coinService = new CoinService(); 