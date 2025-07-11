"use client";

import { useState, useRef, useEffect } from "react";
import {
  X,
  User,
  Mail,
  Calendar,
  Shield,
  Camera,
  Save,
  AlertCircle,
  CheckCircle,
} from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";

interface ProfileModalProps {
  onClose: () => void;
}

export default function ProfileModal({ onClose }: ProfileModalProps) {
  const { user, updateProfile } = useAuth();
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [copied, setCopied] = useState(false);

  const [formData, setFormData] = useState({
    firstName: user?.firstName || "",
    lastName: user?.lastName || "",
    nickname: user?.nickname || "",
    bio: user?.bio || "",
    avatar: user?.avatar || "",
  });

  const referralLink =
    typeof window !== "undefined" && user
      ? `${window.location.origin}/register?ref=${user.id}`
      : "";

  if (!user) return null;

  const handleInputChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>,
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    if (message) setMessage(null);
  };

  const handleAvatarChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const result = e.target?.result as string;
        setFormData((prev) => ({ ...prev, avatar: result }));
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);

    try {
      const result = await updateProfile(formData);

      if (result.success) {
        setMessage({ type: "success", text: result.message });
        setTimeout(() => {
          onClose();
        }, 1500);
      } else {
        setMessage({ type: "error", text: result.message });
      }
    } catch (error) {
      setMessage({
        type: "error",
        text: "An error occurred while updating your profile.",
      });
    }

    setLoading(false);
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString("uk-UA", {
      year: "numeric",
      month: "long",
      day: "numeric",
    });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-black bg-opacity-50 backdrop-blur-sm"
        onClick={onClose}
      />

      {/* Modal */}
      <div className="relative glass-effect rounded-2xl p-8 w-full max-w-2xl max-h-[90vh] overflow-y-auto">
        {/* Close Button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-gray-400 hover:text-white transition-colors"
        >
          <X className="w-6 h-6" />
        </button>

        {/* Header */}
        <div className="text-center mb-8">
          <h2 className="text-2xl font-bold text-white mb-2">
            Профіль користувача
          </h2>
          <p className="text-gray-300">Керуйте своїми особистими даними</p>
        </div>

        {/* Message */}
        {message && (
          <div
            className={`flex items-center space-x-2 p-3 rounded-lg mb-6 ${
              message.type === "success"
                ? "bg-green-500 bg-opacity-20 border border-green-500"
                : "bg-red-500 bg-opacity-20 border border-red-500"
            }`}
          >
            {message.type === "success" ? (
              <CheckCircle className="w-5 h-5 text-green-400" />
            ) : (
              <AlertCircle className="w-5 h-5 text-red-400" />
            )}
            <span
              className={`text-sm ${
                message.type === "success" ? "text-green-400" : "text-red-400"
              }`}
            >
              {message.text}
            </span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Avatar Section */}
          <div className="text-center">
            <div className="relative inline-block">
              <div className="w-24 h-24 rounded-full bg-spark-gray border-2 border-spark-blue overflow-hidden mx-auto mb-4">
                {formData.avatar ? (
                  <img
                    src={formData.avatar}
                    alt="Avatar"
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center">
                    <User className="w-12 h-12 text-gray-400" />
                  </div>
                )}
              </div>
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="absolute bottom-4 right-0 bg-spark-blue hover:bg-blue-600 text-white p-2 rounded-full transition-colors"
              >
                <Camera className="w-4 h-4" />
              </button>
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleAvatarChange}
              className="hidden"
            />
          </div>

          {/* Personal Info */}
          <div className="grid md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Ім'я
              </label>
              <input
                type="text"
                name="firstName"
                value={formData.firstName}
                onChange={handleInputChange}
                className="w-full bg-spark-gray border border-gray-600 rounded-lg px-4 py-3 text-white placeholder-gray-400 focus:border-spark-blue focus:outline-none transition-colors"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">
                Прізвище
              </label>
              <input
                type="text"
                name="lastName"
                value={formData.lastName}
                onChange={handleInputChange}
                className="w-full bg-spark-gray border border-gray-600 rounded-lg px-4 py-3 text-white placeholder-gray-400 focus:border-spark-blue focus:outline-none transition-colors"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Нікнейм
            </label>
            <input
              type="text"
              name="nickname"
              value={formData.nickname}
              onChange={handleInputChange}
              className="w-full bg-spark-gray border border-gray-600 rounded-lg px-4 py-3 text-white placeholder-gray-400 focus:border-spark-blue focus:outline-none transition-colors"
              placeholder="Ваш унікальний нікнейм"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Біографія
            </label>
            <textarea
              name="bio"
              value={formData.bio}
              onChange={handleInputChange}
              rows={3}
              className="w-full bg-spark-gray border border-gray-600 rounded-lg px-4 py-3 text-white placeholder-gray-400 focus:border-spark-blue focus:outline-none transition-colors resize-none"
              placeholder="Розкажіть про себе..."
            />
          </div>

          {/* Account Info (Read-only) */}
          <div className="border-t border-gray-700 pt-6">
            <h3 className="text-lg font-semibold text-white mb-4">
              Інформація про акаунт
            </h3>

            <div className="space-y-4">
              <div className="flex items-center space-x-3">
                <Mail className="w-5 h-5 text-gray-400" />
                <div>
                  <p className="text-sm text-gray-400">Email</p>
                  <p className="text-white">{user.email}</p>
                </div>
              </div>

              <div className="flex items-center space-x-3">
                <Calendar className="w-5 h-5 text-gray-400" />

                <div>
                  <p className="text-sm text-gray-400">Дата реєстрації</p>
                  <p className="text-white">{formatDate(user.joinDate)}</p>
                </div>
              </div>

              <div className="flex items-center space-x-3">
                <Shield className="w-5 h-5 text-gray-400" />
                <div>
                  <p className="text-sm text-gray-400">Статус верифікації</p>
                  <p
                    className={`${user.isVerified ? "text-green-400" : "text-yellow-400"}`}
                  >
                    {user.isVerified ? "Верифіковано" : "Очікує верифікації"}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="mt-4">
            <label className="block text-gray-400 text-sm mb-1">
              Your referral link:
            </label>
            <div className="flex items-center space-x-2">
              <input
                type="text"
                readOnly
                value={referralLink}
                className="w-full px-2 py-1 rounded bg-black text-white border border-purple-400 text-xs"
              />

              <button
                onClick={() => {
                  navigator.clipboard.writeText(referralLink);
                  setCopied(true);
                  setTimeout(() => setCopied(false), 1500);
                }}
                className="spark-gradient spark-gradient-hover text-white px-3 py-1 rounded text-xs font-medium"
              >
                {copied ? "Copied!" : "Copy"}
              </button>
            </div>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading}
            className="w-full spark-gradient spark-gradient-hover text-white py-3 rounded-lg font-semibold transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100 flex items-center justify-center space-x-2"
          >
            {loading ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                <span>Збереження...</span>
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                <span>Зберегти зміни</span>
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
