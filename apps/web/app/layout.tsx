"use client";
import AccessBar from "./_product/AccessBar";
import "./_product/product.css";
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (<html lang="en"><body style={{ fontFamily: 'Inter,system-ui', margin: 0, background: '#F8FAFC', color: '#0F172A' }}>
    <a href="#main">Skip to content</a>
    <nav aria-label="Primary" style={{ padding: 12, borderBottom: '1px solid #E2E8F0', display: 'flex', gap: 16 }}>
      <b>Forge</b><a href="/">Dashboard</a><a href="/runs">Runs</a><a href="/review">Review</a><a href="/tests">Tests</a>
    </nav><div id="main" style={{ padding: 24, maxWidth: 960 }}><AccessBar />{children}</div>
  </body></html>);
}
