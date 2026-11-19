import type { Metadata } from "next";
import "./styles.css";
export const metadata: Metadata = { title: "ALPIC OS · Workforce Platform", description: "CEO-controlled operating system for ALPIC." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }
