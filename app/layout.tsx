import "./globals.css";
import { Inter } from "next/font/google";
const inter = Inter({ subsets: ["latin"] });
import ClientProviders from "../components/ClientProviders";
import Header from "@/components/Header";
import PurpleSpaceBackground from "@/components/PurpleSpaceBackground";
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
    <html lang="en" data-oid="ou58o3f">
      <body className={inter.className}>
        <ClientProviders data-oid="w_8-xfe">
          <PurpleSpaceBackground data-oid="ld29ahf" />
          <Header data-oid="d82tx.s" />
        {children}
        </ClientProviders>
      </body>
    </html>
  );
}
