"use client";
import Header from "@/components/Header";
import { useAuth } from "@/contexts/AuthContext";
import Link from "next/link";
import { useState, useEffect } from "react";
import { coinService, Coin } from "@/lib/coins";
import { authService } from "@/lib/auth";
import LoadingSpinner from "@/components/LoadingSpinner";

export default function AdminPage() {
  const { user, updateProfile } = useAuth();
  const isAdmin = user && user.role === 'admin';
  const [tab, setTab] = useState<"coins" | "users">("coins");

  // Coins state
  const [coins, setCoins] = useState<Coin[]>([]);
  const [showCoinModal, setShowCoinModal] = useState(false);
  const [editingCoin, setEditingCoin] = useState<Coin | null>(null);
  const [coinForm, setCoinForm] = useState({ symbol: "", name: "", icon: "", price: "", change: "", description: "", link: "", image: "" });
  const [coinMessage, setCoinMessage] = useState<string | null>(null);
  const [coinLoading, setCoinLoading] = useState(false);

  // Users state
  const [users, setUsers] = useState<any[]>([]);
  const [editingUser, setEditingUser] = useState<any | null>(null);
  const [userPassword, setUserPassword] = useState("");
  const [editingBalanceUser, setEditingBalanceUser] = useState<any | null>(null);
  const [balanceForm, setBalanceForm] = useState({ btc: '', eth: '', usdt: '' });

  // Load coins and users
  useEffect(() => {
    coinService.getCoins().then(setCoins);
    // Отримати всіх користувачів з Supabase
    (async () => {
      const { data, error } = await authService.getAllProfiles?.();
      if (data) setUsers(data);
    })();
  }, [showCoinModal, editingUser]);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner />;
  }

  // Coin handlers
  const openAddCoin = () => {
    setEditingCoin(null);
    setCoinForm({ symbol: "", name: "", icon: "", price: "", change: "", description: "", link: "", image: "" });
    setShowCoinModal(true);
  };
  const openEditCoin = (coin: Coin) => {
    setEditingCoin(coin);
    setCoinForm({ symbol: coin.symbol, name: coin.name, icon: coin.icon, price: String(coin.price), change: String(coin.change), description: coin.description || "", link: coin.link || "", image: coin.image || "" });
    setShowCoinModal(true);
  };
  const handleCoinImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => {
        setCoinForm(f => ({ ...f, image: ev.target?.result as string }));
      };
      reader.readAsDataURL(file);
    }
  };
  const saveCoin = async () => {
    setCoinMessage(null);
    // Валідація
    if (!coinForm.symbol.trim() || !coinForm.name.trim() || !coinForm.price.trim()) {
      setCoinMessage('Symbol, Name та Price — обовʼязкові!');
      return;
    }
    setCoinLoading(true);
    let result = null;
    if (editingCoin) {
      result = await coinService.updateCoin(Number(editingCoin.id), {
        symbol: coinForm.symbol,
        name: coinForm.name,
        icon: coinForm.icon,
        price: Number(coinForm.price),
        change: Number(coinForm.change),
        ...(coinForm.description ? { description: coinForm.description } : {}),
        ...(coinForm.link ? { link: coinForm.link } : {}),
        ...(coinForm.image ? { image: coinForm.image } : {}),
      });
    } else {
      const coinData: any = {
        symbol: coinForm.symbol,
        name: coinForm.name,
        icon: coinForm.icon,
        price: Number(coinForm.price),
        change: Number(coinForm.change),
      };
      if (coinForm.description) coinData.description = coinForm.description;
      if (coinForm.link) coinData.link = coinForm.link;
      if (coinForm.image) coinData.image = coinForm.image;
      result = await coinService.addCoin(coinData);
    }
    setCoinLoading(false);
    if (result) {
      setCoinMessage('Coin successfully saved!');
      setShowCoinModal(false);
      setCoins(await coinService.getCoins());
    } else {
      setCoinMessage('Error saving coin!');
    }
  };
  const deleteCoin = async (id: string) => {
    await coinService.deleteCoin(Number(id));
    const updatedCoins = await coinService.getCoins();
    setCoins(updatedCoins);
  };

  // User handlers
  const banUser = async (id: string) => {
    const all = users.map(u => u.id === id ? { ...u, isBanned: !u.isBanned } : u);
    // Оновлюємо користувача в Supabase
    const userToUpdate = all.find(u => u.id === id);
    if (userToUpdate) {
      await authService.updateProfile(id, { isBanned: userToUpdate.isBanned });
    }
    setUsers(all);
  };
  const deleteUser = async (id: string) => {
    const all = users.filter(u => u.id !== id);
    // Видаляємо користувача з Supabase
    // await authService.deleteUser(id); // Якщо є така функція
    setUsers(all);
  };
  const changeUserPassword = (id: string, password: string) => {
    // For demo: just update password in localStorage
    const all = users.map(u => u.id === id ? { ...u, password } : u);
    localStorage.setItem("spark_users", JSON.stringify(all));
    setUsers(all);
    setEditingUser(null);
    setUserPassword("");
  };

  const openEditBalance = (u: any) => {
    setEditingBalanceUser(u);
    setBalanceForm({
      btc: String(u.balance.btc),
      eth: String(u.balance.eth),
      usdt: String(u.balance.usdt),
    });
  };
  const saveBalance = async () => {
    if (!editingBalanceUser) return;
    // Оновлюємо баланс у Supabase
    await authService.updateProfile(editingBalanceUser.id, {
      balance: {
        btc: Number(balanceForm.btc),
        eth: Number(balanceForm.eth),
        usdt: Number(balanceForm.usdt),
      },
    });
    // Оновлюємо локальний стан
    setUsers(users.map(u =>
      u.id === editingBalanceUser.id
        ? { ...u, balance: { btc: Number(balanceForm.btc), eth: Number(balanceForm.eth), usdt: Number(balanceForm.usdt) } }
        : u
    ));
    setEditingBalanceUser(null);
  };

  if (!isAdmin) {
    return (
      <main className="min-h-screen">
        <Header onOpenAuth={() => {}} />
        <div className="h-24"></div>
        <div className="max-w-2xl mx-auto p-6">
          <div className="glass-effect rounded-2xl shadow-2xl p-8 text-white text-center">
            <h1 className="text-2xl font-bold mb-4 text-red-400">Access denied</h1>
            <p className="mb-4 text-gray-300">You do not have permission to view this page.</p>
            <Link href="/" className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200">Go Home</Link>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen">
      <Header onOpenAuth={() => {}} />
      <div className="h-24"></div>
      <div className="max-w-5xl mx-auto p-6">
        <div className="glass-effect rounded-2xl shadow-2xl p-8 text-white">
          <div className="flex space-x-4 mb-8">
            <button onClick={() => setTab("coins")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${tab === "coins" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}>Coins</button>
            <button onClick={() => setTab("users")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${tab === "users" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}>Users</button>
          </div>

          {/* Coins Tab */}
          {tab === "coins" && (
            <div>
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-2xl font-bold">Coins</h2>
                <button onClick={openAddCoin} className="spark-gradient spark-gradient-hover text-white px-4 py-2 rounded-lg font-medium">Add Coin</button>
              </div>
              <table className="w-full text-left text-white mb-8">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="py-2">Icon</th>
                    <th className="py-2">Symbol</th>
                    <th className="py-2">Name</th>
                    <th className="py-2">Price</th>
                    <th className="py-2">Change</th>
                    <th className="py-2">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {coins.map(coin => (
                    <tr key={coin.id} className="border-b border-white/5 hover:bg-white/5 transition">
                      <td className="py-3 text-2xl">
                        {coin.image ? (
                          <img src={coin.image} alt={coin.symbol} className="w-8 h-8 rounded-full object-cover border inline-block align-middle" />
                        ) : (
                          coin.icon
                        )}
                      </td>
                      <td className="py-3">{coin.symbol}</td>
                      <td className="py-3">{coin.name}</td>
                      <td className="py-3">${coin.price}</td>
                      <td className={`py-3 ${coin.change >= 0 ? "text-green-400" : "text-red-400"}`}>{coin.change > 0 ? "+" : ""}{coin.change}%</td>
                      <td className="py-3 space-x-2">
                        <button onClick={() => openEditCoin(coin)} className="bg-white/10 hover:bg-white/20 text-white px-3 py-1 rounded">Edit</button>
                        <button onClick={() => deleteCoin(coin.id)} className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded">Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {/* Coin Modal */}
              {showCoinModal && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
                  <div className="glass-effect rounded-2xl p-8 w-full max-w-md shadow-2xl"
                       style={{ position: 'fixed', top: '120%', left: '50%', transform: 'translate(-50%, -50%)', zIndex: 100 }}>
                    <h3 className="text-xl font-bold mb-4">{editingCoin ? 'Edit Coin' : 'Add Coin'}</h3>
                    <div className="text-xs text-gray-400 mb-4">
                      <b>Test data:</b><br/>
                      Symbol: <span className="text-white">TEST</span><br/>
                      Name: <span className="text-white">Test Token</span><br/>
                      Icon: <span className="text-white">🧪</span><br/>
                      Price: <span className="text-white">1</span><br/>
                      Change: <span className="text-white">0</span><br/>
                      Description: <span className="text-white">This is a test token for demo purposes.</span><br/>
                      Link: <span className="text-white">https://test-token.com</span><br/>
                      Image: <span className="text-white">(upload any image)</span>
                    </div>
                    <input type="text" placeholder="Symbol" value={coinForm.symbol} onChange={e => setCoinForm(f => ({ ...f, symbol: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="text" placeholder="Name" value={coinForm.name} onChange={e => setCoinForm(f => ({ ...f, name: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="text" placeholder="Icon (emoji)" value={coinForm.icon} onChange={e => setCoinForm(f => ({ ...f, icon: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="number" placeholder="Price" value={coinForm.price} onChange={e => setCoinForm(f => ({ ...f, price: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="number" placeholder="Change (%)" value={coinForm.change} onChange={e => setCoinForm(f => ({ ...f, change: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="text" placeholder="Description" value={coinForm.description} onChange={e => setCoinForm(f => ({ ...f, description: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="text" placeholder="Link" value={coinForm.link} onChange={e => setCoinForm(f => ({ ...f, link: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2" />
                    <input type="file" accept="image/*" onChange={handleCoinImage} className="w-full mb-2" />
                    {coinMessage && <div className="text-red-400 mb-2">{coinMessage}</div>}
                    <div className="flex space-x-4 mt-4">
                      <button onClick={saveCoin} disabled={coinLoading} className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium disabled:opacity-60">{editingCoin ? 'Save' : 'Add'}</button>
                      <button onClick={() => setShowCoinModal(false)} className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium">Cancel</button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Users Tab */}
          {tab === "users" && (
            <div>
              <h2 className="text-2xl font-bold mb-4">Users</h2>
              <table className="w-full text-left text-white mb-8">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="py-2 px-4">Email</th>
                    <th className="py-2 px-4">Nickname</th>
                    <th className="py-2 px-4">Status</th>
                    <th className="py-2 px-4">Balance</th>
                    <th className="py-2 px-4">Joined</th>
                    <th className="py-2 px-4">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map(u => (
                    <tr key={u.id} className="border-b border-white/5 hover:bg-white/5 transition">
                      <td className="py-3 px-4">{u.email}</td>
                      <td className="py-3 px-4">{u.nickname}</td>
                      <td className="py-3 px-4">{u.isBanned ? <span className="text-red-400">Banned</span> : <span className="text-green-400">Active</span>}</td>
                      <td className="py-3 px-4">BTC: {u.balance.btc}, ETH: {u.balance.eth}, USDT: {u.balance.usdt}</td>
                      <td className="py-3 px-4">{u.joinDate ? new Date(u.joinDate).toLocaleDateString() : "-"}</td>
                      <td className="py-3 px-4 space-x-4">
                        <button onClick={() => banUser(u.id)} className="bg-yellow-600 hover:bg-yellow-700 text-white px-3 py-1 rounded">{u.isBanned ? "Unban" : "Ban"}</button>
                        <button onClick={() => setEditingUser(u)} className="bg-white/10 hover:bg-white/20 text-white px-3 py-1 rounded">Change Password</button>
                        <button onClick={() => openEditBalance(u)} className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded">Edit Balance</button>
                        <button onClick={() => deleteUser(u.id)} className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded">Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {/* Change Password Modal */}
              {editingUser && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
                  <div className="glass-effect rounded-2xl p-8 w-full max-w-md">
                    <h3 className="text-xl font-bold mb-4">Change Password for {editingUser.nickname}</h3>
                    <input type="password" placeholder="New Password" value={userPassword} onChange={e => setUserPassword(e.target.value)} className="w-full border rounded px-3 py-2 bg-transparent text-white mb-4" />
                    <div className="flex space-x-4">
                      <button onClick={() => changeUserPassword(editingUser.id, userPassword)} className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium">Save</button>
                      <button onClick={() => setEditingUser(null)} className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium">Cancel</button>
                    </div>
                  </div>
                </div>
              )}
              {/* Edit Balance Modal */}
              {editingBalanceUser && (
                <div className="fixed z-50 flex items-center justify-center bg-black/80 inset-0">
                  <div className="glass-effect rounded-2xl p-8 w-full max-w-md">
                    <h3 className="text-xl font-bold mb-4">Edit Balance for {editingBalanceUser.nickname}</h3>
                    <div className="space-y-4">
                      <input type="number" placeholder="BTC" value={balanceForm.btc} onChange={e => setBalanceForm(f => ({ ...f, btc: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white" />
                      <input type="number" placeholder="ETH" value={balanceForm.eth} onChange={e => setBalanceForm(f => ({ ...f, eth: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white" />
                      <input type="number" placeholder="USDT" value={balanceForm.usdt} onChange={e => setBalanceForm(f => ({ ...f, usdt: e.target.value }))} className="w-full border rounded px-3 py-2 bg-transparent text-white" />
                    </div>
                    <div className="flex space-x-4 mt-6">
                      <button onClick={saveBalance} className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium">Save</button>
                      <button onClick={() => setEditingBalanceUser(null)} className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium">Cancel</button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </main>
  );
} 