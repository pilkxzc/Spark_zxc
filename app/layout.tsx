import "./globals.css";
import { Inter } from "next/font/google";
import ClientProviders from "../components/ClientProviders";
import Header from "@/components/Header";

const inter = Inter({ subsets: ["latin"] });

export const metadata = {
  title: "Spark - Crypto Exchange",
  description: "Modern cryptocurrency exchange platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <ClientProviders>
          <Header />
          {children}
        </ClientProviders>
      </body>
    </html>
  );
}
