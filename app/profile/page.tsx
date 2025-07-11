"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Camera, User, Mail, LogOut, Edit2, Zap } from "lucide-react";
import { FaDiscord } from "react-icons/fa";
import LoadingSpinner from "@/components/LoadingSpinner";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

export default function ProfilePage() {
  const {
    user,
    logout,
    updateProfile,
    generate2FASecret,
    enable2FA,
    verify2FACode,
  } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [editMode, setEditMode] = useState(false);
  // Локальний стан лише для редагування
  const [form, setForm] = useState({
    firstName: "",
    lastName: "",
    email: "",
    nickname: "",
    bio: "",
    avatar: "",
  });
  const [avatarPreview, setAvatarPreview] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [show2FA, setShow2FA] = useState(false);
  const [qrData, setQrData] = useState<{
    secret: string;
    otpauth: string;
    qr: string;
  } | null>(null);
  const [twofaCode, setTwofaCode] = useState("");
  const [twofaStatus, setTwofaStatus] = useState<string | null>(null);
  const [discordStatus, setDiscordStatus] = useState<string | null>(null);
  const [discordLoading, setDiscordLoading] = useState(false);
  const [processedCode, setProcessedCode] = useState<string | null>(null);

  // Скидаємо форму при виході з editMode або при оновленні user
  useEffect(() => {
    if (editMode && user) {
      setForm({
        firstName: user.firstName || "",
        lastName: user.lastName || "",
        email: user.email || "",
        nickname: user.nickname || "",
        bio: user.bio || "",
        avatar: user.avatar || "",
      });
      setAvatarPreview(user.avatar || "");
    }
  }, [editMode, user]);

  // Обробка Discord OAuth callback
  useEffect(() => {
    const code = searchParams.get("code");
    if (code && !processedCode) {
      setProcessedCode(code); // Позначаємо код як оброблений
      setDiscordLoading(true);
      setDiscordStatus("Connecting Discord...");
      // Отримати токен Supabase з localStorage (знаходимо ключ, який починається з sb- і закінчується -auth-token)
      let token = null;
      for (const key in window.localStorage) {
        if (key.startsWith("sb-") && key.endsWith("-auth-token")) {
          try {
            const val = JSON.parse(window.localStorage.getItem(key) || "{}");
            token = val.access_token;
            break;
          } catch {}
        }
      }

      if (!token) {
        setDiscordStatus("Error: Authorization token not found");
        setDiscordLoading(false);
        return;
      }

      fetch("/api/discord", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ code }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.success) {
            setDiscordStatus("Discord successfully connected!");
            // Очистити URL від code параметра
            window.history.replaceState(
              {},
              document.title,
              window.location.pathname,
            );
            setProcessedCode(null); // Скинути стан для можливості повторного підключення
          } else {
            setDiscordStatus(`Error: ${data.message}`);
            // Якщо помилка "Code already used", очистити URL і скинути стан
            if (data.message === "Code already used") {
              window.history.replaceState(
                {},
                document.title,
                window.location.pathname,
              );
              setProcessedCode(null);
            }
          }
        })
        .catch((error) => {
          console.error("Failed to load Fetch:", error);
          setDiscordStatus("Discord connection error");
        })
        .finally(() => {
          setDiscordLoading(false);
        });
    } else if (!code) {
      // Якщо немає code в URL, скинути стан
      setProcessedCode(null);
    }
  }, [searchParams, processedCode]);

  if (!user) {
    return <LoadingSpinner />;
  }

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleAvatarChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => {
        setAvatarPreview(ev.target?.result as string);
        setForm((prev) => ({ ...prev, avatar: ev.target?.result as string }));
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSave = async () => {
    setError("");
    setMessage("");
    const result = await updateProfile(form);
    if (result.success) {
      setMessage("Profile updated!");
      setEditMode(false);
    } else {
      setError(
        "message" in result
          ? (result as any).message
          : "Failed to update profile",
      );
    }
  };

  const referralLink =
    typeof window !== "undefined" && user
      ? `${window.location.origin}/register?ref=${user.id}`
      : "";

  // Функція для підключення Discord через кастомний OAuth
  const handleConnectDiscord = () => {
    const clientId = "1392655682289008714";
    const redirectUri = `${window.location.origin}/profile`;
    const scope = "identify";
    const discordOAuthUrl = `https://discord.com/oauth2/authorize?client_id=${clientId}&redirect_uri=${encodeURIComponent(redirectUri)}&response_type=code&scope=${scope}`;
    window.location.href = discordOAuthUrl;
  };

  return (
    <main className="min-h-screen relative">
      <PurpleSpaceBackground />
      <div className="min-h-screen flex items-center justify-center pt-24 pb-12 px-2">
        <div className="w-full max-w-2xl glass-effect rounded-2xl shadow-2xl p-8 flex flex-col items-center">
          {/* Аватар + кнопка зміни */}
          <div className="relative group mb-6">
            <img
              src={
                editMode
                  ? avatarPreview || "/default-avatar.png"
                  : user.avatar || "/default-avatar.png"
              }
              alt="Avatar"
              className="w-32 h-32 rounded-full object-cover border-4 border-purple-500 shadow-lg group-hover:shadow-2xl transition-all duration-200"
            />

            {editMode && (
              <>
                <input
                  type="file"
                  accept="image/*"
                  className="absolute top-0 left-0 w-32 h-32 opacity-0 cursor-pointer"
                  onChange={handleAvatarChange}
                  title="Change avatar"
                />

                <div className="absolute bottom-2 right-2 bg-purple-600 p-2 rounded-full shadow-lg flex items-center justify-center">
                  <Camera className="w-5 h-5 text-white" />
                </div>
              </>
            )}
          </div>
          {/* Інфо */}
          <div className="w-full flex flex-col items-center mb-6">
            <div className="flex items-center space-x-2 mb-1">
              <User className="w-5 h-5 text-purple-400" />
              {editMode ? (
                <input
                  type="text"
                  name="firstName"
                  value={form.firstName}
                  onChange={handleInputChange}
                  className="bg-transparent border-b border-purple-400 text-white text-lg px-2 focus:outline-none w-32 text-center"
                  placeholder="First Name"
                />
              ) : (
                <span className="text-white text-xl font-bold">
                  {user.firstName}
                </span>
              )}
              {editMode ? (
                <input
                  type="text"
                  name="lastName"
                  value={form.lastName}
                  onChange={handleInputChange}
                  className="bg-transparent border-b border-purple-400 text-white text-lg px-2 focus:outline-none w-32 text-center"
                  placeholder="Last Name"
                />
              ) : (
                <span className="text-white text-xl font-bold">
                  {user.lastName}
                </span>
              )}
            </div>
            <div className="flex items-center space-x-2 mb-1">
              <Mail className="w-4 h-4 text-purple-400" />
              <span className="text-gray-300 text-sm">{user.email}</span>
            </div>
            <div className="flex items-center space-x-2 mb-1">
              <Zap className="w-4 h-4 text-yellow-400" />
              <span className="text-yellow-300 text-lg font-semibold">
                {user.balance?.spark ?? 0} SPARK
              </span>
              <span className="text-green-400 text-lg font-semibold">
                ${user.balance?.usdt ?? 0} USDT
              </span>
            </div>
            <div className="flex items-center space-x-2 mb-1">
              <span className="text-gray-400 text-sm italic">
                {user.nickname}
              </span>
            </div>
            <div className="w-full text-center text-gray-400 text-sm mt-2">
              {editMode ? (
                <textarea
                  name="bio"
                  value={form.bio}
                  onChange={handleInputChange}
                  className="bg-transparent border-b border-purple-400 text-white px-2 focus:outline-none w-full text-center resize-none"
                  placeholder="Bio"
                  rows={2}
                />
              ) : (
                <span>{user.bio}</span>
              )}
            </div>
          </div>
          {/* Кнопки */}
          <div className="flex space-x-4 mb-8">
            {editMode ? (
              <>
                <button
                  className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow"
                  onClick={handleSave}
                  type="button"
                >
                  Save
                </button>
                <button
                  className="border border-white text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 bg-transparent"
                  onClick={() => setEditMode(false)}
                  type="button"
                >
                  Cancel
                </button>
              </>
            ) : (
              <>
                <button
                  className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow flex items-center space-x-2"
                  onClick={() => setEditMode(true)}
                  type="button"
                >
                  <Edit2 className="w-4 h-4" />
                  <span>Edit</span>
                </button>
                <button
                  className="border border-white text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 bg-transparent flex items-center space-x-2"
                  onClick={() => {
                    logout();
                    router.push("/");
                  }}
                  type="button"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Go out</span>
                </button>
              </>
            )}
          </div>
          {/* Реферальний блок */}
          <div className="w-full mt-4">
            <div className="bg-gradient-to-r from-purple-700 via-purple-500 to-purple-700 rounded-xl p-4 shadow-lg flex flex-col md:flex-row items-center justify-between w-full">
              <div className="flex-1 flex flex-col items-center md:items-start w-full">
                <span className="text-white font-bold text-lg mb-1 flex items-center">
                  <Zap className="w-5 h-5 mr-2 text-yellow-300" />
                  Your Referral Link
                </span>
                <div className="flex items-center w-full bg-black/40 rounded-lg px-3 py-2 focus-within:ring-2 focus-within:ring-purple-300 transition-all">
                  <span className="text-purple-200 text-xl mr-2">🔗</span>
                  <input
                    type="text"
                    readOnly
                    value={referralLink}
                    className="w-full bg-transparent outline-none border-none text-white text-xs placeholder-purple-300 focus:placeholder-purple-100 transition-all"
                    onFocus={(e) => e.target.select()}
                  />

                  <button
                    onClick={() => {
                      navigator.clipboard.writeText(referralLink);
                      setCopied(true);
                      setTimeout(() => setCopied(false), 1500);
                    }}
                    className="ml-2 p-2 rounded hover:bg-purple-600 transition-colors text-white text-lg focus:outline-none focus:ring-2 focus:ring-purple-300"
                    title="Copy link"
                  >
                    {copied ? (
                      <span className="text-green-300">✔️</span>
                    ) : (
                      <span>📋</span>
                    )}
                  </button>
                </div>
              </div>
              <button
                onClick={() => setShowModal(true)}
                className="ml-0 md:ml-6 mt-4 md:mt-0 bg-white/10 hover:bg-white/20 text-purple-200 px-4 py-2 rounded-lg font-medium border border-purple-400 transition-all duration-200 shadow"
              >
                What is this?
              </button>
            </div>
          </div>
          {/* 2FA секція */}
          <div className="w-full mt-8">
            <div className="glass-effect rounded-xl p-6 flex flex-col items-center mb-4 relative overflow-hidden">
              <div className="flex items-center mb-2">
                <span className="text-2xl mr-2">🔒</span>
                <span className="text-lg font-bold text-white">2FA Захист</span>
              </div>
              <button
                className="spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 shadow mt-2 blur-sm opacity-60 pointer-events-none"
                disabled
                type="button"
              >
                Увімкнути 2FA
              </button>
              {/* Overlay з надписом soon */}
              <div className="absolute inset-0 flex flex-col items-center justify-center z-10">
                <span
                  className="bg-black/60 text-white text-sm font-bold px-4 py-1 rounded-full shadow-lg tracking-widest uppercase"
                  style={{ letterSpacing: "0.2em" }}
                >
                  soon
                </span>
              </div>
            </div>
          </div>
          {/* Discord секція */}
          <div className="w-full mt-8">
            <div className="glass-effect rounded-xl p-6 flex flex-col items-center mb-4">
              <div className="flex items-center mb-2">
                <FaDiscord className="text-indigo-400 text-2xl mr-2" />

                <span className="text-lg font-bold text-white">Discord</span>
              </div>
              {discordStatus && (
                <div
                  className={`mb-2 text-sm ${discordStatus.includes("success") ? "text-green-400" : "text-yellow-300"}`}
                >
                  {discordStatus}
                </div>
              )}
              {user?.discord_id ? (
                <div className="flex flex-col items-center">
                  <span className="text-green-400 font-semibold mb-1">
                    Connected
                  </span>
                  {user.discord_avatar && (
                    <img
                      src={`https://cdn.discordapp.com/avatars/${user.discord_id}/${user.discord_avatar}.png`}
                      alt="Discord avatar"
                      className="w-16 h-16 rounded-full mb-2 border-2 border-indigo-400"
                    />
                  )}
                  <span className="text-gray-300 text-sm">
                    ID: {user.discord_id}
                  </span>
                  {user.discord_username && (
                    <span className="text-gray-400 text-sm">
                      {user.discord_username}
                    </span>
                  )}
                  <button
                    className="mt-3 px-4 py-1 rounded bg-red-600 hover:bg-red-700 text-white text-xs font-medium transition-all duration-200"
                    onClick={async () => {
                      await fetch("/api/discord", { method: "DELETE" });
                      window.location.reload();
                    }}
                    type="button"
                  >
                    Unlink Discord
                  </button>
                </div>
              ) : (
                <button
                  className="bg-indigo-600 hover:bg-indigo-700 text-white px-6 py-2 rounded-lg font-medium flex items-center space-x-2 transition-all duration-200 shadow mt-2 disabled:opacity-60"
                  onClick={handleConnectDiscord}
                  type="button"
                  disabled={discordLoading}
                >
                  <FaDiscord className="text-xl" />
                  <span>Connect Discord</span>
                </button>
              )}
            </div>
          </div>
          {/* Модальне вікно про реферальну систему */}
          {showModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 animate-fade-in">
              <div className="bg-gradient-to-br from-purple-900 via-black to-purple-800 rounded-2xl p-8 w-full max-w-lg shadow-2xl relative scale-95 animate-[fadeInScale_0.3s_ease]">
                <button
                  onClick={() => setShowModal(false)}
                  className="absolute top-3 right-3 text-purple-300 hover:text-white text-2xl"
                >
                  ×
                </button>
                <div className="flex flex-col items-center">
                  {/* Анімація блискавки */}
                  <div className="mb-4 animate-bounce">
                    <span className="text-6xl">⚡</span>
                  </div>
                  <h2 className="text-2xl font-bold text-purple-200 mb-2">
                    Referral System
                  </h2>
                  <p className="text-gray-200 text-center mb-4">
                    Invite friends and earn SPARK!
                    <br />
                    Share your unique link. When a friend registers, they get{" "}
                    <b>10 SPARK</b>, and you receive{" "}
                    <b>5% of their mined SPARK</b> forever!
                  </p>
                  {/* Анімація друзів */}
                  <div className="flex space-x-4 mb-4">
                    <span className="text-4xl animate-pulse">🧑‍💻</span>
                    <span className="text-4xl animate-pulse delay-200">👩‍🚀</span>
                    <span className="text-4xl animate-pulse delay-400">🧑‍🎤</span>
                  </div>
                  <div className="bg-black/30 rounded-lg p-4 text-purple-100 text-sm w-full">
                    <ul className="list-disc pl-5">
                      <li>Share your link with friends.</li>
                      <li>They receive 10 SPARK upon registration.</li>
                      <li>You get 5% of their SPARK mining.</li>
                      <li>More friends means more passive income!</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}
