"use client";

import { useState } from "react";
import AuthModal from "@/components/AuthModal";
import Hero from "@/components/Hero";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";

export default function Home() {
  const [showAuth, setShowAuth] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const { user } = useAuth();

  const openAuth = (mode: "login" | "register") => {
    setAuthMode(mode);
    setShowAuth(true);
  };

  return (
    <main className="min-h-screen relative">
      <PurpleSpaceBackground />
      <Hero onOpenAuth={openAuth} />

      {showAuth && (
        <AuthModal
          mode={authMode}
          onClose={() => setShowAuth(false)}
          onSwitchMode={setAuthMode}
        />
      )}
      {/* Add profile navigation */}
      {user && (
        <Link
          href="/profile"
          className="text-black underline mt-4 block text-center"
        >
          Go to Profile
        </Link>
      )}
    </main>
  );
}
