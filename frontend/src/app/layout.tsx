import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Spend It Right — The Campaign Underwriting Desk",
  description:
    "Don't buy creators. Underwrite a campaign with staged money and falsifiable claims. Live2.ai · EnCode 2027.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap"
        />
      </head>
      <body className="font-sans antialiased selection:bg-cobalt/30 selection:text-white">
        {children}
      </body>
    </html>
  );
}
