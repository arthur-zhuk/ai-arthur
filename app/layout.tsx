import type { Metadata, Viewport } from "next";
import { Geist_Mono, Instrument_Serif, Outfit } from "next/font/google";
import "./globals.css";

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

const instrumentSerif = Instrument_Serif({
  subsets: ["latin"],
  variable: "--font-serif",
  weight: "400",
  style: ["normal", "italic"],
});

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-sans",
  weight: ["400", "500", "600"],
});

const geistMono = Geist_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  weight: ["400", "500"],
});

const title = "Arthur Zhuk | Senior Software Engineer";
const description =
  "Arthur Zhuk is a Senior Software Engineer at Anduril. Explore his work, experience, interests, or ask AI Arthur directly.";

export const metadata: Metadata = {
  title: { default: title, template: "%s | Arthur Zhuk" },
  description,
  metadataBase: new URL("https://www.arthurzh.uk"),
  alternates: { canonical: "/" },
  authors: [{ name: "Arthur Zhuk", url: "https://www.arthurzh.uk" }],
  openGraph: {
    type: "website",
    url: "/",
    siteName: "Arthur Zhuk",
    title,
    description,
    locale: "en_US",
  },
  twitter: { card: "summary_large_image", title, description },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`${instrumentSerif.variable} ${outfit.variable} ${geistMono.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
