"use client";
import { useAuth } from "@/contexts/AuthContext";
import Link from "next/link";
import { useState, useEffect } from "react";
import { coinService, Coin } from "@/lib/coins";
import { authService } from "@/lib/auth";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

export default function AdminPage() {
  const { user, updateProfile } = useAuth();
  const isAdmin = user && user.role === "admin";
  const [tab, setTab] = useState<"coins" | "users">("coins");

  // Coins state
  const [coins, setCoins] = useState<Coin[]>([]);
  const [showCoinModal, setShowCoinModal] = useState(false);
  const [editingCoin, setEditingCoin] = useState<Coin | null>(null);
  const [coinForm, setCoinForm] = useState({
    symbol: "",
    name: "",
    icon: "",
    price: "",
    change: "",
    description: "",
    link: "",
    image: "",
  });
  const [coinMessage, setCoinMessage] = useState<string | null>(null);
  const [coinLoading, setCoinLoading] = useState(false);

  // Users state
  const [users, setUsers] = useState<any[]>([]);
  const [editingUser, setEditingUser] = useState<any | null>(null);
  const [userPassword, setUserPassword] = useState("");
  const [editingBalanceUser, setEditingBalanceUser] = useState<any | null>(
    null,
  );
  const [balanceForm, setBalanceForm] = useState({
    btc: "",
    eth: "",
    usdt: "",
  });

  // Load coins and users
  useEffect(() => {
    coinService.getCoins().then(setCoins);
    (async () => {
      const res = await authService.getAllProfiles?.();
      if (res && res.users) setUsers(res.users);
    })();
  }, [showCoinModal, editingUser]);

  // Показуємо завантаження, якщо користувач не авторизований
  if (!user) {
    return <LoadingSpinner data-oid="rlr3_ni" />;
  }

  // Coin handlers
  const openAddCoin = () => {
    setEditingCoin(null);
    setCoinForm({
      symbol: "",
      name: "",
      icon: "",
      price: "",
      change: "",
      description: "",
      link: "",
      image: "",
    });
    setShowCoinModal(true);
  };
  const openEditCoin = (coin: Coin) => {
    setEditingCoin(coin);
    setCoinForm({
      symbol: coin.symbol,
      name: coin.name,
      icon: coin.icon,
      price: String(coin.price),
      change: String(coin.change),
      description: coin.description || "",
      link: coin.link || "",
      image: coin.image || "",
    });
    setShowCoinModal(true);
  };
  const handleCoinImage = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => {
        setCoinForm((f) => ({ ...f, image: ev.target?.result as string }));
      };
      reader.readAsDataURL(file);
    }
  };
  const saveCoin = async () => {
    setCoinMessage(null);
    // Валідація
    if (
      !coinForm.symbol.trim() ||
      !coinForm.name.trim() ||
      !coinForm.price.trim()
    ) {
      setCoinMessage("Symbol, Name та Price — обовʼязкові!");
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
      setCoinMessage("Coin successfully saved!");
      setShowCoinModal(false);
      setCoins(await coinService.getCoins());
    } else {
      setCoinMessage("Error saving coin!");
    }
  };
  const deleteCoin = async (id: string) => {
    await coinService.deleteCoin(Number(id));
    const updatedCoins = await coinService.getCoins();
    setCoins(updatedCoins);
  };

  // User handlers
  const banUser = async (id: string) => {
    const all = users.map((u) =>
      u.id === id ? { ...u, isBanned: !u.isBanned } : u,
    );
    // Оновлюємо користувача в Supabase
    const userToUpdate = all.find((u) => u.id === id);
    if (userToUpdate) {
      await authService.updateProfile(id, { isBanned: userToUpdate.isBanned });
    }
    setUsers(all);
  };
  const deleteUser = async (id: string) => {
    const all = users.filter((u) => u.id !== id);
    // Видаляємо користувача з Supabase
    // await authService.deleteUser(id); // Якщо є така функція
    setUsers(all);
  };
  const changeUserPassword = (id: string, password: string) => {
    // For demo: just update password in localStorage
    const all = users.map((u) => (u.id === id ? { ...u, password } : u));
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
    setUsers(
      users.map((u) =>
        u.id === editingBalanceUser.id
          ? {
              ...u,
              balance: {
                btc: Number(balanceForm.btc),
                eth: Number(balanceForm.eth),
                usdt: Number(balanceForm.usdt),
              },
            }
          : u,
      ),
    );
    setEditingBalanceUser(null);
  };

  if (!isAdmin) {
    return (
      <main className="min-h-screen" data-oid="4nlmd_b">
        <div className="h-24" data-oid="9vngdr:"></div>
        <div className="max-w-2xl mx-auto p-6" data-oid="ji1otii">
          <div
            className="glass-effect rounded-2xl shadow-2xl p-8 text-white text-center"
            data-oid="xeqr.b3"
          >
            <h1
              className="text-2xl font-bold mb-4 text-red-400"
              data-oid="j79d602"
            >
              Access denied
            </h1>
            <p className="mb-4 text-gray-300" data-oid="lx0su36">
              You do not have permission to view this page.
            </p>
            <Link
              href="/"
              className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200"
              data-oid="zg2f5kk"
            >
              Go Home
            </Link>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen relative" data-oid="y10pd2s">
      <PurpleSpaceBackground data-oid="7-4rfme" />
      <div className="h-24" data-oid="fud78-t"></div>
      <div className="max-w-5xl mx-auto p-6" data-oid="h60:upx">
        <div
          className="glass-effect rounded-2xl shadow-2xl p-8 text-white"
          data-oid="-ctr.-z"
        >
          <div className="flex space-x-4 mb-8" data-oid="wehwako">
            <button
              onClick={() => setTab("coins")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${tab === "coins" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
              data-oid="3swsxso"
            >
              Coins
            </button>
            <button
              onClick={() => setTab("users")}
              className={`px-6 py-2 rounded-lg font-bold transition-all duration-200 ${tab === "users" ? "spark-gradient text-white" : "bg-white/10 text-gray-300 hover:bg-white/20"}`}
              data-oid="yuum6te"
            >
              Users
            </button>
          </div>

          {/* Coins Tab */}
          {tab === "coins" && (
            <div data-oid="i45pxhf">
              <div
                className="flex justify-between items-center mb-4"
                data-oid="tkh8k::"
              >
                <h2 className="text-2xl font-bold" data-oid="06i0m_8">
                  Coins
                </h2>
                <button
                  onClick={openAddCoin}
                  className="spark-gradient spark-gradient-hover text-white px-4 py-2 rounded-lg font-medium"
                  data-oid="ueefsi:"
                >
                  Add Coin
                </button>
              </div>
              <table
                className="w-full text-left text-white mb-8"
                data-oid="ujf5vpi"
              >
                <thead data-oid="p0v1d-7">
                  <tr className="border-b border-white/10" data-oid="i:9mg6f">
                    <th className="py-2" data-oid="2we0_te">
                      Icon
                    </th>
                    <th className="py-2" data-oid="6hmns84">
                      Symbol
                    </th>
                    <th className="py-2" data-oid="jo4qh4.">
                      Name
                    </th>
                    <th className="py-2" data-oid="vk:69al">
                      Price
                    </th>
                    <th className="py-2" data-oid="rtebovx">
                      Change
                    </th>
                    <th className="py-2" data-oid="14k2ad-">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody data-oid="1_fxi:x">
                  {coins.map((coin) => (
                    <tr
                      key={coin.id}
                      className="border-b border-white/5 hover:bg-white/5 transition"
                      data-oid="w45gtwf"
                    >
                      <td className="py-3 text-2xl" data-oid="21-zcm.">
                        {coin.image ? (
                          <img
                            src={coin.image}
                            alt={coin.symbol}
                            className="w-8 h-8 rounded-full object-cover border inline-block align-middle"
                            data-oid="nm0lung"
                          />
                        ) : (
                          coin.icon
                        )}
                      </td>
                      <td className="py-3" data-oid="jipz_ys">
                        {coin.symbol}
                      </td>
                      <td className="py-3" data-oid="xkrg0w7">
                        {coin.name}
                      </td>
                      <td className="py-3" data-oid="j59vv3r">
                        ${coin.price}
                      </td>
                      <td
                        className={`py-3 ${coin.change >= 0 ? "text-green-400" : "text-red-400"}`}
                        data-oid="g4n9:1q"
                      >
                        {coin.change > 0 ? "+" : ""}
                        {coin.change}%
                      </td>
                      <td className="py-3 space-x-2" data-oid="2ofjl1_">
                        <button
                          onClick={() => openEditCoin(coin)}
                          className="bg-white/10 hover:bg-white/20 text-white px-3 py-1 rounded"
                          data-oid="o56_k:4"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() => deleteCoin(coin.id)}
                          className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded"
                          data-oid="uiwgacs"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {/* Coin Modal */}
              {showCoinModal && (
                <div
                  className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
                  data-oid="e35f_2q"
                >
                  <div
                    className="glass-effect rounded-2xl p-8 w-full max-w-md shadow-2xl"
                    style={{
                      position: "fixed",
                      top: "120%",
                      left: "50%",
                      transform: "translate(-50%, -50%)",
                      zIndex: 100,
                    }}
                    data-oid="ulrwepx"
                  >
                    <h3 className="text-xl font-bold mb-4" data-oid="ks.04xi">
                      {editingCoin ? "Edit Coin" : "Add Coin"}
                    </h3>
                    <div
                      className="text-xs text-gray-400 mb-4"
                      data-oid="0rm5phq"
                    >
                      <b data-oid="j_hjwq0">Test data:</b>
                      <br data-oid="3dj-zvs" />
                      Symbol:{" "}
                      <span className="text-white" data-oid="xo6j1nj">
                        TEST
                      </span>
                      <br data-oid="flsibt9" />
                      Name:{" "}
                      <span className="text-white" data-oid="0ivgdo2">
                        Test Token
                      </span>
                      <br data-oid="l8bjm3e" />
                      Icon:{" "}
                      <span className="text-white" data-oid="7etwb.1">
                        🧪
                      </span>
                      <br data-oid="xg8d_93" />
                      Price:{" "}
                      <span className="text-white" data-oid="p7o935y">
                        1
                      </span>
                      <br data-oid="inq:st5" />
                      Change:{" "}
                      <span className="text-white" data-oid="nc1.ev2">
                        0
                      </span>
                      <br data-oid="5-wyuc8" />
                      Description:{" "}
                      <span className="text-white" data-oid="gg_31nb">
                        This is a test token for demo purposes.
                      </span>
                      <br data-oid=":ba4oi8" />
                      Link:{" "}
                      <span className="text-white" data-oid="rmamu5t">
                        https://test-token.com
                      </span>
                      <br data-oid="o8tbkkw" />
                      Image:{" "}
                      <span className="text-white" data-oid="fg8y1k:">
                        (upload any image)
                      </span>
                    </div>
                    <input
                      type="text"
                      placeholder="Symbol"
                      value={coinForm.symbol}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, symbol: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="rlahrre"
                    />

                    <input
                      type="text"
                      placeholder="Name"
                      value={coinForm.name}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, name: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="yebsh6t"
                    />

                    <input
                      type="text"
                      placeholder="Icon (emoji)"
                      value={coinForm.icon}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, icon: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="fk:lj8y"
                    />

                    <input
                      type="number"
                      placeholder="Price"
                      value={coinForm.price}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, price: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="ft84z04"
                    />

                    <input
                      type="number"
                      placeholder="Change (%)"
                      value={coinForm.change}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, change: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="byup:c4"
                    />

                    <input
                      type="text"
                      placeholder="Description"
                      value={coinForm.description}
                      onChange={(e) =>
                        setCoinForm((f) => ({
                          ...f,
                          description: e.target.value,
                        }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="nzvgfp5"
                    />

                    <input
                      type="text"
                      placeholder="Link"
                      value={coinForm.link}
                      onChange={(e) =>
                        setCoinForm((f) => ({ ...f, link: e.target.value }))
                      }
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-2"
                      data-oid="13rzk.0"
                    />

                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleCoinImage}
                      className="w-full mb-2"
                      data-oid="orzyfi3"
                    />

                    {coinMessage && (
                      <div className="text-red-400 mb-2" data-oid="0si0dk8">
                        {coinMessage}
                      </div>
                    )}
                    <div className="flex space-x-4 mt-4" data-oid="i4-96bn">
                      <button
                        onClick={saveCoin}
                        disabled={coinLoading}
                        className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium disabled:opacity-60"
                        data-oid="kbti9rp"
                      >
                        {editingCoin ? "Save" : "Add"}
                      </button>
                      <button
                        onClick={() => setShowCoinModal(false)}
                        className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium"
                        data-oid="flj2.z0"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Users Tab */}
          {tab === "users" && (
            <div data-oid="s-jkkly">
              <h2 className="text-2xl font-bold mb-4" data-oid="tzff7rk">
                Users
              </h2>
              <table
                className="w-full text-left text-white mb-8"
                data-oid="ye4.drh"
              >
                <thead data-oid="uifo6hx">
                  <tr className="border-b border-white/10" data-oid="0_u0ndw">
                    <th className="py-2 px-4" data-oid="2:cuotg">
                      Email
                    </th>
                    <th className="py-2 px-4" data-oid="0tl0eeo">
                      Nickname
                    </th>
                    <th className="py-2 px-4" data-oid="ifmbg43">
                      Status
                    </th>
                    <th className="py-2 px-4" data-oid="35ea3h-">
                      Balance
                    </th>
                    <th className="py-2 px-4" data-oid="4-l5-rj">
                      Joined
                    </th>
                    <th className="py-2 px-4" data-oid=":63wa66">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody data-oid="gi779b-">
                  {users.map((u) => (
                    <tr
                      key={u.id}
                      className="border-b border-white/5 hover:bg-white/5 transition"
                      data-oid="48ejjil"
                    >
                      <td className="py-3 px-4" data-oid="x7s6ejf">
                        {u.email}
                      </td>
                      <td className="py-3 px-4" data-oid=":6-9ruc">
                        {u.nickname}
                      </td>
                      <td className="py-3 px-4" data-oid="egjq-3m">
                        {u.isBanned ? (
                          <span className="text-red-400" data-oid="ny7ngb1">
                            Banned
                          </span>
                        ) : (
                          <span className="text-green-400" data-oid="_nyx-xs">
                            Active
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4" data-oid="875tt:i">
                        BTC: {u.balance.btc}, ETH: {u.balance.eth}, USDT:{" "}
                        {u.balance.usdt}
                      </td>
                      <td className="py-3 px-4" data-oid="r52bkde">
                        {u.joinDate
                          ? new Date(u.joinDate).toLocaleDateString()
                          : "-"}
                      </td>
                      <td className="py-3 px-4 space-x-4" data-oid="paxgdbf">
                        <button
                          onClick={() => banUser(u.id)}
                          className="bg-yellow-600 hover:bg-yellow-700 text-white px-3 py-1 rounded"
                          data-oid="w_jctsy"
                        >
                          {u.isBanned ? "Unban" : "Ban"}
                        </button>
                        <button
                          onClick={() => setEditingUser(u)}
                          className="bg-white/10 hover:bg-white/20 text-white px-3 py-1 rounded"
                          data-oid="u90--97"
                        >
                          Change Password
                        </button>
                        <button
                          onClick={() => openEditBalance(u)}
                          className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded"
                          data-oid="arb5we3"
                        >
                          Edit Balance
                        </button>
                        <button
                          onClick={() => deleteUser(u.id)}
                          className="bg-red-600 hover:bg-red-700 text-white px-3 py-1 rounded"
                          data-oid="1.m9swi"
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {/* Change Password Modal */}
              {editingUser && (
                <div
                  className="fixed inset-0 z-50 flex items-center justify-center bg-black/60"
                  data-oid="j4o_ui1"
                >
                  <div
                    className="glass-effect rounded-2xl p-8 w-full max-w-md"
                    data-oid="-ui.yw5"
                  >
                    <h3 className="text-xl font-bold mb-4" data-oid="hmsosmf">
                      Change Password for {editingUser.nickname}
                    </h3>
                    <input
                      type="password"
                      placeholder="New Password"
                      value={userPassword}
                      onChange={(e) => setUserPassword(e.target.value)}
                      className="w-full border rounded px-3 py-2 bg-transparent text-white mb-4"
                      data-oid="5tf5w2e"
                    />

                    <div className="flex space-x-4" data-oid="r91wjux">
                      <button
                        onClick={() =>
                          changeUserPassword(editingUser.id, userPassword)
                        }
                        className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium"
                        data-oid="kd_mozu"
                      >
                        Save
                      </button>
                      <button
                        onClick={() => setEditingUser(null)}
                        className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium"
                        data-oid="a-90ru1"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              )}
              {/* Edit Balance Modal */}
              {editingBalanceUser && (
                <div
                  className="fixed z-50 flex items-center justify-center bg-black/80 inset-0"
                  data-oid="s2332lm"
                >
                  <div
                    className="glass-effect rounded-2xl p-8 w-full max-w-md"
                    data-oid="s7nhb0x"
                  >
                    <h3 className="text-xl font-bold mb-4" data-oid="fj.yb_f">
                      Edit Balance for {editingBalanceUser.nickname}
                    </h3>
                    <div className="space-y-4" data-oid="wq5d9ok">
                      <input
                        type="number"
                        placeholder="BTC"
                        value={balanceForm.btc}
                        onChange={(e) =>
                          setBalanceForm((f) => ({ ...f, btc: e.target.value }))
                        }
                        className="w-full border rounded px-3 py-2 bg-transparent text-white"
                        data-oid="wn1rw3w"
                      />

                      <input
                        type="number"
                        placeholder="ETH"
                        value={balanceForm.eth}
                        onChange={(e) =>
                          setBalanceForm((f) => ({ ...f, eth: e.target.value }))
                        }
                        className="w-full border rounded px-3 py-2 bg-transparent text-white"
                        data-oid="-9s9.fw"
                      />

                      <input
                        type="number"
                        placeholder="USDT"
                        value={balanceForm.usdt}
                        onChange={(e) =>
                          setBalanceForm((f) => ({
                            ...f,
                            usdt: e.target.value,
                          }))
                        }
                        className="w-full border rounded px-3 py-2 bg-transparent text-white"
                        data-oid="z_c1xcw"
                      />
                    </div>
                    <div className="flex space-x-4 mt-6" data-oid="crhvmcz">
                      <button
                        onClick={saveBalance}
                        className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium"
                        data-oid="9-p74hk"
                      >
                        Save
                      </button>
                      <button
                        onClick={() => setEditingBalanceUser(null)}
                        className="bg-white/10 hover:bg-white/20 text-white px-6 py-2 rounded-lg font-medium"
                        data-oid="1rcn5wb"
                      >
                        Cancel
                      </button>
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
