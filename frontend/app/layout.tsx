import type { Metadata } from "next";
import { Shell } from "@/components/ui";
import { AppProvider } from "@/lib/state";
import "./globals.css";

export const metadata: Metadata = { title: "ProductOS", description: "Product agents that show their evidence" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body><AppProvider><Shell>{children}</Shell></AppProvider></body></html>;
}
