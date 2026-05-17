import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Нейросотрудник АПК",
  description: "Демонстрационный стенд AI-сотрудника для обработки обращений пользователей"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}

