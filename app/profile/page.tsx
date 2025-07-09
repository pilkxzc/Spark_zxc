"use client";
import { useAuth } from "@/contexts/AuthContext";
import { useRouter } from "next/navigation";
import Header from "@/components/Header";
import { useEffect, useState } from "react";

export default function ProfilePage() {
  const { user, logout, updateProfile } = useAuth();
  const router = useRouter();
  const [editMode, setEditMode] = useState(false);
  const [form, setForm] = useState({
    firstName: user?.firstName || "",
    lastName: user?.lastName || "",
    email: user?.email || "",
    nickname: user?.nickname || "",
    bio: user?.bio || "",
    avatar: user?.avatar || "",
  });
  const [avatarPreview, setAvatarPreview] = useState(user?.avatar || "");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user && typeof window !== "undefined") {
      router.push("/");
    }
  }, [user, router]);

  if (!user) {
    return <div>Redirecting...</div>;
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
      setError(result.message);
    }
  };

  return (
    <main className="min-h-screen">
      <Header onOpenAuth={() => {}} />
      <div className="max-w-xl mx-auto pt-24 p-6 glass-effect rounded-2xl shadow text-white">
        <h1 className="text-2xl font-bold mb-4">Profile</h1>
        {message && <div className="text-green-400 mb-2">{message}</div>}
        {error && <div className="text-red-400 mb-2">{error}</div>}
        <div className="flex flex-col items-center mb-6">
          <div className="relative w-24 h-24 mb-2">
            <img
              src={avatarPreview || "/default-avatar.png"}
              alt="Avatar"
              className="w-24 h-24 rounded-full object-cover border"
            />

            {editMode && (
              <input
                type="file"
                accept="image/*"
                className="absolute top-0 left-0 w-24 h-24 opacity-0 cursor-pointer"
                onChange={handleAvatarChange}
                title="Change avatar"
              />
            )}
          </div>
          <div className="text-gray-300">{user.email}</div>
        </div>
        {editMode ? (
          <div className="space-y-4 mb-6">
            <div className="bg-white bg-opacity-5 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center sm:space-x-4">
              <label className="block text-sm font-medium w-32 text-gray-300 mb-2 sm:mb-0">
                First Name
              </label>
              <input
                type="text"
                name="firstName"
                value={form.firstName}
                onChange={handleInputChange}
                className="flex-1 border rounded px-3 py-2 bg-transparent text-white"
              />
            </div>
            <div className="bg-white bg-opacity-5 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center sm:space-x-4">
              <label className="block text-sm font-medium w-32 text-gray-300 mb-2 sm:mb-0">
                Last Name
              </label>
              <input
                type="text"
                name="lastName"
                value={form.lastName}
                onChange={handleInputChange}
                className="flex-1 border rounded px-3 py-2 bg-transparent text-white"
              />
            </div>
            <div className="bg-white bg-opacity-5 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center sm:space-x-4">
              <label className="block text-sm font-medium w-32 text-gray-300 mb-2 sm:mb-0">
                Nickname
              </label>
              <input
                type="text"
                name="nickname"
                value={form.nickname}
                onChange={handleInputChange}
                className="flex-1 border rounded px-3 py-2 bg-transparent text-white"
              />
            </div>
            <div className="bg-white bg-opacity-5 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center sm:space-x-4">
              <label className="block text-sm font-medium w-32 text-gray-300 mb-2 sm:mb-0">
                Bio
              </label>
              <textarea
                name="bio"
                value={form.bio}
                onChange={handleInputChange}
                className="flex-1 border rounded px-3 py-2 bg-transparent text-white"
                rows={3}
              />
            </div>
            <button
              className="w-full spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 mt-2"
              onClick={handleSave}
              type="button"
            >
              Save Changes
            </button>
            <button
              className="w-full border border-white text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 bg-transparent mt-2"
              onClick={() => setEditMode(false)}
              type="button"
            >
              Cancel
            </button>
          </div>
        ) : (
          <div>
            <div className="space-y-4 mb-6">
              <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-4 bg-white bg-opacity-5 rounded-lg p-4">
                <span className="font-medium w-32 text-gray-300">
                  First Name:
                </span>
                <span className="text-white text-lg">{user.firstName}</span>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-4 bg-white bg-opacity-5 rounded-lg p-4">
                <span className="font-medium w-32 text-gray-300">
                  Last Name:
                </span>
                <span className="text-white text-lg">{user.lastName}</span>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-4 bg-white bg-opacity-5 rounded-lg p-4">
                <span className="font-medium w-32 text-gray-300">
                  Nickname:
                </span>
                <span className="text-white text-lg">{user.nickname}</span>
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-4 bg-white bg-opacity-5 rounded-lg p-4">
                <span className="font-medium w-32 text-gray-300">Bio:</span>
                <span className="text-white text-lg">{user.bio}</span>
              </div>
            </div>
            <button
              className="w-full spark-gradient spark-gradient-hover text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 mt-4"
              onClick={() => setEditMode(true)}
              type="button"
            >
              Edit Profile
            </button>
            <button
              className="w-full border border-white text-white px-6 py-2 rounded-lg font-medium transition-all duration-200 bg-transparent mt-2"
              onClick={() => {
                logout();
                router.push("/");
              }}
              type="button"
            >
              Logout
            </button>
          </div>
        )}
      </div>
    </main>
  );
}
